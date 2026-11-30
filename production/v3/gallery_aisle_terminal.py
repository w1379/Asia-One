"""Fit the refined terminal square to the long axis of the boarding-gallery tiles."""
import bpy

import gallery_console


INSTALLATION = 'North gallery / longitudinal aisle'


def build(scene):
    """Replace the six dedicated terminal parts in an open refined scene, in memory."""
    column = scene.objects['N01 / terminal chassis, column and anchored flange']
    collection = column.users_collection[0]
    if collection.get('Installation') == INSTALLATION:
        return collection
    display = scene.objects['N01 / passenger wayfinder LCD']
    root = column.parent
    original = {o.name: o for o in collection.objects}
    if (collection.name != gallery_console.NAME or len(original) != 6
            or any(o.parent != root or len(o.users_collection) != 1 for o in original.values())):
        raise ValueError('Expected the six dedicated N01 parts in the refined gallery')
    image = next(node.image for node in display.active_material.node_tree.nodes
                 if node.type == 'TEX_IMAGE')
    # Local +X is the 2.615 m deck tile edge and the longitudinal track direction;
    # +Y is cross-aisle toward the lift car. A passenger at y=3.3 looks toward
    # +Y from the open platform. The cabinet and bezel both run along +X.
    staging = bpy.data.collections.new(INSTALLATION)
    try:
        gallery_console.assemble(staging, root, image, base_heading=90, head_heading=90,
                                 pitch_degrees=34, cant_degrees=0)
        replacements = {o.name.rsplit('.', 1)[0]: o for o in staging.objects}
        if replacements.keys() != original.keys() or len(staging.objects) != len(original):
            raise ValueError('The rebuilt parts do not match the refined terminal')
    except Exception:
        for obj in list(staging.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(staging)
        raise
    for name, previous in original.items():
        part = replacements[name]
        part.pass_index = previous.pass_index
        collection.objects.link(part)
        bpy.data.objects.remove(previous, do_unlink=True)
        part.name = name
    bpy.data.collections.remove(staging)
    collection['Installation'] = INSTALLATION
    return collection
