"""Dusk on the water, in the local metre survey of Luyin's two banks."""
import bpy

from river_ward.common import point
from river_ward.water_surface import SURFACE


def reservoir_scatter():
    """A shallow layer of suspended sediment just under the wind-ruffled surface."""
    tree = bpy.data.materials[SURFACE].node_tree
    surface = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL')
    glass = next(n for n in tree.nodes if n.type == 'BSDF_GLASS')
    normal = glass.inputs['Normal'].links[0].from_socket
    normal.node.inputs['Distance'].default_value = .00145
    scatter = tree.nodes.new('ShaderNodeBsdfDiffuse')
    scatter.label = 'Blue-green subsurface return in the sheltered reach'
    scatter.location = (glass.location.x, glass.location.y - 245)
    scatter.inputs['Color'].default_value = (.0075, .018, .019, 1)
    scatter.inputs['Roughness'].default_value = .25
    tree.links.new(normal, scatter.inputs['Normal'])
    combined = tree.nodes.new('ShaderNodeAddShader')
    combined.location = (glass.location.x + 220, glass.location.y)
    surface.location.x = combined.location.x + 215
    tree.links.new(glass.outputs[0], combined.inputs[0])
    tree.links.new(scatter.outputs[0], combined.inputs[1])
    tree.links.new(combined.outputs[0], surface.inputs['Surface'])


def apply(scene):
    lights = bpy.data.collections.new('River film / reflected vault light')
    scene.collection.children.link(lights)
    # The wide vault and the last lit reach form long soft reflections in the
    # water. Both stay in world space, so the launch goes into shadow at the bridge.
    for name, eye, aim, size, watts, color in [
        ('Vault across the reach', (70, 112, 115), (48, 148, 0), 250, .52, (.50, .72, 1)),
        ('Last sun along the wharf', (-170, 273, 70), (30, 140, 2), 106, .31, (1, .64, .38)),
    ]:
        lamp = bpy.data.lights.new(name, 'AREA')
        lamp.shape = 'DISK'
        lamp.size = size / 1000
        lamp.energy = watts
        lamp.color = color
        ob = bpy.data.objects.new(name, lamp)
        lights.objects.link(ob)
        ob.location = point(*eye)
        ob.rotation_euler = (point(*aim) - ob.location).to_track_quat('-Z', 'Y').to_euler()
        ob.visible_volume_scatter = False
        ob.visible_glossy = False

    water = bpy.data.materials[SURFACE].node_tree
    clock = next(n for n in water.nodes if n.label.startswith('Seconds from'))
    clock.label = 'Wind clock at 30 frames per second'
    clock.outputs[0].driver_add('default_value').driver.expression = '(frame - 1) / 30.0 + 15.7833'
    reservoir_scatter()
    scene.view_settings.exposure = .28



