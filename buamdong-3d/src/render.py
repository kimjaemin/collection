"""사용: render.py <blend> <out_dir> <cam,cam|all> [width] [samples] [night]"""
import bpy, sys, os, math
B, O, C = sys.argv[1:4]; W = int(sys.argv[4]) if len(sys.argv) > 4 else 1920; SP = int(sys.argv[5]) if len(sys.argv) > 5 else 96; night = "night" in sys.argv
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(B)); s = bpy.context.scene; s.cycles.samples = SP; s.render.resolution_percentage = 100
for o in [o for o in bpy.data.objects if o.type == "CAMERA"]:
    if C != "all" and not any(o.name.startswith("cam_"+c) for c in C.split(",")): continue
    top = o.data.type == "ORTHO"; s.render.resolution_x = W; s.render.resolution_y = W if top else W*9//16; s.camera = o
    bpy.data.objects["부암동_행정경계"].hide_render = not (top or "border" in sys.argv)
    for m in bpy.data.materials:   # 수직뷰는 안개 없음, 야경은 어둡게
        e = m.node_tree.nodes.get("대기원근") if m.node_tree else None
        if e: e.inputs[1].default_value = .10 if night else .78
        if e and top: [m.node_tree.links.remove(l) for l in list(m.node_tree.links) if l.to_node.type == "MIX_SHADER" and l.to_socket.name in ("Fac", "Factor")]; [setattr(n.inputs[0], "default_value", 0) for n in m.node_tree.nodes if n.type == "MIX_SHADER"]
    if night:
        bpy.data.materials["외벽"].node_tree.nodes["야간조명"].outputs[0].default_value = 2.6
        sk = next(n for n in s.world.node_tree.nodes if n.type == "TEX_SKY"); sk.sun_elevation = math.radians(-2); sk.sun_rotation = math.radians(270); s.world.node_tree.nodes["Background"].inputs[1].default_value = 1.6; bpy.data.objects["태양"].data.energy = 0
    s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 92
    s.render.filepath = os.path.abspath(f"{O}/{o.name[4:]}{'_야경' if night else ''}.jpg"); bpy.ops.render.render(write_still=True); print("OK", s.render.filepath, flush=True)
