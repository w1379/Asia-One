"""Distance-aware antialiasing for fine rooms, roadway lamps and wind ripples."""
import bpy
import numpy as np

def mip(im,step,cache):
    tag=(im.name,step)
    if tag in cache:return cache[tag]
    w,h=im.size
    x=np.empty(h*w*4,np.float32);im.pixels.foreach_get(x)
    reduced=x.reshape(h//step,step,w//step,step,4).mean(axis=(1,3),dtype=np.float32)
    # Keep the mean of even the tiniest lamps in float; an 8-bit alpha packed
    # flat would extinguish the scattered sixteenth-of-a-pixel intersections.
    out=bpy.data.images.new('Film / '+im.name[:38]+' / footprint '+str(step),width=w//step,height=h//step,alpha=True,float_buffer=True)
    out.colorspace_settings.name='Non-Color';out.alpha_mode='CHANNEL_PACKED'
    out.pixels.foreach_set(reduced.ravel());out.update();out.pack()
    cache[tag]=out;return out

def footprint(nt,node,steps,dist,cache):
    # All images used here are authored linear data plus independent occupancy.
    source=node.image
    coord=node.inputs['Vector'].links[0].from_socket if node.inputs['Vector'].is_linked else None
    outgoing=[[(l.to_socket) for l in p.links] for p in node.outputs]
    if not any(outgoing):return
    eye=nt.nodes.new('ShaderNodeCameraData');eye.label='Optical distance to facade'
    previous=list(node.outputs)
    for stride,(near,far) in zip(steps,dist):
        tex=nt.nodes.new('ShaderNodeTexImage');tex.image=mip(source,stride,cache);tex.interpolation='Linear'
        tex.label='Area-averaged district / '+str(stride)+' texels';tex.extension=node.extension
        if coord:nt.links.new(coord,tex.inputs[0])
        ramp=nt.nodes.new('ShaderNodeMapRange');ramp.interpolation_type='SMOOTHERSTEP'
        ramp.inputs['From Min'].default_value=near;ramp.inputs['From Max'].default_value=far
        nt.links.new(eye.outputs['View Distance'],ramp.inputs[0])
        for j,targets in enumerate(outgoing):
            if targets:
                mix=nt.nodes.new('ShaderNodeMix');mix.data_type='RGBA' if j==0 else 'FLOAT'
                sockets={s.name:s for s in mix.inputs if s.enabled}
                nt.links.new(ramp.outputs[0],sockets['Factor'])
                nt.links.new(previous[j],sockets['A']);nt.links.new(tex.outputs[j],sockets['B'])
                previous[j]=next(s for s in mix.outputs if s.enabled)
    for output,targets in zip(previous,outgoing):
        for target in targets:nt.links.new(output,target)

def apply(sc):
    cache={}
    for group in (n for n in bpy.data.node_groups if n.name.startswith('Inhabited rooms /')):
        for n in list(group.nodes):
            if n.type=='TEX_IMAGE':
                steps=(8,32) if 'finish and occupancy' in n.image.name else (4,16)
                footprint(group,n,steps,((.9,4.4),(5.2,19.)),cache)
    for mat in bpy.data.materials:
        if mat.name.startswith(('City / Boulevard /','City / Regional boulevard','City / Collector avenue','City / Local street')):
            graph=mat.node_tree
            for n in list(graph.nodes):
                if n.type=='TEX_IMAGE':footprint(graph,n,(4,16),((1.6,5.6),(8.,25.)),cache)
    for g in (n for n in bpy.data.node_groups if n.name.startswith('Cladding /')):
        for t in g.nodes:
            if t.type=='TEX_IMAGE' and t.interpolation=='Closest':t.interpolation='Linear'
    for name in ('LUYIN 02 / jade water, crossed wind ripples','Municipal landscape / shallow water over river gravels'):
        nt=bpy.data.materials[name].node_tree
        p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
        if p.inputs['Roughness'].is_linked:
            prev=p.inputs['Roughness'].links[0].from_socket
            floor=nt.nodes.new('ShaderNodeMath');floor.operation='MAXIMUM';floor.inputs[1].default_value=.21
            nt.links.new(prev,floor.inputs[0]);nt.links.new(floor.outputs[0],p.inputs['Roughness'])
        else:p.inputs['Roughness'].default_value=.205
        for n in nt.nodes:
            if n.type=='BUMP' and not n.inputs['Strength'].is_linked:n.inputs['Strength'].default_value*=.72
    glare=next(n for n in sc.compositing_node_group.nodes if n.type=='GLARE')
    glare.inputs['Quality'].default_value='High';glare.inputs['Smoothness'].default_value=.5
    sc['Area-integrated facade and lamp maps']=len(cache)
