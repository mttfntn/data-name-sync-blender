"""
Blender-side tests for the Data Name Sync add-on.

Run headless, from the repository root, in a scratch profile:
    blender --background --factory-startup --python tests/test_blender.py [-- <addon_parent_dir>]

<addon_parent_dir> is the folder that contains the `data_name_sync` package
(default: the repository root). The add-on is enabled with addon_utils, each
test builds its own scene from scratch and runs the real operator.
Prints PASS/FAIL per test and "N/N passed"; exits with code 1 on failure.
"""

import os
import sys
import tempfile
import traceback

import addon_utils
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
sys.path.insert(0, os.path.abspath(ARGS[0] if ARGS else os.path.join(HERE, "..")))
MODULE = "data_name_sync"

# Every object type that owns a data-block, with a factory for that data.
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


def mod():
    return sys.modules[MODULE]


def settings():
    return bpy.context.scene.data_name_sync


def clean_scene():
    """Empty file content and default settings."""
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.curves, bpy.data.metaballs,
                 bpy.data.hair_curves, bpy.data.pointclouds, bpy.data.volumes,
                 bpy.data.grease_pencils, bpy.data.armatures, bpy.data.lattices,
                 bpy.data.lights, bpy.data.lightprobes, bpy.data.cameras,
                 bpy.data.speakers, bpy.data.images):
        for item in list(coll):
            coll.remove(item)
    for lib in list(bpy.data.libraries):
        bpy.data.libraries.remove(lib)
    s = settings()
    s.prefix = ""
    s.suffix = ""
    s.prefix_underscore = False
    s.suffix_underscore = False
    s.scope = 'ALL'
    s.types = {t[0] for t in mod().DATA_TYPES}


def add(name, data):
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def run():
    return bpy.ops.object.data_name_sync()


# --- registration --------------------------------------------------------------

def test_registered():
    assert hasattr(bpy.types, "OBJECT_OT_data_name_sync")
    assert hasattr(bpy.types, "DATANAMESYNC_PT_panel")
    assert hasattr(bpy.types.Scene, "data_name_sync")
    assert mod().menu_func in bpy.types.VIEW3D_MT_object._dyn_ui_initialize()
    assert bpy.types.DATANAMESYNC_PT_panel.bl_category == "Data Name Sync"


def test_types_cover_every_object_type_with_data():
    all_types = {i.identifier for i in bpy.types.Object.bl_rna.properties['type'].enum_items}
    covered = {t[0] for t in mod().DATA_TYPES}
    assert covered == all_types - {'EMPTY'}, sorted(all_types ^ covered)
    assert covered == set(FACTORIES), sorted(covered ^ set(FACTORIES))
    # default: every type enabled
    clean_scene()
    assert set(settings().types) == covered


# --- naming --------------------------------------------------------------------

def test_build_name():
    f = mod().build_data_name
    assert f("Chair", "", False, "", False) == "Chair"
    assert f("Chair", "", True, "", True) == "Chair"          # underscores need text
    assert f("Chair", "SM", False, "", False) == "SMChair"
    assert f("Chair", "SM", True, "", False) == "SM_Chair"
    assert f("Chair", "", False, "LOD0", False) == "ChairLOD0"
    assert f("Chair", "", False, "LOD0", True) == "Chair_LOD0"
    assert f("Chair", "SM", True, "LOD0", True) == "SM_Chair_LOD0"
    assert f("Chair", "SM", False, "LOD0", True) == "SMChair_LOD0"


def test_every_type_renamed():
    clean_scene()
    objs = {t: add(t.title() + "Obj", make()) for t, make in FACTORIES.items()}
    s = settings()
    s.prefix, s.prefix_underscore, s.suffix, s.suffix_underscore = "P", True, "S", True
    assert run() == {'FINISHED'}
    for t, obj in objs.items():
        assert obj.data.name == "P_%s_S" % obj.name, (t, obj.data.name)


def test_image_empty_not_touched():
    clean_scene()
    img = bpy.data.images.new("MyImage", 4, 4)
    empty = add("ImgEmpty", None)
    empty.empty_display_type = 'IMAGE'
    empty.data = img
    add("Cube", bpy.data.meshes.new("x"))
    assert run() == {'FINISHED'}
    assert img.name == "MyImage"


def test_idempotent():
    clean_scene()
    a = add("Chair", bpy.data.meshes.new("x"))
    run()
    run()
    assert a.data.name == "Chair"
    assert len(bpy.data.meshes) == 1


def test_swapped_names_in_one_run():
    # Regression: object A had data "B" and object B had data "A". Renaming A's
    # data to "A" collided with B's data, giving "A.001" until a second run.
    clean_scene()
    a = add("A", bpy.data.meshes.new("B"))
    b = add("B", bpy.data.meshes.new("A"))
    assert run() == {'FINISHED'}
    assert (a.data.name, b.data.name) == ("A", "B"), (a.data.name, b.data.name)


def test_rotated_names_in_one_run():
    # Three objects whose data names are rotated: A->"C", B->"A", C->"B".
    clean_scene()
    objs = [add("A", bpy.data.meshes.new("C")), add("B", bpy.data.meshes.new("A")),
            add("C", bpy.data.meshes.new("B"))]
    run()
    assert [o.data.name for o in objs] == ["A", "B", "C"], [o.data.name for o in objs]


