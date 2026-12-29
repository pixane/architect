import json, tempfile, subprocess, unittest, sys, struct
from pathlib import Path

root=Path(__file__).resolve().parent
cli=root/'.agents/skills/architect/scripts/architect.py'

class Workflow(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        self.plan=json.loads((root/'examples/plan.json').read_text())
    def run_cli(self,*args,ok=True):
        (self.d/'p').write_text(json.dumps(self.plan))
        r=subprocess.run([sys.executable,str(cli),*args],cwd=self.d,capture_output=True,text=True)
        self.assertEqual(r.returncode==0,ok,r.stderr)
        return r.stdout if ok else r.stderr
    def test_move(self):
        self.run_cli('measure','p','q','--room','living','--axis','x','--mm','4050')
        r=json.loads(self.run_cli('build','q','out'))
        self.assertEqual(r['clear_mm'],{'living':[4050,3500],'study':[3950,3500]})
        self.assertEqual(set(r),{'clear_mm'})
        blob=(self.d/'out/scene.glb').read_bytes()
        self.assertEqual(struct.unpack('<4sII',blob[:12]),(b'glTF',2,len(blob)))
        meta=json.loads(blob[20:20+struct.unpack('<I',blob[12:16])[0]])
        self.assertIn('item-sofa',[n['name'] for n in meta['nodes']])
    def test_door(self):
        self.plan['items'][0]['at']=[1900,1200]
        self.assertIn('conflicts',self.run_cli('build','p','out',ok=False))
        self.assertFalse((self.d/'out').exists())
    def test_conflict(self):
        self.plan['measurements']=[dict(room='study',axis='x',mm=4000)]
        self.assertIn('conflicting',self.run_cli('measure','p','q','--room','living','--axis','x','--mm','4050',ok=False))
    def test_duplicate_placement(self):
        self.plan['items'].append(dict(self.plan['items'][0],id='second'))
        self.assertIn('conflicts',self.run_cli('build','p','out',ok=False))
    def test_scan(self):
        self.plan={'walls':[dict(identifier='wall',dimensions=[4,2.7,0],
              transform=[1,0,0,0,0,1,0,0,0,0,1,0,2,1.35,0,1])]}
        self.run_cli('scan','p','preview.glb')
        self.assertTrue((self.d/'preview.glb').read_bytes().startswith(b'glTF'))
    def test_furniture_list(self):
        self.run_cli('build','p','out')
        rows=(self.d/'out/shopping.csv').read_text(encoding='utf-8-sig').splitlines()
        self.assertEqual(rows,['sku,name,quantity,source','demo,Sample sofa,1,fictional'])
