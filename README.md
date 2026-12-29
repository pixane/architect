# Architect for Windows and WSL 2

## Run the sample

Extract the ZIP into ~/architect inside WSL. Requires Python 3.9+ and Bash. No pip dependencies. Start Codex in that folder so it discovers .agents/skills/architect. Ask it to use $architect with a copy of examples/plan.json.

```bash
cd ~/architect
chmod +x architect windows/solidcraft-mcp
python3 -m unittest -v
./architect build examples/plan.json /mnt/c/Architect/MyHouse/exchange/original
./architect measure examples/plan.json wider.json --room living --axis x --mm 4050
./architect build wider.json /mnt/c/Architect/MyHouse/exchange/wider
```

Open scene.glb in Twinmotion with Keep hierarchy. Compare the 4000/4000 mm rooms with 4050/3950 mm. The sofa and price are fictional. Build replaces scene.glb, shopping.csv and bodies.json in the output directory. Use distinct directories per variant. Measure creates a new file. See [the skill](.agents/skills/architect/SKILL.md) for field definitions and furniture instructions.

## Current scope

The editable input is a rectangular JSON grid with full-span partitions and one thickness. Doors have a conservative clearance zone on both sides. Furniture is represented by boxes. No windows, stairs, circulation solver or irregular walls in this mode. Wall ends intersect at junctions, so do not sum volumes for material estimates. Treat measurements as exact within 0.01 mm for conflict detection. Moving the last grid line also moves the exterior.

For an Apple CapturedRoom-style JSON object use `./architect scan room.json preview.glb`. Expected walls have identifier, dimensions [width,height,depth] in metres and a column-major transform array of 16 numbers or four columns. This is a separate wall-only preview tested with synthetic data. Preserve raw scans. Creating a grid from them requires interpretation. USDZ input is unsupported.

Product lookup and live CAD operations are Codex skill instructions and depend on connected tools. No retailer API, automatic sketch conversion or Twinmotion control is bundled. The GLB exporter works independently of CAD. The following desktop workflow requires verification on your Windows installation.

## Desktop setup

Use one Windows user for both SolidCraft processes. Install matching native desktop and CLI builds plus Twinmotion on Windows. Keep Codex, Git, skills and Python tooling in WSL at ~/architect. Keep the private project on Windows at C:/Architect/MyHouse, visible as /mnt/c/Architect/MyHouse. Use a separate private Git repository for text records. Keep scans, CAD snapshots, assets and Twinmotion projects in backed-up private storage.

1. In Windows PowerShell run the supplied windows/start-cad.ps1 from the checkout, or run `solidcraft.exe --control 7878`. Pass -Desktop with the full executable path if needed. Keep control local. Verify the listener is loopback-only before using private plans.
2. In WSL check `command -v solidcraft-cli.exe`. If missing, export SOLIDCRAFT_CLI with its absolute /mnt/c/... path before launching Codex. Check the installed CLI's mcp --help for --connect.
3. From ~/architect register once with `codex mcp add solidcraft -- "$PWD/windows/solidcraft-mcp"`. Start a new Codex session and request the active document name and viewport screenshot. Confirm the intended project before edits. If unavailable, check the desktop listener and CLI version. Never silently create a headless document.
4. MCP uses standard streams across WSL interop. The Windows CLI contacts the desktop on Windows localhost. No WSL network proxy is needed. Use relative project paths in records and convert absolute paths at the boundary with `wslpath -w` before passing them to Windows tools.

## Suggested private project structure

| Location | Ownership and contents |
| --- | --- |
| scans/ | Immutable iPhone exports. Prefer structured RoomPlan surfaces, openings and transforms. Inspect the scanner's actual export before building a parser. Mesh-only inputs need tracing or fitting. |
| measurements/ | Verified finished-face dimensions, endpoint IDs, date, method, tolerance and units. Preserve scan estimates separately. |
| cad/ | SolidCraft owns editable .sc geometry. One document per variant, one writer at a time. Snapshot before edits. |
| catalog/ | One record per SKU and finish with URL, source date, assembled dimensions, price, currency, asset rights and visual fidelity. |
| variants/<id>/ | Stable object IDs, SKU references, transforms, constraints and revision manifest. Derive placement records from CAD after edits. |
| exchange/<id>/scene.glb | Replaceable render export per variant. Stage and validate before replacing the last good export. |
| renders/<id>/ | Twinmotion project, saved cameras and exported views tied to a CAD revision. |

## Longer-term workflow goals

- **Survey**. Normalize to millimetres, Z up, one fixed floor origin. Build a constrained sketch with each shared partition represented once. Model thickness separately from internal clear dimensions. Anchor doors and windows to host walls. Keep furniture out of the survey geometry.
- **Correct**. Apply verified distances to finished faces. Preview affected adjacent rooms and flag incompatible measurements. Leave unknown thicknesses marked estimated. Save a new revision only after checking residuals and openings.
- **Furnish**. Read the linked product variant, distinguish assembled from packaging dimensions and flag missing sizes. Use a permitted manufacturer asset or a labelled proxy. Validate the oriented footprint, height, door swings and project-defined circulation. Preview in a variant and report fit, assumptions and cost.
- **Publish**. Export named bodies via SolidCraft file.export to GLB. Verify units and axes once at export. In Twinmotion import with Keep hierarchy, assign finishes and save cameras. Refresh the same source manually for each revision. Keep geometry edits in CAD. Check overrides after reimport. If a body loses its finish, compare node names and material assignments against the previous revision.

## Acceptance test on the target PC

1. Confirm Codex sees the open Windows document. Close the desktop and verify a tool request cannot edit a separate model.
2. Model two adjacent rooms with a shared wall and fixed outer walls. Change one clear width from 4000 to 4050 mm. The neighbour should shrink by 50 mm with unchanged wall thickness.
3. Place a 2000 × 900 × 850 mm sofa proxy. Deliberately block an opening and verify the check flags it. Move it clear and save a variant.
4. Export a one-metre reference cube alongside the rooms. Verify scale, upright orientation and object selection in Twinmotion. Change a finish there, move only the sofa in CAD, re-export and refresh. Check finish, camera, position and absence of duplicates.
5. Reopen both projects and verify the original and variant remain independent. Only then try a real scan.

## References

[WSL interop](https://learn.microsoft.com/en-us/windows/dev-environment/wsl-interop) · [SolidCraft MCP](https://docs.solidcraft.io/guide/mcp.html) · [SolidCraft formats](https://docs.solidcraft.io/guide/files.html) · [Twinmotion reimport](https://dev.epicgames.com/documentation/twinmotion/reimporting-content-into-twinmotion?lang=en-US)
