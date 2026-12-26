"""Light travels inside the glass rods. No extra bead is counted as a stop."""


def wire(material, marker, hue):
    nt = material.node_tree
    output = nt.nodes["Material Output"]
    bsdf = nt.nodes["Principled BSDF"]
    output.location = (785,40)
    uv = nt.nodes.new("ShaderNodeTexCoord")
    uv.object = marker
    uv.location = (-915,450)
    radius = nt.nodes.new("ShaderNodeVectorMath")
    radius.operation = "LENGTH"
    radius.location = (-654,450)
    falloff = nt.nodes.new("ShaderNodeMapRange")
    falloff.interpolation_type = "SMOOTHERSTEP"
    for i,v in enumerate((.121,.436,25,0),1):
        falloff.inputs[i].default_value = v
    falloff.location = (-402,450)
    glow = nt.nodes.new("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (*hue,1)
    glow.location = (-118,450)
    additive = nt.nodes.new("ShaderNodeAddShader")
    additive.location = (430,132)
    nt.links.new(uv.outputs["Object"],radius.inputs[0])
    nt.links.new(radius.outputs["Value"],falloff.inputs[0])
    nt.links.new(falloff.outputs[0],glow.inputs["Strength"])
    nt.links.new(bsdf.outputs[0],additive.inputs[0])
    nt.links.new(glow.outputs[0],additive.inputs[1])
    nt.links.new(additive.outputs[0],output.inputs["Surface"])
