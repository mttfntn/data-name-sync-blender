# SPDX-License-Identifier: GPL-3.0-or-later
"""
Data Name Sync: renames each object's data-block (mesh, curve, surface, text,
armature, camera, light, ...) after the object that uses it, with an optional
prefix and suffix. Standalone version of the Meshes Renamer from MFTK,
extended from meshes to every object type that has data.

How the pieces fit together:
- DATA_TYPES lists the object types whose data can be renamed (all but Empty).
- The settings live on the scene (Scene.data_name_sync), so each .blend keeps
  its own prefix, suffix, scope and type filter.
- The operator OBJECT_OT_data_name_sync picks the objects (target_objects),
  then rename_data() computes each new name (build_data_name) and applies it.
- A panel in the 3D Viewport sidebar (tab "Data Name Sync") shows the settings
  and the button; the operator is also in the 3D Viewport's Object menu.
"""

import bpy
from bpy.props import BoolProperty, EnumProperty, PointerProperty, StringProperty


# Object types that own a renameable data-block, in panel order:
# (identifier, label, icon). Empties are left out: they have no data, or an
# Image when shown as an image empty, and that image must not be renamed.
# This is every Object.type of Blender 5.3 except 'EMPTY' (checked by the tests).
DATA_TYPES = (
    ('MESH', "Mesh", 'OUTLINER_OB_MESH'),
    ('CURVE', "Curve", 'OUTLINER_OB_CURVE'),
    ('SURFACE', "Surface (NURBS)", 'OUTLINER_OB_SURFACE'),
    ('META', "Metaball", 'OUTLINER_OB_META'),
    ('FONT', "Text", 'OUTLINER_OB_FONT'),
    ('CURVES', "Hair Curves", 'OUTLINER_OB_CURVES'),
    ('POINTCLOUD', "Point Cloud", 'OUTLINER_OB_POINTCLOUD'),
    ('VOLUME', "Volume", 'OUTLINER_OB_VOLUME'),
    ('GREASEPENCIL', "Grease Pencil", 'OUTLINER_OB_GREASEPENCIL'),
    ('ARMATURE', "Armature", 'OUTLINER_OB_ARMATURE'),
    ('LATTICE', "Lattice", 'OUTLINER_OB_LATTICE'),
    ('LIGHT', "Light", 'OUTLINER_OB_LIGHT'),
    ('LIGHT_PROBE', "Light Probe", 'OUTLINER_OB_LIGHTPROBE'),
    ('CAMERA', "Camera", 'OUTLINER_OB_CAMERA'),
    ('SPEAKER', "Speaker", 'OUTLINER_OB_SPEAKER'),
)
DATA_TYPE_IDS = {t[0] for t in DATA_TYPES}


def build_data_name(object_name, prefix, prefix_underscore, suffix, suffix_underscore):
    """Return the data name for an object: [prefix[_]]object_name[[_]suffix].

    An underscore option only has an effect when its prefix or suffix is set.
    """
    name = object_name
    if prefix:
        name = f"{prefix}{'_' if prefix_underscore else ''}{name}"
    if suffix:
        name = f"{name}{'_' if suffix_underscore else ''}{suffix}"
    return name


def target_objects(context, scope):
    """Return the objects to process for a scope: 'ALL', 'SELECTED' or 'ACTIVE'.

    'ALL' means every object in the current scene. Objects of any type are
    returned; rename_data() filters them by type.
    """
    if scope == 'ACTIVE':
        obj = context.view_layer.objects.active
        return [obj] if obj else []
    if scope == 'SELECTED':
        return list(context.selected_objects)
    return list(context.scene.objects)


def rename_data(objects, settings):
    """Rename the data-blocks of the given objects after the objects.

    Only objects whose type is enabled in settings.types are used. Data linked
    from a library file can't be renamed and is skipped. Data shared by several
    objects is named after the alphabetically first of them; the others count
    as skipped. Returns (renamed, skipped_shared, skipped_linked).

    Renaming happens in two passes: data-blocks holding a name that another
    rename in this run wants first get a temporary name, then everything gets
    its final name. Otherwise, when two objects' data names are swapped, the
    first rename would collide with a name the second is about to give up, and
    Blender would add ".001".
    """
    types = set(settings.types)
    renamed = 0
    skipped_shared = 0
    skipped_linked = 0
    done = set()
    changes = []

    # Sorted so data shared by several objects is always named after
    # the alphabetically first one, whatever the scene order.
    for obj in sorted(objects, key=lambda o: o.name):
        if obj.type not in types or obj.data is None:
            continue
        data = obj.data
        if data.library is not None:
            skipped_linked += 1
            continue
        key = data.as_pointer()
        if key in done:
            # Data shared by several objects (linked duplicates).
            skipped_shared += 1
            continue
        done.add(key)

        new_name = build_data_name(
            obj.name,
            settings.prefix,
            settings.prefix_underscore,
            settings.suffix,
            settings.suffix_underscore,
        )
        if data.name != new_name:
            changes.append((data, new_name))
        renamed += 1

    # Pass 1: data-blocks that hold a name another rename in this run wants get
    # a temporary name, so that name is free in pass 2. Names are unique per
    # data type (a mesh and a curve can share one), hence the type in the key.
    wanted = {(type(data), new_name) for data, new_name in changes}
    for i, (data, _new_name) in enumerate(changes):
        if (type(data), data.name) in wanted:
            data.name = "data_name_sync_tmp_%d" % i
    # Pass 2: final names. A name still held by a data-block outside this run
    # stays with it, and Blender gives ours a ".001" suffix.
    for data, new_name in changes:
        data.name = new_name

    return renamed, skipped_shared, skipped_linked


