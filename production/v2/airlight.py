"""Very dilute air between the observer, the inner surface and the three suns."""
import math
import bpy


def build():
    coll=next(c for c in bpy.data.collections if c.name.startswith('05  |  Zero-g'))
    n=96
    vertices=[(x,4.011*math.cos(math.tau*i/n),4.011*math.sin(math.tau*i/n))
              for x in (-.012,45.012) for i in range(n)]
    faces=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    faces.extend([tuple(range(n-1,-1,-1)),tuple(range(n,2*n))])
    me=bpy.data.meshes.new('Pressure volume / inhabited atmosphere');me.from_pydata(vertices,[],faces);me.update()
    ob=bpy.data.objects.new('Air / shadow-side molecular scattering',me);coll.objects.link(ob);ob.display_type='WIRE'
    mat=bpy.data.materials.new('Air / distance haze in the pressurised cylinder');mat.use_nodes=True
    nt=mat.node_tree;nt.nodes.clear()
    vol=nt.nodes.new('ShaderNodeVolumeScatter')
    vol.inputs['Color'].default_value=(.50,.64,.84,1)
    vol.inputs['Density'].default_value=.013
    vol.inputs['Anisotropy'].default_value=.33
    out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(vol.outputs[0],out.inputs['Volume'])
    me.materials.append(mat)
    for ob in bpy.data.objects:
        if ob.type=='LIGHT' and ob.name.startswith('Fusion ') and '| light' in ob.name:
            ob.visible_volume_scatter=True
            ob.data.volume_factor=.19
    # Reduce the negative's homogeneous far-distance veil. The new layer is
    # lit by the world rather than a screen-facing overlay.
    tree=bpy.context.scene.compositing_node_group
    gain=next(n for n in tree.nodes if n.bl_idname=='ShaderNodeMath' and n.operation=='MULTIPLY')
    for f,val in ((1,0.),(120,0.),(121,.39),(248,.39),(384,.43),(576,.43)):
        gain.inputs[1].default_value=val;gain.inputs[1].keyframe_insert(data_path='default_value',frame=f)
