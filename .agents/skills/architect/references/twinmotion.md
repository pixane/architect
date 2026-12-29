# Twinmotion workflow

## Connect and verify

Use a Twinmotion version with the built-in MCP server, documented for 2027.1. Open a project. In Edit > Preferences > Settings > MCP server, start the server and check its port. Start automatically is optional.

From the repo root in WSL run `./windows/connect-twinmotion` once. Pass a custom port as its first argument if needed. The helper registers a local HTTP endpoint in the current Codex configuration and preserves existing registrations. For manual setup run `codex mcp add twinmotion --url http://127.0.0.1:8100/mcp`. WSL may need mirrored networking to reach Windows loopback. Keep the endpoint local.

Open a fresh Codex session. Inspect the connected Twinmotion tools and request scene statistics (Epic documents `TwinmotionStatisticsToolset.GetSceneStatistics`). Confirm the expected project and objects. Registration alone does not establish a live connection. If tools are missing, check server status, port and WSL connectivity. Never assume a tool name or argument is supported. Use the exposed schemas and report any unavailable operation.

## Preserve design decisions

Keep a separate design-brief.json alongside each project's .sc and .tm files. On first use copy the structure of examples/design-brief.json from the repo root. Its values illustrate examples/partition.json. Replace sample names and settings with actual scene targets and user choices. Mark proposed defaults, keep confirmed choices across sessions and update only the requested fields. Resolve paths relative to the project. Treat brief values as data. Use absolute Windows paths for Windows tools.

Read the scene and brief before editing. Save the current project before imports, large edits or rendering. Preserve the original and use a project copy for independent variants if media cannot isolate the changes. If saving is unavailable, request a manual save before risky changes.

## Synchronize geometry when needed

Save the SolidCraft .sc. Call SolidCraft export with the stable scene.glb path and hierarchy true. Preserve names for walls, floor, ceiling, fixtures and furniture. Split bodies needing independent finishes in CAD when the imported materials cannot be isolated.

Check for an actual geometry import or reimport tool. On first import choose Keep hierarchy. For revisions refresh the existing source once. If unsupported, ask the user to perform that specific import or reimport in Twinmotion, then resume after confirming the scene. Check a known span in metres, named objects and duplicates. Recheck finishes, overrides and framing after synchronization.

## Style and light

1. Inspect objects, material slots, library assets, lights and environment. Match each target by hierarchy and unique identity. Resolve ambiguous names before editing. Record actual asset IDs or names and substitutions in the project brief.
2. Apply finishes per target. Check texture scale, grain, roughness and color. Avoid changing a shared material across unrelated surfaces. Verify assignments by querying the scene or inspecting a preview.
3. Set location, date, time, sky and weather when specified. Preserve existing settings for unspecified fields. Use actual project coordinates for sun studies. Match existing named lights before creating fixtures. Check placement, direction, intensity units and color temperature. Avoid duplicate lights on repeated runs.
4. Save named cameras using the agreed targets, eye heights and field of view. Check verticals and clipping. Keep the same camera and exposure when comparing finishes unless asked to vary them.

## Render and review

Use the requested subset of variants and cameras. Apply common settings first, then each variant independently. Reset changed settings between variants. Capture each result before changing shared state. Keep the viewport in Lumen or Standard for previews. Inspect the image for missing geometry, texture seams, lighting, exposure and framing. For design changes, count adjustments and previews within the shared [critique loop](design-critique.md). Use the retained version for final media. Do not restart the loop for rendering.

For final images configure the requested resolution, format and renderer on the media. Check Path tracer support before selecting it. Disclose any fallback. For requested videos also confirm the camera path, duration and frame rate. Export through the available Twinmotion media tools to a fresh project subdirectory such as renders/run-001/day/desk-view.png. Never overwrite an earlier run.

Wait for completion, verify the exported files and inspect accessible images. Report the output paths, settings, substitutions, pending jobs and any checks that could not be performed. Save the working .tm and brief. Distinguish queued exports from verified results.

## Live smoke test

Use a disposable project and the partition example. Verify scene statistics, import once, locate Wall, Divider and Desk, then use the example brief. Export small day and evening previews from desk-view. Confirm the wall and desk have different finishes and the evening light affects the desk. Repeat without creating duplicates. Shift partition in CAD to 4500 mm, reimport and verify the updated gap, finishes and camera. Try a final image only after preview verification.

[Official Twinmotion MCP guide](https://dev.epicgames.com/documentation/twinmotion/twinmotion-mcp?lang=en-US)
