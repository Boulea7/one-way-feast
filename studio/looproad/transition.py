"""A material dissolve preserves the live camera and both continuous traces."""
import bpy
from objects import S,key,switch,amber,rose,violet,mint


def chart(work):
    name='IS 50V • eastern capital area'
    plate=bpy.data.images.get(name)
    if plate is None:
        raw=(work/'relief.png').read_bytes()
        plate=bpy.data.images.new(name,width=1,height=1)
        plate.source='FILE'
        plate.filepath='//relief.png'
        plate.pack(data=raw,data_len=len(raw))
    return plate


def fade(work,r,root):
    # Instead of cross-fading rendered frames, turn the model into the chart
    # at every surface point. World xy in the town and relief share one origin.
    group=bpy.data.node_groups.new('Return to chart','ShaderNodeTree')
    group.interface.new_socket(name='Sculpture',in_out='INPUT',socket_type='NodeSocketShader')
    group.interface.new_socket(name='Surface',in_out='OUTPUT',socket_type='NodeSocketShader')
    def node(t,x,y):
        n=group.nodes.new(t)
        n.location=(x,y)
        return n
    join=group.links.new
    src=node('NodeGroupInput',-40,190)
    tex=node('ShaderNodeTexCoord',-980,0)
    tex.object=root
    add=node('ShaderNodeVectorMath',-762,0)
    add.operation='ADD'
    add.inputs[1].default_value=(-r['offset'][0]+5,r['width']-r['offset'][1]-5,0.)
    join(tex.outputs['Object'],add.inputs[0])
    scale=node('ShaderNodeVectorMath',-550,0)
    scale.operation='SCALE'
    scale.inputs['Scale'].default_value=1./r['width']
    join(add.outputs[0],scale.inputs[0])
    img=node('ShaderNodeTexImage',-343,0)
    img.image=chart(work)
    join(scale.outputs[0],img.inputs[0])
    emission=node('ShaderNodeEmission',-49,0)
    join(img.outputs['Color'],emission.inputs[0])
    emission.inputs[1].default_value=.86
    mix=node('ShaderNodeMixShader',173,0)
    join(src.outputs[0],mix.inputs[1])
    join(emission.outputs[0],mix.inputs[2])
    for f,w in [(532,0.),(547,.42),(558,.94),(563,1.)]:
        mix.inputs[0].default_value=w
        key(mix.inputs[0],f,'default_value')
    out=node('NodeGroupOutput',378,0)
    join(mix.outputs[0],out.inputs['Surface'])
    for mat in list(bpy.data.materials):
        if mat in (amber,violet,rose,mint) or not mat.node_tree: continue
        tree=mat.node_tree
        dst=tree.nodes.get('Material Output')
        if dst is None or not dst.inputs[0].links: continue
        shader=dst.inputs[0].links[0].from_socket
        n=tree.nodes.new('ShaderNodeGroup')
        n.node_tree=group
        n.location=(311,0)
        dst.location=(590,0)
        tree.links.new(shader,n.inputs[0])
        tree.links.new(n.outputs[0],dst.inputs[0])
    # The mountain silhouettes are only part of the ground-level horizon.
    switch(bpy.data.objects['The high country'],1,480)
