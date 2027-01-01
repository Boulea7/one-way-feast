import bpy
sc=bpy.context.scene
sc.frame_start=1; sc.frame_end=192
sc.render.engine='BLENDER_EEVEE'
sc.render.resolution_x=640; sc.render.resolution_y=360; sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'; sc.render.film_transparent=False
sc.render.filepath=str(__import__('pathlib').Path(__file__).resolve().parents[1]/'frames'/'f')
bpy.ops.render.render(animation=True)
