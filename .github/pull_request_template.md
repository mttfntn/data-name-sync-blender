## What this changes

<!-- What does the pull request do, and why? Link the issue it fixes, e.g. "Fixes #12". -->

## How it was tested

- [ ] `blender --background --factory-startup --python tests/test_blender.py` passes in an isolated Blender 5.3 (existing scratch `BLENDER_USER_*` dirs, see CONTRIBUTING.md)
- [ ] For a bug fix: a new test that fails without the fix
- [ ] Behaviour compared with the previous version using `tests/snapshot.py`, every difference explained
- [ ] Tried by hand in Blender (built zip, scratch profile) if it changes what users see

## Checklist

- [ ] `build_data_name`, `target_objects`, `rename_data`, `DATA_TYPES` keep their names (the tests use them)
- [ ] No docstrings on Operator / Panel / PropertyGroup classes (they become tooltips)
- [ ] Comments match the code
- [ ] README updated if users will notice the change
