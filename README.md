# Data Name Sync for Blender

[![Blender](https://img.shields.io/badge/dynamic/toml?url=https%3A%2F%2Fraw.githubusercontent.com%2Fmttfntn%2Fdata-name-sync-blender%2Fmain%2Fdata_name_sync%2Fblender_manifest.toml&query=%24.blender_version_min&label=Blender&color=E87D0D&logo=blender&logoColor=white)](https://www.blender.org/download/)
[![Release](https://img.shields.io/github/v/release/mttfntn/data-name-sync-blender)](https://github.com/mttfntn/data-name-sync-blender/releases/latest)
[![Download size](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fmttfntn%2Fdata-name-sync-blender%2Fmain%2F.github%2Fbadges%2Fsize.json)](https://github.com/mttfntn/data-name-sync-blender/releases/latest)
[![Tests](https://github.com/mttfntn/data-name-sync-blender/actions/workflows/tests.yml/badge.svg)](https://github.com/mttfntn/data-name-sync-blender/actions/workflows/tests.yml)
[![License](https://img.shields.io/github/license/mttfntn/data-name-sync-blender)](LICENSE)
[![Language](https://img.shields.io/github/languages/top/mttfntn/data-name-sync-blender)](https://github.com/mttfntn/data-name-sync-blender)

Renames each object's **data** (its mesh, curve, armature, camera, light, …) after the **object** that uses it, in one click, with an optional prefix and suffix.

An object called `Chair` whose mesh is still called `Cube.004` gets a mesh called `Chair`, or `SM_Chair_LOD0` with a prefix and suffix. Useful before exporting to a game engine or handing a file to someone else, where data names show up.

<img src="docs/panel.png" alt="The Data Name Sync panel in the 3D Viewport sidebar" width="370">

**Requires Blender 5.3.** No other version is supported.

## Installation
1. Download `data_name_sync-<version>.zip` from the [latest release](https://github.com/mttfntn/data-name-sync-blender/releases/latest).
2. In Blender, open **Edit › Preferences › Get Extensions**.
3. Open the **▾** menu at the top right, choose **Install from Disk…** and pick the zip.
4. The add-on is enabled automatically. If not, enable it under **Add-ons** (search "Data Name Sync").

To update, install the new zip the same way. It replaces the old version.

## How to use
Open the sidebar in the 3D Viewport (**N**) and the **Data Name Sync** tab. Set the options, then click **Sync Data Names**. The same command is in the 3D Viewport's **Object** menu and in the F3 search. It can be undone with Ctrl+Z.

| Setting | Default | What it does |
|---|---|---|
| Prefix | empty | Text added before the object name |
| Prefix Underscore | off | Puts `_` between the prefix and the name (only when there is a prefix) |
| Suffix | empty | Text added after the object name |
| Suffix Underscore | off | Puts `_` between the name and the suffix (only when there is a suffix) |
| Apply To | All | **All** objects in the scene, the **Selected** ones, or only the **Active** one |
| Types | all on | One toggle per object type: Mesh, Curve, Surface (NURBS), Metaball, Text, Hair Curves, Point Cloud, Volume, Grease Pencil, Armature, Lattice, Light, Light Probe, Camera, Speaker. Hover an icon to see its name |

The settings are saved in each .blend file, so every project keeps its own prefix and suffix.

After a run, the status bar says what happened, for example *Renamed 12 data-blocks, 2 shared users skipped*.

## Good to know
- **Empties are never touched.** They have no data. An image empty's data is its image, and that is left alone.
- **Shared data** (linked duplicates, Alt+D) is named after the alphabetically first object that uses it. The other objects count as "shared users skipped".
- **Linked data** from another .blend file can't be renamed and is skipped ("linked skipped").
- **Names already taken.** Swapped or rotated names are handled in one run: if `A` uses data `B` and `B` uses data `A`, you get `A` and `B`, not `A.001`. But if another data-block of the same type that isn't part of the run already has the name (for example a mesh with a fake user, or one used in another scene), it keeps that name and Blender adds `.001` to the new one.
- Each data type has its own names: a mesh and a curve can both be called `Chair`.
- It is a one-off command, not a live sync: rename an object later and run it again.

## Contributing
Bug reports, ideas and pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). Security problems go through [SECURITY.md](SECURITY.md).

## For developers
- [HANDOVER.md](HANDOVER.md): how the project works and how to change, test and release it.
- [AGENTS.md](AGENTS.md): the same, compact, for AI coding assistants.

## License
[GPL-3.0-or-later](LICENSE). © Matteo Fontana.
