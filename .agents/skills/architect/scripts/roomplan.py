"""Translate upright RoomPlan walls into a SolidCraft MCP batch."""
import argparse
import json
import math
from pathlib import Path


def convert(scan):
    commands = []
    seen = set()
    for wall in scan['walls']:
        name = 'Wall-' + str(wall['identifier'])
        if name in seen:
            raise ValueError(f'duplicate wall {name}')
        seen.add(name)
        m = wall['transform']
        if len(m) == 4 and all(isinstance(col, list) and len(col) == 4 for col in m):
            m = sum(m, [])
        w, h, d = wall['dimensions']
        if len(m) != 16 or not all(math.isfinite(x) for x in [*m, w, h, d]):
            raise ValueError(f'invalid transform or dimensions for {name}')
        if w <= 0 or h <= 0 or d < 0:
            raise ValueError(f'invalid wall size for {name}')
        if (abs(m[1]) > .01 or abs(m[5]-1) > .01 or
                abs(math.hypot(m[0], m[2])-1) > .01):
            raise ValueError(f'expected upright wall {name}')
        # ARKit column-major, metres, Y up to SolidCraft millimetres, Z up.
        center = [1000*m[12], -1000*m[14], 1000*m[13]]
        angle = math.degrees(math.atan2(-m[2], m[0]))
        commands.append(dict(command='solid.box', params=dict(
            body_name=name, center=center, length=w*1000,
            width=d*1000 if d else 100, height=h*1000, operation='new')))
        if abs(angle) > 1e-8:
            commands.append(dict(command='solid.move', params=dict(
                bodies=[name], origin=center, axis=[0, 0, 1], angle=angle)))
    if not commands:
        raise ValueError('no walls')
    return dict(commands=commands)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['scan'])
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path, help='new batch JSON file')
    args = parser.parse_args()
    try:
        batch = convert(json.loads(args.input.read_text(encoding='utf8')))
        data = json.dumps(batch, indent=2, allow_nan=False)
        with args.output.open('x', encoding='utf8') as out:
            print(data, file=out)
    except (ValueError, KeyError, TypeError, OSError, ArithmeticError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
