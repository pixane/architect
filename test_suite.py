import itertools
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
SCAN = ROOT / '.agents/skills/architect/scripts/roomplan.py'
CLI = os.environ.get('SOLIDCRAFT_CLI') or shutil.which('solidcraft-cli')
WALL = dict(identifier='A', dimensions=[4, 2.7, 0],
            transform=[[0, 0, -1, 0], [0, 1, 0, 0], [1, 0, 0, 0], [2, 1.35, 0, 1]])


class Survey(unittest.TestCase):
    def test_import(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'scan.json'
            target = Path(folder) / 'batch.json'
            cmd = [sys.executable, SCAN, 'scan', source, target]
            source.write_text(json.dumps(dict(walls=[WALL])))
            subprocess.run(cmd, check=True)
            data = target.read_bytes()
            box, move = json.loads(data)['commands']
            self.assertEqual(box['params']['center'], [2000, 0, 1350])
            self.assertEqual(box['params']['width'], 100)
            self.assertEqual(move['params']['angle'], 90)
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(target.read_bytes(), data)
            target.unlink()
            source.write_text(json.dumps(dict(walls=[WALL, WALL])))
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertFalse(target.exists())


@unittest.skipUnless(CLI, 'Set SOLIDCRAFT_CLI to run headless MCP tests')
class NativeDesign(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.ids = itertools.count(1)
        self.server = subprocess.Popen(
            [CLI, 'mcp', '--headless', '--allow-path', folder.name],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.stop)
        self.rpc('initialize', dict(protocolVersion='2025-06-18', capabilities={},
                                   clientInfo=dict(name='architect', version='1')))
        self.rpc('notifications/initialized', {}, notify=True)

    def stop(self):
        self.server.stdin.close()
        try:
            self.server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.server.kill()
            self.server.wait()
        self.server.stdout.close()

    def rpc(self, method, params, notify=False):
        request = dict(jsonrpc='2.0', method=method, params=params)
        if not notify:
            request['id'] = next(self.ids)
        print(json.dumps(request), file=self.server.stdin, flush=True)
        if notify:
            return
        for line in self.server.stdout:
            response = json.loads(line)
            if response.get('id') == request['id']:
                self.assertNotIn('error', response)
                return response['result']
        self.fail('MCP server closed unexpectedly')

    def call(self, tool, **arguments):
        reply = self.rpc('tools/call', dict(name=tool, arguments=arguments))
        self.assertFalse(reply.get('isError'), reply)
        return json.loads(reply['content'][0]['text'])

    def test_partition(self):
        batch = json.loads((ROOT / 'examples/partition.json').read_text())
        self.assertTrue(self.call('batch', **batch)['ok'])
        path = str(self.folder / 'sample.sc')
        self.call('save', path=path)
        self.assertEqual(self.call('open', path=path)['errors'], 0)

        def gap():
            result = self.call('execute', command='inspect.clearance',
                               params=dict(bodies=['Divider'], against=['Desk'], clearance=1000))
            return result['near'][0]['distance_mm']

        self.assertAlmostEqual(gap(), 700)
        self.call('set_parameter', name='partition', expression='4500 mm')
        self.assertAlmostEqual(gap(), 200)
        glb = self.folder / 'scene.glb'
        self.call('export', path=str(glb), hierarchy=True)
        blob = glb.read_bytes()
        self.assertEqual(struct.unpack('<4sII', blob[:12]), (b'glTF', 2, len(blob)))
        size = struct.unpack('<I', blob[12:16])[0]
        nodes = json.loads(blob[20:20+size])['nodes']
        self.assertTrue({'Wall', 'Divider', 'Desk'} <= {n.get('name') for n in nodes})
        brief = json.loads((ROOT / 'examples/design-brief.json').read_text())
        self.assertEqual(brief['source'], glb.name)
        names = {node.get('name') for node in nodes}
        self.assertEqual({m['body'] for m in brief['materials']}, {'Wall', 'Divider', 'Desk'})
        for entry in brief['lights'] + brief['cameras']:
            self.assertIn(entry['target'], names)
        self.call('set_parameter', name='partition', expression='4750 mm')
        report = self.call('execute', command='inspect.interference', params={})
        self.assertEqual(report['count'], 1)
        pair = report['interferences'][0]
        self.assertEqual({pair['a'], pair['b']}, {'Desk', 'Divider'})

    def test_rotated_scan(self):
        source = self.folder / 'scan.json'
        target = self.folder / 'batch.json'
        source.write_text(json.dumps(dict(walls=[WALL])))
        subprocess.run([sys.executable, SCAN, 'scan', source, target], check=True)
        self.assertTrue(self.call('batch', **json.loads(target.read_text()))['ok'])
        self.call('execute', command='solid.box', params=dict(
            corner=[2200, 1500, 0], length=100, width=100, height=100, body_name='Probe'))
        result = self.call('execute', command='inspect.clearance', params=dict(clearance=500))
        self.assertAlmostEqual(result['near'][0]['distance_mm'], 150)


@unittest.skipUnless(shutil.which('codex') and shutil.which('bash'), 'Requires Codex and Bash')
class TwinmotionSetup(unittest.TestCase):
    def test_registration(self):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, CODEX_HOME=home)
            script = ROOT / 'windows/connect-twinmotion'
            def register(port):
                return subprocess.run(['bash', script, port], env=env, capture_output=True,
                                      text=True, timeout=30)
            self.assertNotEqual(register('65536').returncode, 0)
            self.assertEqual(register('8100').returncode, 0)
            self.assertEqual(register('8123').returncode, 0)
            result = subprocess.check_output(
                ['codex', 'mcp', 'get', 'twinmotion', '--json'], env=env, text=True)
            self.assertEqual(json.loads(result)['transport']['url'], 'http://127.0.0.1:8100/mcp')