def test_same_name_different_types():
    # A mesh and a curve may share a name; neither should get ".001".
    clean_scene()
    m = add("Thing", bpy.data.meshes.new("x"))
    c = add("Other", bpy.data.curves.new("Thing", 'CURVE'))
    run()
    assert (m.data.name, c.data.name) == ("Thing", "Other"), (m.data.name, c.data.name)


def test_name_taken_by_unrelated_data():
    # A data-block outside the run keeps its name; ours gets Blender's suffix.
    clean_scene()
    other = bpy.data.meshes.new("Chair")
    other.use_fake_user = True
    a = add("Chair", bpy.data.meshes.new("x"))
    run()
    assert other.name == "Chair"
    assert a.data.name == "Chair.001", a.data.name


# --- scope ---------------------------------------------------------------------

def _three():
    clean_scene()
    objs = [add(n, bpy.data.meshes.new("x" + n)) for n in ("A", "B", "C")]
    for o in objs:
        o.select_set(False)
    return objs


def test_scope_all():
    a, b, c = _three()
    settings().scope = 'ALL'
    run()
    assert [o.data.name for o in (a, b, c)] == ["A", "B", "C"]


def test_scope_selected():
    a, b, c = _three()
    a.select_set(True)
    c.select_set(True)
    settings().scope = 'SELECTED'
    run()
    assert [o.data.name for o in (a, b, c)] == ["A", "xB", "C"]


def test_scope_selected_nothing_selected():
    _three()
    settings().scope = 'SELECTED'
    assert run() == {'CANCELLED'}


def test_scope_active():
    a, b, c = _three()
    bpy.context.view_layer.objects.active = b
    settings().scope = 'ACTIVE'
    run()
    assert [o.data.name for o in (a, b, c)] == ["xA", "B", "xC"]


def test_scope_active_none():
    _three()
    bpy.context.view_layer.objects.active = None
    settings().scope = 'ACTIVE'
    assert run() == {'CANCELLED'}


# --- type filter ---------------------------------------------------------------

def test_type_filter():
    clean_scene()
    objs = {t: add(t.title() + "Obj", make()) for t, make in FACTORIES.items()}
    settings().types = {'CURVE', 'SURFACE'}
    run()
    for t, obj in objs.items():
        assert (obj.data.name == obj.name) == (t in ('CURVE', 'SURFACE')), (t, obj.data.name)


def test_no_types_cancels():
    clean_scene()
    a = add("Chair", bpy.data.meshes.new("x"))
    settings().types = set()
    assert run() == {'CANCELLED'}
    assert a.data.name == "x"


# --- shared and linked data ----------------------------------------------------

def test_shared_data_alphabetical_first():
    clean_scene()
    mesh = bpy.data.meshes.new("x")
    for n in ("Zeta", "Alpha", "Mid"):
        add(n, mesh)
    m = mod()
    counts = m.rename_data(m.target_objects(bpy.context, 'ALL'), settings())
    assert mesh.name == "Alpha", mesh.name
    assert counts == (1, 2, 0), counts


def test_linked_data_skipped():
    clean_scene()
    lib_path = os.path.join(tempfile.mkdtemp(), "lib.blend")
    bpy.data.meshes.new("LibMesh")
    bpy.data.libraries.write(lib_path, set(bpy.data.meshes), fake_user=True)
    clean_scene()
    with bpy.data.libraries.load(lib_path, link=True) as (src, dst):
        dst.meshes = ["LibMesh"]
    linked = dst.meshes[0]
    assert linked.library is not None
    add("UsesLinked", linked)
    local = add("Local", bpy.data.meshes.new("x"))
    m = mod()
    counts = m.rename_data(m.target_objects(bpy.context, 'ALL'), settings())
    assert linked.name == "LibMesh"
    assert local.data.name == "Local"
    assert counts == (1, 0, 1), counts


# --- poll and undo -------------------------------------------------------------

def test_poll_needs_objects_with_data():
    clean_scene()
    assert not bpy.ops.object.data_name_sync.poll()
    add("Empty", None)
    assert not bpy.ops.object.data_name_sync.poll()
    add("Cam", bpy.data.cameras.new("x"))
    assert bpy.ops.object.data_name_sync.poll()


def test_undo_flag():
    assert 'UNDO' in mod().DATANAMESYNC_OT_rename.bl_options


# --- unregister (last) ---------------------------------------------------------

def test_unregister_cleans_up():
    m = mod()
    addon_utils.disable(MODULE, default_set=True)
    assert not hasattr(bpy.types, "OBJECT_OT_data_name_sync")
    assert not hasattr(bpy.types, "DATANAMESYNC_PT_panel")
    assert not hasattr(bpy.types.Scene, "data_name_sync")
    assert m.menu_func not in bpy.types.VIEW3D_MT_object._dyn_ui_initialize()
    addon_utils.enable(MODULE, default_set=True)


TESTS = [v for k, v in list(globals().items()) if k.startswith("test_") and callable(v)]


def main():
    addon_utils.enable(MODULE, default_set=True)
    assert MODULE in sys.modules, "add-on did not load"
    failed = 0
    for t in TESTS:
        try:
            t()
            print("PASS", t.__name__)
        except Exception:
            failed += 1
            print("FAIL", t.__name__)
            traceback.print_exc()
    print("%d/%d passed" % (len(TESTS) - failed, len(TESTS)))
    sys.stdout.flush()
    if failed:
        sys.exit(1)


try:
    main()
except SystemExit:
    raise
except Exception:
    traceback.print_exc()
    sys.exit(1)
