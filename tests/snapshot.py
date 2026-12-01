"""
Behaviour snapshot used to prove that changes don't alter what Data Name Sync does.

For every combination of prefix (none / "SM"), prefix underscore, suffix
(none / "LOD0"), suffix underscore, scope (All / Selected / Active) and type
filter (all, none, each single type, two mixed sets), it rebuilds the same
scene and runs the operator. The scene has one object of every type with data,
a mesh shared by three objects, an image empty, two objects whose data names
are swapped, and a data name already taken by an unrelated mesh; some objects
are selected and one is active. It records the operator result and the data
name of every object. Writes JSON (sorted keys, so files diff cleanly).

    blender --background --factory-startup --python tests/snapshot.py -- <addon_parent_dir> <out.json>

Run it on the old code and on the new code and compare the two files.
"""

import itertools
import json
import os
import sys

import addon_utils
import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, os.path.abspath(ARGS[0]))
OUT = ARGS[1]
MODULE = "data_name_sync"

FACTORIES = {
    'MESH': lambda: bpy.data.meshes.new("d"),
    'CURVE': lambda: bpy.data.curves.new("d", 'CURVE'),
    'SURFACE': lambda: bpy.data.curves.new("d", 'SURFACE'),
    'FONT': lambda: bpy.data.curves.new("d", 'FONT'),
    'META': lambda: bpy.data.metaballs.new("d"),
    'CURVES': lambda: bpy.data.hair_curves.new("d"),
    'POINTCLOUD': lambda: bpy.data.pointclouds.new("d"),
    'VOLUME': lambda: bpy.data.volumes.new("d"),
    'GREASEPENCIL': lambda: bpy.data.grease_pencils.new("d"),
    'ARMATURE': lambda: bpy.data.armatures.new("d"),
    'LATTICE': lambda: bpy.data.lattices.new("d"),
    'LIGHT': lambda: bpy.data.lights.new("d", 'POINT'),
    'LIGHT_PROBE': lambda: bpy.data.lightprobes.new("d", 'SPHERE'),
    'CAMERA': lambda: bpy.data.cameras.new("d"),
    'SPEAKER': lambda: bpy.data.speakers.new("d"),
}

TYPE_SETS = (
    [("all", set(FACTORIES)), ("none", set())]
    + [(t, {t}) for t in FACTORIES]
    + [("geometry", {'MESH', 'CURVE', 'SURFACE', 'FONT', 'META'}),
       ("scene", {'LIGHT', 'CAMERA', 'SPEAKER', 'LIGHT_PROBE'})]
)


def clear():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.curves, bpy.data.metaballs,
                 bpy.data.hair_curves, bpy.data.pointclouds, bpy.data.volumes,
                 bpy.data.grease_pencils, bpy.data.armatures, bpy.data.lattices,
                 bpy.data.lights, bpy.data.lightprobes, bpy.data.cameras,
                 bpy.data.speakers, bpy.data.images):
        for item in list(coll):
            coll.remove(item)


def build_scene():
    clear()
    sc = bpy.context.scene

    def add(name, data):
        o = bpy.data.objects.new(name, data)
        sc.collection.objects.link(o)
        o.select_set(False)
        return o

    for t, make in FACTORIES.items():
        add(t.title() + "Obj", make())
    shared = bpy.data.meshes.new("shared")
    for n in ("ShareZ", "ShareA", "ShareM"):
        add(n, shared)
    img = bpy.data.images.new("MyImage", 4, 4)
    e = add("ImgEmpty", None)
    e.empty_display_type = 'IMAGE'
    e.data = img
    add("SwapA", bpy.data.meshes.new("SwapB"))
    add("SwapB", bpy.data.meshes.new("SwapA"))
    taken = bpy.data.meshes.new("Taken")
    taken.use_fake_user = True
    add("Taken", bpy.data.meshes.new("x"))
    for n in ("MeshObj", "CurveObj", "ShareM", "SwapA", "CameraObj"):
        bpy.data.objects[n].select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects["SurfaceObj"]


def state():
    names = {o.name: (o.data.name if o.data else None) for o in bpy.data.objects}
    names["#unrelated"] = sorted(m.name for m in bpy.data.meshes if m.use_fake_user)
    names["#images"] = sorted(i.name for i in bpy.data.images)
    return names


def main():
    addon_utils.enable(MODULE, default_set=True)
    s = bpy.context.scene.data_name_sync
    out = {}
    for prefix, pu, suffix, su, scope, (tname, types) in itertools.product(
            ("", "SM"), (False, True), ("", "LOD0"), (False, True),
            ('ALL', 'SELECTED', 'ACTIVE'), TYPE_SETS):
        build_scene()
        s.prefix, s.prefix_underscore = prefix, pu
        s.suffix, s.suffix_underscore = suffix, su
        s.scope = scope
        s.types = types
        result = sorted(bpy.ops.object.data_name_sync())
        key = "%s|%d|%s|%d|%s|%s" % (prefix, pu, suffix, su, scope, tname)
        out[key] = {"result": result, "names": state()}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print("Wrote %d cases to %s" % (len(out), OUT))


main()