# Settings stored on each scene (Scene.data_name_sync).
class DATANAMESYNC_PG_settings(bpy.types.PropertyGroup):
    prefix: StringProperty(
        name="Prefix",
        description="Text added before the object name",
        default="",
    )
    prefix_underscore: BoolProperty(
        name="Prefix Underscore",
        description="Add an underscore between the prefix and the object name",
        default=False,
    )
    suffix: StringProperty(
        name="Suffix",
        description="Text added after the object name",
        default="",
    )
    suffix_underscore: BoolProperty(
        name="Suffix Underscore",
        description="Add an underscore between the object name and the suffix",
        default=False,
    )
    scope: EnumProperty(
        name="Apply To",
        description="Which objects get their data renamed",
        items=(
            ('ALL', "All", "Every object in the current scene"),
            ('SELECTED', "Selected", "Selected objects"),
            ('ACTIVE', "Active", "The active object only"),
        ),
        default='ALL',
    )
    types: EnumProperty(
        name="Types",
        description="Object types whose data gets renamed",
        items=[(i, label, label, icon, 1 << n) for n, (i, label, icon) in enumerate(DATA_TYPES)],
        options={'ENUM_FLAG'},
        default=DATA_TYPE_IDS,
    )


# Operator object.data_name_sync: runs rename_data() with the scene's settings
# and reports what it did. No docstring: Blender would show it as the tooltip.
class DATANAMESYNC_OT_rename(bpy.types.Operator):
    bl_idname = "object.data_name_sync"
    bl_label = "Sync Data Names"
    bl_description = "Rename object data (meshes, curves, armatures, ...) after the objects that use it"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        scene = context.scene
        if scene is None or not any(o.type in DATA_TYPE_IDS for o in scene.objects):
            cls.poll_message_set("No objects with data in the scene")
            return False
        return True

    def execute(self, context):
        settings = context.scene.data_name_sync
        if not settings.types:
            self.report({'WARNING'}, "No object types enabled")
            return {'CANCELLED'}

        objects = target_objects(context, settings.scope)
        renamed, shared, linked = rename_data(objects, settings)

        if renamed == 0 and shared == 0 and linked == 0:
            self.report({'WARNING'}, "No matching objects to rename")
            return {'CANCELLED'}

        message = f"Renamed {renamed} data-block{'s' if renamed != 1 else ''}"
        if shared:
            message += f", {shared} shared user{'s' if shared != 1 else ''} skipped"
        if linked:
            message += f", {linked} linked skipped"
        self.report({'INFO'}, message)
        return {'FINISHED'}


# Sidebar panel (3D Viewport › N › Data Name Sync): prefix and suffix, scope
# buttons, one icon toggle per object type, and the run button.
class DATANAMESYNC_PT_panel(bpy.types.Panel):
    bl_label = "Data Name Sync"
    bl_idname = "DATANAMESYNC_PT_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Data Name Sync"

    def draw(self, context):
        layout = self.layout
        settings = context.scene.data_name_sync

        col = layout.column(align=True)
        col.prop(settings, "prefix")
        col.prop(settings, "prefix_underscore")

        col = layout.column(align=True)
        col.prop(settings, "suffix")
        col.prop(settings, "suffix_underscore")

        layout.label(text="Apply To")
        row = layout.row(align=True)
        row.prop(settings, "scope", expand=True)

        layout.label(text="Types")
        grid = layout.grid_flow(row_major=True, columns=5, even_columns=True, align=True)
        for identifier, _label, icon in DATA_TYPES:
            grid.prop_enum(settings, "types", identifier, text="", icon=icon)

        row = layout.row()
        row.scale_y = 1.4
        row.operator(DATANAMESYNC_OT_rename.bl_idname, icon='SORTALPHA')


def menu_func(self, context):
    """Add the operator to the 3D Viewport's Object menu."""
    self.layout.operator(DATANAMESYNC_OT_rename.bl_idname, icon='SORTALPHA')


classes = (
    DATANAMESYNC_PG_settings,
    DATANAMESYNC_OT_rename,
    DATANAMESYNC_PT_panel,
)


def register():
    """Register the classes, the scene settings and the Object menu entry."""
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.data_name_sync = PointerProperty(type=DATANAMESYNC_PG_settings)
    bpy.types.VIEW3D_MT_object.append(menu_func)


def unregister():
    """Undo register(), in reverse order."""
    bpy.types.VIEW3D_MT_object.remove(menu_func)
    del bpy.types.Scene.data_name_sync
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
