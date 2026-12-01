# Handover: Data Name Sync

## What it is
A Blender add-on (extension format) that renames each object's data-block (mesh, curve, armature, camera, light, …) after the object that uses it, with an optional prefix and suffix, for all, selected or the active object, and a per-type filter. User-facing description: [README.md](README.md).

- Language: Python, one module, no dependencies.
- Supported: **Blender 5.3 only** (manifest `blender_version_min = 5.3.0`, `blender_version_max = 5.4.0`). Code for older Blender versions was removed on purpose.
- Platforms: pure `bpy`, nothing platform-specific. Made and checked on Windows 11; CI runs the tests on Linux.
- License: GPL-3.0-or-later. Not a fork. It started as the "Meshes Renamer" tool inside the author's own MFTK add-on (meshes only, no UI button); this standalone version extends it to every object type with data.
- Repository: `github.com/mttfntn/data-name-sync-blender` (public), branch `main`.

## What you need
- Blender 5.3. On this machine: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`.
- Python 3 (any recent version) for `build.py`.
- `git` and the GitHub CLI `gh`, logged in, for releases.

## Files

| Path | What it is |
|---|---|
| `data_name_sync/__init__.py` | The whole add-on: type list, naming, target selection, the two-pass rename, settings, operator, panel, registration |
| `data_name_sync/blender_manifest.toml` | Extension manifest. **The only place the version number lives** |
| `tests/test_blender.py` | Blender-side tests (run headless) |
| `tests/snapshot.py` | Behaviour snapshot: runs the operator over 912 combinations of settings on a fixed scene and dumps every resulting name to JSON, to compare two versions of the code |
| `build.py` | Builds `dist/data_name_sync-<version>.zip` (manifest + module + LICENSE) |
| `docs/panel.png` | Screenshot used by the README |
| `.github/workflows/tests.yml` | CI: tests on Blender 5.3.0, build and validate the package |
| `.github/workflows/release.yml` | Release: on a `vX.Y.Z` tag, test, build, publish a GitHub release, update the download-size badge on `main` |
| `.github/scripts/get-blender.sh` | Downloads Blender 5.3.0 for CI with retries, mirrors and a checksum |
| `.github/scripts/update-size-badge.sh` | Release step: writes the zip's size to `.github/badges/size.json` on `main` |
| `.github/badges/size.json` | The download-size badge's data, written by the release job (appears after the first release) |
| `.github/ISSUE_TEMPLATE/`, `.github/pull_request_template.md` | Bug report and feature request forms, pull request checklist |
| `CONTRIBUTING.md`, `SECURITY.md` | How to contribute; how to report security problems privately |
| `LICENSE` | GPL-3.0 text (also shipped in the zip) |
| `README.md`, `HANDOVER.md`, `AGENTS.md` | Docs. Not shipped in the zip |

## How it works
1. **Types.** `DATA_TYPES` lists the 15 object types that own a data-block, with label and icon: every `Object.type` of Blender 5.3 except `EMPTY` (a test checks this, so a new type in a future Blender shows up as a failure). Empties are excluded because an image empty's `data` is its Image, which must not be renamed.
2. **Settings.** `DATANAMESYNC_PG_settings` is stored on each scene as `Scene.data_name_sync`: `prefix`, `prefix_underscore`, `suffix`, `suffix_underscore`, `scope` (`ALL` / `SELECTED` / `ACTIVE`) and `types` (an `ENUM_FLAG`, all on by default). Because they're on the scene, each .blend keeps its own.
3. **Operator** `object.data_name_sync` (class `DATANAMESYNC_OT_rename`, label "Sync Data Names", undoable). `poll` needs at least one object with data in the scene. `execute`:
   - `target_objects(context, scope)` returns all scene objects, the selected ones or the active one.
   - `rename_data(objects, settings)` walks them **sorted by name**, skips types that are off, skips library-linked data, and processes shared data only once (so it's named after the alphabetically first user). `build_data_name` makes `[prefix[_]]object[[_]suffix]`.
   - **Two passes.** Data-blocks whose current name is wanted by another rename in the same run first get a temporary name (`data_name_sync_tmp_<n>`), then everything gets its final name. This makes swapped and rotated names come out right in one run. Names are unique per data type, so the check is keyed by `(type(data), name)`.
   - It reports `Renamed N data-blocks[, N shared users skipped][, N linked skipped]`, or cancels with a warning when no types are on or nothing matched.
4. **UI.** `DATANAMESYNC_PT_panel` in the 3D Viewport sidebar, tab "Data Name Sync": prefix and suffix, the scope as three buttons, a 5×3 grid of icon toggles (`prop_enum` per type), and the button. `menu_func` adds the operator to the 3D Viewport's Object menu.

## How to make a change
1. Edit `data_name_sync/__init__.py`.
2. Run the tests (below). Add a test for any behaviour you change or bug you fix.
3. If the change should not alter results, run the behaviour snapshot on the old and new code and compare (below).
4. To try it by hand, build the zip and install it in a **scratch profile**, never your everyday one (below).
5. Commit small, clear steps and push to `main`. CI must be green.

## How to run the tests
Always isolated: a scratch profile and `--factory-startup`, never a running Blender or your real profile. **Create the scratch folders first**: Blender only uses a `BLENDER_USER_*` folder that exists, and otherwise falls back to your real profile for some files.

```bash
mkdir -p /tmp/dns/config /tmp/dns/scripts /tmp/dns/extensions
export BLENDER_USER_CONFIG=/tmp/dns/config BLENDER_USER_SCRIPTS=/tmp/dns/scripts BLENDER_USER_EXTENSIONS=/tmp/dns/extensions
blender --background --factory-startup --python tests/test_blender.py
```
This prints `PASS`/`FAIL` per test, then `N/N passed` (22 tests). The exit code is 1 on any failure. To test other code, pass the folder that contains a `data_name_sync` package: `... --python tests/test_blender.py -- /path/to/parent`.

Behaviour comparison between two versions:
```bash
mkdir -p /tmp/old && git archive <old-commit> data_name_sync | tar -x -C /tmp/old
blender --background --factory-startup --python tests/snapshot.py -- /tmp/old old.json
blender --background --factory-startup --python tests/snapshot.py -- .        new.json
```
Then compare the two files: identical means no change. The snapshot is deterministic (two runs of the same code are byte-identical).
For commits before the move into `data_name_sync/` (`4415b00`, `4dc96c3`, `f66ef47`) the files were at the repo root: extract `__init__.py` and `blender_manifest.toml` into `/tmp/old/data_name_sync/` instead.

Trying the built package by hand, in a throwaway profile:
```bash
python build.py
blender --factory-startup --command extension validate dist/data_name_sync-<version>.zip
```
Then start Blender with the same `BLENDER_USER_*` variables and install the zip from **Preferences › Get Extensions › Install from Disk**.

## How to make a release
1. Bump `version` in `data_name_sync/blender_manifest.toml`.
2. Nothing to change in `README.md`: the badges read GitHub, the manifest and `.github/badges/size.json`.
3. Run the tests locally. Commit and push to `main`. Wait for the Tests workflow to pass (`gh run list`).
4. Create an **annotated** tag whose message is the release notes, and push it:
   ```bash
   git tag -a vX.Y.Z -m "What changed"
   git push origin vX.Y.Z
   ```
5. The Release workflow tests again, checks that the tag matches the manifest version, builds the zip, publishes the release with the tag message as notes, and commits the zip's size to `.github/badges/size.json` on `main`. Pull afterwards (`git pull`), since that adds a commit. Check with `gh release view vX.Y.Z`.

## Bringing in updates from the original project
Not applicable: this project is not a fork. The MFTK add-on it came from is the author's own and is not tracked here; nothing flows back automatically.

## Things to know
- **`.github/badges/size.json` is written by the release job.** The README's download-size badge reads it (shields.io can't read release-download URLs). Don't edit or delete it by hand. After a release, `main` has one extra commit from `github-actions[bot]`, so pull before your next change. Until the first release, that badge shows an error.
- **The registered operator type is `OBJECT_OT_data_name_sync`**, named after `bl_idname`, not after the Python class `DATANAMESYNC_OT_rename`. Look it up that way in `bpy.types`.
- **Data names are unique per type.** A mesh and a curve may both be called `Chair`. The two-pass rename relies on this.
- **Don't give Operator, Panel or PropertyGroup classes docstrings.** Blender shows them as tooltips. Use `#` comments.
- **Isolation pitfall:** `BLENDER_USER_CONFIG` pointing at a folder that doesn't exist yet is ignored for recent files, recent searches and `recents.toml`, which then go to the real profile. Create the folders first. In a GUI test, also save scratch preferences with `show_splash = False`, or the splash covers the window.
- `Region.active_panel_category` is read-only, so a script can't switch the sidebar tab. For screenshots, re-register the panel with `bl_category = "Item"` in the throwaway instance and scroll with `view2d.scroll_down`.
- `bl_info` was removed on purpose: extensions read the manifest.
- A version of this add-on was earlier named "Meshes Auto Renamer" (id `meshes_auto_renamer`) during development. It was never released. MFTK still contains its own Meshes Renamer (meshes only, operator `sna.meshes_renamer_operator_d0617`, tab "Meshes Renamer"); its ids and tab differ from this add-on's, so they don't clash.

## Known limits
- When a name is already held by a data-block outside the run (fake user, another scene), ours gets Blender's `.001`.
- It's a one-off command, not a live sync: renaming an object later doesn't rename its data.
- Linked (library) data is skipped. Library overrides have no `library`, so they're treated like local data; that case isn't tested.
- The panel was checked visually in Blender 5.3 on Windows only (screenshot in `docs/panel.png`). CI runs headless and can't test drawing.
