"""Blender 4.5 / Ucupaint 3.0.2. Запуск после сборки сцены."""
import bpy as b, sys, json
from pathlib import Path
from bl_ext.user_default.ucupaint import layer_common, common
folder=Path(b.data.filepath).parent
b.context.preferences.filepaths.save_version=0
b.ops.object.select_all(action='DESELECT')
report={}
for objname in ('Major','Hair'):
 obj=b.data.objects[objname];obj.select_set(True);b.context.view_layer.objects.active=obj
 for index,slot in enumerate(obj.material_slots):
  obj.active_material_index=index
  mat=slot.material
  tile=mat.name[-4:]
  print(tile,flush=True)
  mat.node_tree.nodes.clear()
  out=mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
  bs=mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
  bs.location=(-400,0)
  mat.node_tree.links.new(bs.outputs[0],out.inputs[0])
  node=b.ops.wm.y_quick_ypaint_node_setup(tree_name='Guard_'+tile,enable_ao=True,enable_emission=True,enable_height=False,enable_alpha=tile=='1007',switch_to_material_view=False)
  yp=common.get_active_ypaint_node().node_tree
  channels=[c.name for c in yp.yp.channels];print(channels,flush=True)
  for token,channel in [('BaseColor','Color'),('Metal','Metallic'),('Roughness','Roughness'),('AO','Ambient Occlusion'),('Normal','Normal'),('Emissive','Emission'),('Opacity','Alpha')]:
   if channel not in channels:continue
   img=b.data.images[token+'.'+tile+'.png']
   layer=layer_common.add_new_layer(yp,token+' '+tile,'IMAGE',channels.index(channel),'MIX','MIX','NORMAL_MAP','UV',obj.data.uv_layers.active.name,image=img)
   print(layer.name,flush=True)
  report[tile]=[l.name for l in yp.yp.layers]
 obj.select_set(False)
b.context.view_layer.objects.active=b.data.objects['Major'];b.data.objects['Major'].select_set(True)
b.ops.wm.save_as_mainfile(filepath=str(folder/'Paint.blend'),compress=True,relative_remap=True)
print('PAINT_OK',report)


