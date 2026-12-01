# AGENTS.md: Data Name Sync (Blender add-on)

Renames each object's data-block (mesh, curve, armature, camera, light, … 15 types) after the object, with optional prefix/suffix, for all / selected / active objects and a per-type filter. Blender **5.3 only**. Extension format, one module, no dependencies. Python. GPL-3.0-or-later. Not a fork (grew out of the author's MFTK "Meshes Renamer"). Public repo `github.com/mttfntn/data-name-sync-blender`, branch `main`. Human docs: `HANDOVER.md`.

## Commands
```
blender --background --factory-startup --python tests/test_blender.py [-- <addon_parent_dir>]   # 22 tests, exit 1 on failure
blender --background --factory-startup --python tests/snapshot.py -- <addon_parent_dir> out.json # 912-case behaviour dump
python build.py                                                                                  # -> dist/data_name_sync-<ver>.zip
blender --factory-startup --command extension validate dist/data_name_sync-<ver>.zip
```
`<addon_parent_dir>` = folder containing the `data_name_sync` package (default: repo root). Windows Blender: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`.

**Isolation** (required): never test in the user's running Blender (it may be reachable through an MCP socket; don't use that for tests) or their real profile. Set `BLENDER_USER_CONFIG`, `BLENDER_USER_SCRIPTS`, `BLENDER_USER_EXTENSIONS` to scratch dirs **that already exist** (a missing dir is silently ignored for recent-files/recent-searches/`recents.toml`, which then land in the real profile; seen on 5.3 Windows), and use `--factory-startup`. GUI checks: separate Blender, scratch prefs saved with `view.show_splash = False` (otherwise splash/Quick Setup covers the window), open a scratch .blend, install with `bpy.ops.extensions.package_install_files(filepath=zip, repo="user_default", enable_on_install=True)`, timer-driven script, `bpy.ops.screen.screenshot_area` under `temp_override(window, screen, area)`, always `wm.quit_blender()` in a `finally`-style path or the instance hangs. `Region.active_panel_category` is read-only: re-register the panel with `bl_category = "Item"`, `bl_order = -10`, and `view2d.scroll_down` in the UI region.

## Architecture (`data_name_sync/__init__.py`)
- `DATA_TYPES`: `(id, label, icon)` for every 5.3 `Object.type` except `EMPTY` (test-enforced). `DATA_TYPE_IDS` = set of ids. Empties excluded: image empty `data` is an Image.
- `build_data_name(name, prefix, pu, suffix, su)` → `[prefix[_]]name[[_]suffix]`; underscore only with text.
- `target_objects(context, scope)`: `ALL` = `scene.objects`, `SELECTED` = `context.selected_objects`, `ACTIVE` = `[view_layer.objects.active]` or `[]`.
- `rename_data(objects, settings)` → `(renamed, skipped_shared, skipped_linked)`: sorted by object name; skip type not in `settings.types` or `data is None`; skip `data.library` (linked); dedupe by `data.as_pointer()` (shared data → alphabetically first user). Collect changes, then **two passes**: data whose current `(type(data), name)` is wanted by another change → temp name `data_name_sync_tmp_<i>`; then set final names. Unchanged data still counts as renamed (kept from the original).
- `DATANAMESYNC_PG_settings` on `Scene.data_name_sync`: `prefix`, `prefix_underscore`, `suffix`, `suffix_underscore`, `scope` enum, `types` ENUM_FLAG (default all).
- Operator `DATANAMESYNC_OT_rename`, `bl_idname = "object.data_name_sync"` → RNA type `bpy.types.OBJECT_OT_data_name_sync`; `{'REGISTER','UNDO'}`; poll = any object of a data type in scene; cancels (WARNING) with no types on or nothing matched; INFO report with counts.
- Panel `DATANAMESYNC_PT_panel` (VIEW_3D › UI, category "Data Name Sync"); `menu_func` appended to `VIEW3D_MT_object`.

## Rules and pitfalls
- No docstrings on Operator/Panel/PropertyGroup classes (tooltips). Use `#` comments.
- No fallbacks for old Blender (5.3 only). If a new Blender adds an object type, `test_types_cover_every_object_type_with_data` fails: add it to `DATA_TYPES` and the tests' `FACTORIES`.
- Data names are per type (mesh "A" and curve "A" coexist); collision logic keys on `type(data)`.
- Keep `build_data_name`, `target_objects`, `rename_data`, `DATA_TYPES`, `menu_func`, `DATANAMESYNC_OT_rename` names: tests use them.
- Manifest `tagline` max 64 chars. Version lives only in `blender_manifest.toml`. No `bl_info`.

## How changes were verified (handover pass, Dec 2026)
- Baseline = commit `4415b00` (add-on exactly as installed in the user's 5.3, byte-identical). Tests written against it: 20/22, the two failures are the collision bug below. Final: 22/22 on Blender 5.3.0 (scratch profile) and in CI.
- Bug reproduced first, then fixed: object A with data "B" and object B with data "A" → one run gave `A.001`.
- `tests/snapshot.py`, 912 cases, baseline vs final: 900 identical; 12 differ, all `SwapA.001` → `SwapA` (the fix). Two runs of the same code byte-identical.
- Timing, 5,000 objects all renamed: 0.387 s baseline and final (a first fix that temp-renamed everything took 0.732 s; replaced).
- Unused-code pass with an AST script: nothing unreferenced; removed only code that can't run on 5.3 (`GPENCIL` type, runtime type filter, `__main__` block).
- Isolated GUI Blender 5.3 on Windows: zip installs as `bl_ext.user_default.data_name_sync`, panel drawn (`docs/panel.png`), operator renamed `Cube` data to `SM_Cube` with Camera type off. Blender 5.2.5 refuses the zip (min 5.3.0).

## Release checklist
1. Bump `version` in `data_name_sync/blender_manifest.toml` (README badges read it and the release; the release job writes `.github/badges/size.json`).
2. Run the tests locally. Commit and push to `main`. Confirm Tests is green (`gh run list`).
3. `git tag -a vX.Y.Z -m "<notes>"`, then `git push origin vX.Y.Z`.
4. Watch Release (`gh run watch`). Check `gh release view vX.Y.Z` has the zip, and the download-size badge updated. `git pull` (the release adds the badge commit).

## Git and CI
- Single branch `main`, remote `origin`; no other branches. The release job commits `.github/badges/size.json` to `main` as `github-actions[bot]` (`.github/scripts/update-size-badge.sh`, rebase + retry), so `git pull` after a release. Don't hand-edit or delete that file. Small commits, messages say how the change was verified. `.gitattributes` forces LF.
- `tests.yml`: push to main, PRs, manual, and `workflow_call`. Blender 5.3.0 via `.github/scripts/get-blender.sh` (official server + 3 mirrors, curl retries, SHA-256 check); only the tarball is cached. Scratch profile dirs created first. Tests, then build + `extension validate`. **No workflow artifacts**.
- `release.yml`: on tag `v*.*.*` → reuses tests → fetches the tag object explicitly (checkout only gets the commit) → tag must equal the manifest version and be annotated → notes from the tag message → `gh release create --verify-tag` with the zip, title "Data Name Sync vX.Y.Z" → size to `.github/badges/size.json` on `main` (job-token pushes don't trigger Tests).
- `dist/` and `*.zip` are gitignored.
