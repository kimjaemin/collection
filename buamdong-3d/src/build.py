"""scene.pkl + 텍스처 -> buamdong.blend. 사용: build.py <in_dir> <out.blend>"""
import bpy, sys, pickle, math, os
import numpy as np
I, OUT = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
S = pickle.load(open(f"{I}/scene.pkl", "rb")); H, N, Z = S["H"], S["N"], S["Z"]; LM = S["LM"]
rng = np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
def zat(x, y):
    st = 2*H/(N-1); fx, fy = np.clip((x+H)/st, 0, N-1.001), np.clip((y+H)/st, 0, N-1.001); i, j = int(fy), int(fx); a, b = fy-i, fx-j
    return float((Z[i, j]*(1-b)+Z[i, j+1]*b)*(1-a)+(Z[i+1, j]*(1-b)+Z[i+1, j+1]*b)*a)
def coll(n, par=None):
    c = bpy.data.collections.new(n); (par or sc.collection).children.link(c); return c
CT, CB, CI, CL, CW, CV, CS, CP, CA = [coll(n) for n in ("01_지형", "02_건물_윤곽데이터", "03_건물_추정", "04_랜드마크", "05_한양도성_탕춘대성", "06_나무", "07_도로시설_차량", "08_프로토타입", "09_행정경계")]
lin = lambda c: tuple(((v/255+.055)/1.055)**2.4 if v > 10 else v/255/12.92 for v in c)

# ---------------- 재질 ----------------
def mat(n, col=(128, 128, 128), rough=.8, metal=0, emit=0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(col), 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = (*lin(col), 1); b.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (*lin(col), 1); return m
class NT:
    def __init__(s, m): s.t = m.node_tree; s.b = s.t.nodes["Principled BSDF"]
    def n(s, ty, props={}, **inp):
        k = s.t.nodes.new(ty)
        for a, v in props.items(): setattr(k, a, v)
        for a, v in inp.items(): s.set(k.inputs[int(a[1:]) if a[0] == "_" and a[1:].isdigit() else a.replace("_", " ")], v)
        return k
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        else: sock.default_value = v
    def m(s, op, a, b=0., c=0.): return s.n("ShaderNodeMath", {"operation": op}, _0=a, _1=b, _2=c).outputs[0]
    def mix(s, f, a, b, bl="MIX"):
        k = s.t.nodes.new("ShaderNodeMix"); k.data_type = "RGBA"; k.blend_type = bl; s.set(k.inputs[0], f); s.set(k.inputs[6], a); s.set(k.inputs[7], b); return k.outputs[2]
    def bump(s, h, st, d): s.set(s.b.inputs["Normal"], s.n("ShaderNodeBump", Height=h, Strength=st, Distance=d).outputs[0])
    def noise(s, sc_, det=4., vec=None):
        k = s.n("ShaderNodeTexNoise", Scale=sc_, Detail=det)
        s.set(k.inputs["Vector"], vec or s.n("ShaderNodeNewGeometry").outputs["Position"]); return k.outputs[0]
rgb = lambda c: (*lin(c), 1)
def attr(t, n="Col"): return t.n("ShaderNodeAttribute", {"attribute_name": n}).outputs["Color"]

def haze(m, k=1/14000):
    nt = m.node_tree; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"); b = nt.nodes["Principled BSDF"]; t = NT(m)
    d = t.n("ShaderNodeCameraData").outputs["View Distance"]; f = t.m("SUBTRACT", 1., t.m("EXPONENT", t.m("MULTIPLY", t.m("MAXIMUM", t.m("SUBTRACT", d, 900.), 0.), -k)))
    f = t.m("MULTIPLY", f, t.n("ShaderNodeLightPath").outputs["Is Camera Ray"]); e = t.n("ShaderNodeEmission", Color=(.70, .77, .84, 1), Strength=.78); e.name = e.label = "대기원근"
    mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(f, mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
mG = mat("지면", rough=.95); t = NT(mG); im = bpy.data.images.load(f"{I}/ground.jpg")
g = t.n("ShaderNodeTexImage", {"image": im}); fine = t.noise(2.2, 8.); c = t.mix(t.m("MULTIPLY", t.m("SUBTRACT", fine, .35), 1.1), g.outputs[0], t.mix(1., g.outputs[0], rgb((150, 146, 138)), "MULTIPLY")); t.set(t.b.inputs["Base Color"], c); t.bump(fine, .35, .18)
mF = mat("원경_위성영상", rough=1); t = NT(mF); g = t.n("ShaderNodeTexImage", {"image": bpy.data.images.load(f"{I}/far.jpg")}); t.set(t.b.inputs["Base Color"], g.outputs[0])
mBase = mat("단면", (92, 78, 66), .9)
mWall = mat("외벽", rough=.75); t = NT(mWall)
uv = t.n("ShaderNodeSeparateXYZ", _0=t.n("ShaderNodeUVMap", {"uv_map": "UV"}).outputs[0]); U, V = uv.outputs[0], uv.outputs[1]
col = attr(t); idn = t.n("ShaderNodeAttribute", {"attribute_name": "bid"}).outputs["Fac"]
cu, cv = t.m("DIVIDE", U, 2.9), t.m("DIVIDE", V, 3.1); fu, fv = t.m("FRACT", cu), t.m("FRACT", cv)
wn = t.n("ShaderNodeTexWhiteNoise", {"noise_dimensions": "3D"}, Vector=t.n("ShaderNodeCombineXYZ", _0=t.m("FLOOR", cu), _1=t.m("FLOOR", cv), _2=idn).outputs[0]); r1 = wn.outputs[0]
def box(a, lo, hi): return t.m("MULTIPLY", t.m("GREATER_THAN", a, lo), t.m("LESS_THAN", a, hi))
wide = t.m("MULTIPLY_ADD", r1, -.14, .30)
def win(e): return t.m("MULTIPLY", t.m("MULTIPLY", t.m("GREATER_THAN", fu, t.m("ADD", wide, e)), t.m("LESS_THAN", fu, t.m("SUBTRACT", t.m("SUBTRACT", 1., wide), e))), box(fv, .30+e*.9, .78-e*.9))
has = t.m("GREATER_THAN", r1, .16); fr_ = t.m("MULTIPLY", win(0.), has); gl = t.m("MULTIPLY", t.m("MULTIPLY", win(.022), has), t.m("GREATER_THAN", t.m("ABSOLUTE", t.m("SUBTRACT", fu, .5)), .012))
bk = t.n("ShaderNodeTexBrick", Color1=(1, 1, 1, 1), Color2=(.78, .78, .78, 1), Mortar=(.62, .62, .62, 1), Scale=1., _4=1., Mortar_Size=.012, Brick_Width=.42, Row_Height=.14, Vector=t.n("ShaderNodeUVMap", {"uv_map": "UV"}).outputs[0])
isb = t.n("ShaderNodeAttribute", {"attribute_name": "brick"}).outputs["Fac"]
c = t.mix(isb, col, t.mix(1., col, bk.outputs[0], "MULTIPLY"))
band = t.m("MULTIPLY", t.m("LESS_THAN", fv, .06), .35); c = t.mix(band, c, rgb((205, 200, 190)))
dirt = t.m("MULTIPLY", t.noise(.25, 6.), .5); c = t.mix(dirt, c, t.mix(1., c, rgb((178, 170, 158)), "MULTIPLY"))
c = t.mix(fr_, c, rgb((225, 225, 222))); c = t.mix(gl, c, rgb((38, 50, 60))); t.set(t.b.inputs["Base Color"], c)
t.set(t.b.inputs["Roughness"], t.m("MULTIPLY_ADD", gl, -.68, .8))
lit = t.m("GREATER_THAN", t.n("ShaderNodeSeparateColor", _0=wn.outputs[1]).outputs[1], .55)
night = t.n("ShaderNodeValue"); night.name = night.label = "야간조명"; night.outputs[0].default_value = 0
t.set(t.b.inputs["Emission Color"], t.mix(t.n("ShaderNodeSeparateColor", _0=wn.outputs[1]).outputs[2], rgb((255, 190, 110)), rgb((255, 236, 205))))
t.set(t.b.inputs["Emission Strength"], t.m("MULTIPLY", t.m("MULTIPLY", gl, lit), night.outputs[0]))
mRoof = mat("평지붕", rough=.7); t = NT(mRoof); c = attr(t); t.set(t.b.inputs["Base Color"], t.mix(t.m("MULTIPLY", t.noise(.5, 6.), .7), c, t.mix(1., c, rgb((168, 162, 150)), "MULTIPLY")))
def tile(n, pitch, rough=.65):
    m = mat(n, rough=rough); t = NT(m); u = t.n("ShaderNodeSeparateXYZ", _0=t.n("ShaderNodeUVMap", {"uv_map": "UV"}).outputs[0])
    w = t.m("ABSOLUTE", t.m("SINE", t.m("MULTIPLY", u.outputs[0], math.pi/pitch))); v = t.m("FRACT", t.m("DIVIDE", u.outputs[1], pitch*1.2)); h = t.m("ADD", w, t.m("MULTIPLY", v, .3))
    c = attr(t); t.set(t.b.inputs["Base Color"], t.mix(t.m("MULTIPLY_ADD", w, -.45, .5), c, t.mix(1., c, (.25, .25, .25, 1), "MULTIPLY"))); t.bump(h, .8, .12); return m
mTile = tile("양식기와", .3); mGiwa = tile("한옥기와", .34)
def stone(n, col, w, h, mort=.03):
    m = mat(n, rough=.9); t = NT(m); b = t.n("ShaderNodeTexBrick", Color1=rgb(col), Color2=rgb([v*.8 for v in col]), Mortar=rgb([v*.45 for v in col]), Scale=1., Mortar_Size=mort, Mortar_Smooth=.4, Brick_Width=w, Row_Height=h, Vector=t.n("ShaderNodeUVMap", {"uv_map": "UV"}).outputs[0])
    t.set(t.b.inputs["Base Color"], t.mix(t.m("MULTIPLY", t.noise(.8, 6.), .7), b.outputs[0], t.mix(1., b.outputs[0], rgb((165, 155, 140)), "MULTIPLY"))); t.bump(t.m("SUBTRACT", t.noise(3., 5.), b.outputs[1]), .7, .08); return m
mFound = stone("축대석", (158, 150, 138), .7, .45); mFort = stone("성돌", (196, 186, 168), .75, .5); mCap = stone("여장", (206, 198, 184), .5, .28, .02)
mWood = mat("단청기둥", (122, 48, 34), .6); mDan = mat("단청_녹", (52, 98, 84), .6); mPl = mat("회벽", (232, 226, 212), .9); mPaper = mat("창호지", (226, 212, 182), .9); mDeck = mat("고가콘크리트", (164, 162, 156), .8); mAsp = mat("아스팔트", (66, 67, 70), .9)
mWhite = mat("백색콘크리트", (232, 230, 224), .55); mGran = stone("화강석판", (200, 194, 182), 1.2, .6, .012); mGlass = mat("유리", (40, 56, 66), .08); mMetal = mat("금속지붕", (120, 134, 136), .35, .7); mDark = mat("어두움", (20, 20, 22), .9)
mWat = mat("물", (52, 66, 60), .06); t = NT(mWat); t.bump(t.noise(1.2, 4.), .25, .15)
mLeaf = []
for k, (a, b) in enumerate([((46, 70, 36), (66, 88, 46)), ((40, 64, 38), (58, 80, 44)), ((78, 104, 42), (112, 130, 52)), ((62, 92, 38), (90, 116, 46)), ((92, 108, 46), (124, 126, 56)), ((70, 98, 44), (142, 116, 54))]):
    m = mat(f"잎_{k}", a, .75); t = NT(m); oi = t.n("ShaderNodeObjectInfo").outputs["Random"]; t.set(t.b.inputs["Base Color"], t.mix(t.m("MULTIPLY_ADD", oi, .7, t.m("MULTIPLY", t.noise(.9, 2.), .3)), rgb(a), rgb(b)))
    t.b.inputs["Specular IOR Level"].default_value = .2; mLeaf.append(m)
mBark = mat("수피", (92, 74, 58), .95); mPBark = mat("소나무수피", (112, 78, 60), .95)

# ---------------- 메시 배처 ----------------
class M:
    def __init__(s): s.v, s.f, s.mi, s.uv, s.c, s.b, s.k, s.nv = [], [], [], [], [], [], [], 0
    def face(s, pts, mi=0, uv=None, c=(200, 200, 200), bid=0., brick=0.):
        n = len(pts); s.v += [tuple(map(float, p)) for p in pts]; s.f.append(tuple(range(s.nv, s.nv+n))); s.nv += n; s.mi.append(mi)
        s.uv += uv or [(p[0], p[1]) for p in pts]; s.c += [(*lin(c), 1)]*n; s.b.append(bid); s.k.append(brick)
    def strip(s, poly, z0, z1, mi=0, flip=False, voff=None, **kw):
        n = len(poly); u = 0
        for i in range(n):
            a, b = poly[i], poly[(i+1) % n]; L = math.hypot(b[0]-a[0], b[1]-a[1]); w = max(1, round(L/2.9))*2.9 if L > 2.2 else .3; v0 = 0 if voff is None else voff
            q = [(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)]; uv = [(u, v0), (u+w, v0), (u+w, v0+z1-z0), (u, v0+z1-z0)]
            if flip: q, uv = q[::-1], uv[::-1]
            s.face(q, mi, uv, **kw); u += w+29
    def box(s, cx, cy, z0, l, w, h, an=0, mi=0, taper=0, **kw):
        ca, sa = math.cos(an), math.sin(an); P = lambda k: [(cx+u*ca-v*sa, cy+u*sa+v*ca) for u, v in ((-l/2+k, -w/2+k), (l/2-k, -w/2+k), (l/2-k, w/2-k), (-l/2+k, w/2-k))]
        a, b = P(0), P(taper)
        for i in range(4):
            j = (i+1) % 4; L = math.dist(a[i], a[j]); s.face([(*a[i], z0), (*a[j], z0), (*b[j], z0+h), (*b[i], z0+h)], mi, [(0, 0), (L, 0), (L, h), (0, h)], **kw)
        s.face([(*p, z0+h) for p in b], mi, **kw); s.face([(*p, z0) for p in a[::-1]], mi, **kw)
    def cyl(s, x, y, z0, r, h, mi=0, n=8, r2=None, **kw):
        r2 = r if r2 is None else r2; A = [(math.cos(2*math.pi*i/n), math.sin(2*math.pi*i/n)) for i in range(n)]
        for i in range(n):
            a, b = A[i], A[(i+1) % n]; s.face([(x+a[0]*r, y+a[1]*r, z0), (x+b[0]*r, y+b[1]*r, z0), (x+b[0]*r2, y+b[1]*r2, z0+h), (x+a[0]*r2, y+a[1]*r2, z0+h)], mi, [(i*.3, 0), (i*.3+.3, 0), (i*.3+.3, h), (i*.3, h)], **kw)
        if r2 > 0: s.face([(x+a[0]*r2, y+a[1]*r2, z0+h) for a in A], mi, **kw)
    def obj(s, name, mats, col, smooth=False):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); 
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set("material_index", s.mi)
        u = me.uv_layers.new(name="UV"); u.data.foreach_set("uv", np.array(s.uv, "f4").ravel())
        a = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); a.data.foreach_set("color", np.array(s.c, "f4").ravel())
        for n_, d in (("bid", s.b), ("brick", s.k)): x = me.attributes.new(n_, "FLOAT", "FACE"); x.data.foreach_set("value", np.array(d, "f4"))
        if smooth: me.polygons.foreach_set("use_smooth", [True]*len(s.f))
        me.update(); o = bpy.data.objects.new(name, me); col.objects.link(o); return o
def gridmesh(name, X, Y, ZZ, mt, col, half, mask=None):
    n = X.shape[0]; me = bpy.data.meshes.new(name); idx = np.arange(n*n).reshape(n, n)
    F = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    if mask is not None: F = F[mask.ravel()]
    me.vertices.add(n*n); me.vertices.foreach_set("co", np.stack([X, Y, ZZ], -1).astype("f4").ravel()); me.loops.add(len(F)*4); me.loops.foreach_set("vertex_index", F.ravel().astype("i4")); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, len(F)*4, 4, dtype="i4"))
    me.update(calc_edges=True); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); u = me.uv_layers.new(name="UV"); q = F.ravel()
    u.data.foreach_set("uv", np.stack([(X.ravel()[q]+half)/(2*half), (Y.ravel()[q]+half)/(2*half)], -1).astype("f4").ravel()); me.materials.append(mt); me.validate(); o = bpy.data.objects.new(name, me); col.objects.link(o); return o

# ---------------- 지형 ----------------
ax = np.linspace(-H, H, N); X, Y = np.meshgrid(ax, ax); gridmesh("지형", X, Y, Z, mG, CT, H)
m = M(); zb = 20.
rim = [(ax[i], -H, Z[0, i]) for i in range(N)]+[(H, ax[i], Z[i, -1]) for i in range(1, N)]+[(ax[i], H, Z[-1, i]) for i in range(N-2, -1, -1)]+[(-H, ax[i], Z[i, 0]) for i in range(N-2, 0, -1)]
for a, b in zip(rim, rim[1:]+rim[:1]): m.face([(a[0], a[1], zb), (b[0], b[1], zb), b, a])
m.obj("단면", [mBase], CT)
F = S["far"]; nf = F.shape[0]; HF = 6000; fa = (np.arange(nf)+.5)*(2*HF/nf)-HF; FX, FY = np.meshgrid(fa, fa); r = np.maximum(abs(FX), abs(FY)); FZ = F.copy(); FZ[r < H-15] -= 60
cx = (FX[:-1, :-1]+10); cy = (FY[:-1, :-1]+10); far = gridmesh("원경_북한산_서울", FX, FY, FZ-1.5, mF, CT, HF, mask=np.maximum(abs(cx), abs(cy)) > H-45)
m = M(); m.face([(-9e4, -9e4, -5), (9e4, -9e4, -5), (9e4, 9e4, -5), (-9e4, 9e4, -5)]); m.obj("지평선", [mat("원거리평야", (110, 118, 112), 1)], CT)
w = S["water"]; m = M()
for tri in w:
    a = tri if (tri[1, 0]-tri[0, 0])*(tri[2, 1]-tri[0, 1])-(tri[1, 1]-tri[0, 1])*(tri[2, 0]-tri[0, 0]) > 0 else tri[::-1]; m.face(a)
m.obj("홍제천", [mWat], CT)

# ---------------- 일반 건물 ----------------
WC = dict(brick=(150, 82, 62), brick2=(122, 72, 58), beige=(198, 176, 142), white=(228, 225, 218), granite=(188, 184, 176), grey=(142, 142, 142), stucco=(214, 202, 178))
RC = dict(green=(74, 122, 88), white=(206, 204, 198), grey=(148, 147, 143), terrace=(150, 104, 82), red_flat=(166, 88, 60), hip_red=(158, 80, 56), hip_dark=(70, 70, 74), gable_red=(172, 92, 62))
def inset(p, d):
    p = np.array(p); n = len(p); o = []
    for i in range(n):
        a, b, c = p[i-1], p[i], p[(i+1) % n]; e1 = (b-a)/max(np.linalg.norm(b-a), 1e-6); e2 = (c-b)/max(np.linalg.norm(c-b), 1e-6); n1, n2 = np.array([-e1[1], e1[0]]), np.array([-e2[1], e2[0]]); k = n1+n2; q = k/max(k@k, .35)*2; o.append(tuple(b+q*d))
    return o
def rect(p):
    p = np.array(p); e = np.roll(p, -1, 0)-p; i = np.argmax(np.linalg.norm(e, axis=1)); a = math.atan2(e[i, 1], e[i, 0]); Rm = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]); q = p@Rm.T; lo, hi = q.min(0), q.max(0); c = (lo+hi)/2@Rm; L, W = hi-lo
    return (c[0], c[1], a, L, W) if L >= W else (c[0], c[1], a+math.pi/2, W, L)
def pitched(m, cx, cy, z, an, L, W, rise, hip, mi, col, ov=.6):
    ca, sa = math.cos(an), math.sin(an); P = lambda u, v, zz: (cx+u*ca-v*sa, cy+u*sa+v*ca, zz); l, w = L/2+ov, W/2+ov; k = min(w, l-.3) if hip else 0; s = math.hypot(w, rise); zl = z-ov*rise/w
    A, B, C, D = P(-l, -w, zl), P(l, -w, zl), P(l, w, zl), P(-l, w, zl); R1, R2 = P(-l+k, 0, z+rise), P(l-k, 0, z+rise)
    m.face([A, B, R2, R1], mi, [(-l, 0), (l, 0), (l-k, s), (-l+k, s)], c=col); m.face([C, D, R1, R2], mi, [(l, 0), (-l, 0), (-l+k, s), (l-k, s)], c=col)
    if hip: m.face([B, C, R2], mi, [(-w, 0), (w, 0), (0, s)], c=col); m.face([D, A, R1], mi, [(-w, 0), (w, 0), (0, s)], c=col)
    else:
        for a, b, r in ((P(L/2, -W/2, z), P(L/2, W/2, z), P(L/2, 0, z+rise)), (P(-L/2, W/2, z), P(-L/2, -W/2, z), P(-L/2, 0, z+rise))): m.face([a, b, r], 0, [(.1, .1)]*3, c=(200, 190, 175))
    m.face([D, C, B, A], 1, c=(170, 165, 155))
MATS = [mWall, mRoof, mTile, mFound, mMetal]
def building(m, b, i):
    p, z, h = b["poly"], b["z0"], b["h"]; j = rng.uniform(.9, 1.08); wc = tuple(min(250, v*j) for v in WC[b["wall"]]); rc = tuple(min(250, v*rng.uniform(.9, 1.1)) for v in RC[b["roof"]]); br = float(b["wall"] in ("brick", "brick2", "beige")); K = dict(c=wc, bid=i % 997+.5, brick=br)
    m.strip(p, b["zmin"], z, 3, c=(158, 150, 138)); m.strip(p, z, z+h, 0, voff=0, **K)
    cx, cy, an, L, W = rect(p)
    if b["roof"] in ("hip_red", "hip_dark", "gable_red"):
        if b["roof"] == "gable_red": pitched(m, cx, cy, z+h, an, L, W, min(3.6, W*.26), False, 2, rc, .5)
        else: pitched(m, cx, cy, z+h, an, L, W, min(3.4, W*.34), True, 2, rc)
        return
    q = inset(p, .22); t = z+h; pw = .95; pc = tuple(v*.96 for v in wc)
    m.strip(p, t, t+pw, 1, c=pc); m.strip(q, t, t+pw, 1, flip=True, c=pc); n = len(p)
    for a in range(n): e = (a+1) % n; m.face([(*p[a], t+pw), (*p[e], t+pw), (*q[e], t+pw), (*q[a], t+pw)], 1, c=(208, 204, 196))
    m.face([(*v, t) for v in q], 1, c=rc)
    if L > 7 and W > 6 and len(p) < 9:      # 옥탑, 물탱크, 실외기
        ca, sa = math.cos(an), math.sin(an); su, sv = rng.choice([-1, 1]), rng.choice([-1, 1]); u, v = su*(L/2-2.4), sv*(W/2-2.1) if len(p) == 4 else -(W/2-2.1)
        if len(p) > 4: u = -(L/2-2.4)
        if rng.random() < .72: m.box(cx+u*ca-v*sa, cy+u*sa+v*ca, t, 3.8, 3.2, 2.5, an, 1, c=wc); m.box(cx+u*ca-v*sa, cy+u*sa+v*ca, t+2.5, 4.2, 3.6, .18, an, 1, c=rc)
        if rng.random() < .3: u2 = -u*.6; m.cyl(cx+u2*ca-v*sa, cy+u2*sa+v*ca, t+.4, .8, 1.5, 1, 10, c=(222, 186, 60) if rng.random() < .5 else (80, 120, 170))
        if rng.random() < .5: u2 = -u*.3; m.box(cx+u2*ca+v*.5*sa, cy+u2*sa-v*.5*ca, t, 1.6, .8, .9, an, 1, c=(215, 215, 212))
        if rng.random() < .12: m.box(cx-u*.3*ca, cy-u*.3*sa, t+2.1, 3.4, 4.2, .1, an, 1, c=(38, 48, 78))
    if h > 7 and rng.random() < .45 and len(p) == 4:    # 발코니
        ca, sa = math.cos(an), math.sin(an); sv = rng.choice([-1, 1])
        for f in range(1, int(h/3.1+.1)): v = sv*(W/2+.55); m.box(cx-v*sa, cy+v*ca, z+f*3.1, L*.55, 1.1, 1.05, an, 1, c=pc)
for real, col, nm in ((1, CB, "건물_윤곽데이터"), (0, CI, "건물_추정")):
    m = M()
    for i, b in enumerate(S["bld"]):
        if b["real"] == real: building(m, b, i)
    m.obj(nm, MATS, col)

# ---------------- 한옥/문루 ----------------
def hroof(m, cx, cy, z, an, L, W, rise, style="paljak", mi=0, ov=1.1, lift=.55, nu=28, nv=16):
    """style: paljak(팔작), ujingak(우진각), matbae(맞배)"""
    l, w = L/2+ov, W/2+ov; ca, sa = math.cos(an), math.sin(an); GIW = (84, 86, 90)
    def zf(u, v):
        dl = 1-abs(v)/w; de = (l-abs(u))/w; g = .42
        d = dl if style == "matbae" else min(dl, de) if style == "ujingak" else (dl if de >= g else min(dl, de)); d = max(d, 0)
        return z+rise*(.72*d+.28*d*d)+lift*(abs(u)/l)**5*(.25+.75*(abs(v)/w)**3)-ov*rise/w*.55
    P = lambda u, v, o=0: (cx+u*ca-v*sa, cy+u*sa+v*ca, zf(u, v)+o)
    us = sorted(set(np.round(np.r_[np.linspace(-l, l, nu), [s*(l-.42*w+e) for s in (-1, 1) for e in (-.01, .01)]], 3))); vs = np.linspace(-w, w, nv+1)
    for a, b in zip(us, us[1:]):
        for c, d in zip(vs, vs[1:]):
            um, vm = (a+b)/2, (c+d)/2; end = style != "matbae" and (l-abs(um)) < (w-abs(vm)) and (style == "ujingak" or l-abs(um) < .42*w)
            f = (lambda u, v: (v, l-abs(u))) if end else (lambda u, v: (u, w-abs(v)))
            steep = b-a < .05; q = [P(a, c), P(b, c), P(b, d), P(a, d)]
            m.face(q, 3 if steep else mi, [f(a, c), f(b, c), f(b, d), f(a, d)], c=GIW)
            m.face([(x, y, zz-.22) for x, y, zz in q[::-1]], 2, c=(60, 98, 84))
    for (u0, v0), (u1, v1) in [((-l, -w), (l, -w)), ((l, -w), (l, w)), ((l, w), (-l, w)), ((-l, w), (-l, -w))]:
        for k in range(nu):
            a, b = [P(u0+(u1-u0)*q/nu, v0+(v1-v0)*q/nu) for q in (k, k+1)]; m.face([(a[0], a[1], a[2]-.22), (b[0], b[1], b[2]-.22), b, a], mi, c=(60, 62, 66))
    if style == "matbae":
        for q in (-1, 1):
            e = [P(q*(L/2-.05), v_, -.25) for v_ in np.linspace(-W/2, W/2, 9)]; b_ = [(x, y, z-.1) for x, y, _ in (e[0], e[-1])]; f_ = [b_[0], b_[1]]+e[::-1]; m.face(f_ if q > 0 else f_[::-1], 3)
    rl = l-(0 if style == "matbae" else .42*w if style == "paljak" else w)
    def ridge(p, q, n, r=.17, zadd=.12):
        for k in range(n):
            a = P(p[0]+(q[0]-p[0])*k/n, p[1]+(q[1]-p[1])*k/n, zadd); b = P(p[0]+(q[0]-p[0])*(k+1)/n, p[1]+(q[1]-p[1])*(k+1)/n, zadd); L_ = math.dist(a[:2], b[:2]) or 1; nx, ny = -(b[1]-a[1])/L_*r, (b[0]-a[0])/L_*r
            for s in (1, -1): m.face([(a[0]+s*nx, a[1]+s*ny, a[2]-.25), (b[0]+s*nx, b[1]+s*ny, b[2]-.25), (b[0]+s*nx, b[1]+s*ny, b[2]+.2), (a[0]+s*nx, a[1]+s*ny, a[2]+.2)][::s], 3)
            m.face([(a[0]+nx, a[1]+ny, a[2]+.2), (a[0]-nx, a[1]-ny, a[2]+.2), (b[0]-nx, b[1]-ny, b[2]+.2), (b[0]+nx, b[1]+ny, b[2]+.2)], mi, c=(60, 62, 66))
    ridge((-rl, 0), (rl, 0), 10)
    if style != "matbae":
        for su in (-1, 1):
            for sv in (-1, 1): ridge((su*rl, 0) if style == "ujingak" else (su*(l-.42*w), sv*w*.58), (su*l*.985, sv*w*.985), 8, .13, .06)
mJeon = stone("전돌여장", (128, 124, 118), .34, .1, .012)
HM = [mGiwa, mWood, mDan, mPl, mPaper, mFort, mCap, mDark, mJeon]
def hanok(m, cx, cy, z, an, L, W, h=2.9, rise=None, style="paljak", bays=None, open_=False, base=.6, zmin=None):
    ca, sa = math.cos(an), math.sin(an); T = lambda u, v: (cx+u*ca-v*sa, cy+u*sa+v*ca); zmin = z-3 if zmin is None else zmin
    m.box(cx, cy, zmin, L+1.4, W+1.4, z+base-zmin, an, 5); z += base; bays = bays or max(2, round(L/2.6)); bw = max(1, round(W/2.6))
    cols = [(-L/2+L*i/bays, s*W/2) for i in range(bays+1) for s in (-1, 1)]+[(s*L/2, -W/2+W*i/bw) for i in range(1, bw) for s in (-1, 1)]
    for u, v in cols: m.cyl(*T(u, v), z, .17, h, 1, 8)
    m.box(cx, cy, z+h-.38, L+.35, W+.35, .4, an, 2)
    if not open_:
        m.box(cx, cy, z, L-.12, W-.12, h-.3, an, 3)
        for i in range(bays):
            for s in (-1, 1): u = -L/2+L*(i+.5)/bays; m.box(*T(u, s*(W/2-.03)), z+.45, L/bays*.62, .1, h*.62, an, 4 if (i+s) % 3 else 1)
    else:
        for s in (-1, 1): m.box(*T(0, s*W/2), z+.75, L, .1, .12, an, 1); m.box(*T(s*L/2, 0), z+.75, .12, W, .12, an, 1)
    hroof(m, cx, cy, z+h, an, L, W, rise or W*.42, style)
def arch_block(m, cx, cy, z0, L, W, h, an, arches, mi=5):
    """arches: [(중심u, 폭, 높이)] 홍예 관통 석축"""
    ca, sa = math.cos(an), math.sin(an); P = lambda u, v, z: (cx+u*ca-v*sa, cy+u*sa+v*ca, z0+z); edges = [-L/2]; 
    for c, w, H_ in arches: edges += [c-w/2, c+w/2]
    edges.append(L/2)
    for s in (-1, 1):
        v = s*W/2; fc = lambda q: m.face([P(u, v, z) for u, z in (q if s < 0 else q[::-1])], mi, [(u, z) for u, z in (q if s < 0 else q[::-1])])
        for a, b in zip(edges[::2], edges[1::2]): fc([(a, -4), (b, -4), (b, h), (a, h)])
        for c, w, H_ in arches:
            r = w/2; sp = H_-r; A = [(c-r*math.cos(math.pi*k/14), sp+r*math.sin(math.pi*k/14)) for k in range(15)]
            for a, b in zip(A, A[1:]): fc([a, b, (b[0], h), (a[0], h)])
    for c, w, H_ in arches:
        r = w/2; sp = H_-r; A = [(c-r, -4)]+[(c-r*math.cos(math.pi*k/14), sp+r*math.sin(math.pi*k/14)) for k in range(15)]+[(c+r, -4)]
        for a, b in zip(A, A[1:]): m.face([P(b[0], -W/2, b[1]), P(a[0], -W/2, a[1]), P(a[0], W/2, a[1]), P(b[0], W/2, b[1])], mi, [(0, b[1]), (0, a[1]), (W, a[1]), (W, b[1])])
    m.face([P(-L/2, -W/2, h), P(L/2, -W/2, h), P(L/2, W/2, h), P(-L/2, W/2, h)], mi)
    for s in (-1, 1): q = [P(s*L/2, -W/2, -4), P(s*L/2, W/2, -4), P(s*L/2, W/2, h), P(s*L/2, -W/2, h)]; m.face(q if s > 0 else q[::-1], mi, [(0, -4), (W, -4), (W, h), (0, h)])
def merlons(m, cx, cy, z, L, W, an, sides=(-1, 1)):
    ca, sa = math.cos(an), math.sin(an); n = max(2, round(L/2.6))
    for s in sides:
        for i in range(n): u = -L/2+L*(i+.5)/n; v = s*(W/2-.35); m.box(cx+u*ca-v*sa, cy+u*sa+v*ca, z, L/n-.18, .7, 1.25, an, 6); m.box(cx+u*ca-v*sa, cy+u*sa+v*ca, z+1.25, L/n-.05, .95, .25, an, 6, taper=.15)
def gate(k, nm, L, W, h, aw, ah, pl, pw, bays):
    v = LM[k]; m = M(); z = min(zat(v["x"]+a, v["y"]+b) for a in (-4, 0, 4) for b in (-4, 0, 4))
    arch_block(m, v["x"], v["y"], z, L, W, h, v["ang"], [(0, aw, ah)]); merlons(m, v["x"], v["y"], z+h, L, W, v["ang"]); hanok(m, v["x"], v["y"], z+h, v["ang"], pl, pw, 2.9, 2.9, "ujingak", bays, True, .3, z+h-.1); m.obj(nm, HM, CL); return z
# 창의문: 체성 높이 5.5 m, 폭 7.62 m, 홍예 바깥 3.75x3.87 m, 안 3.75x4.83 m, 총안 없는 전돌 여장, 좌우 등성계단과 협문, 잡상
def changuimun():
    v = LM["changuimun"]; m = M(); a = v["ang"]; ca, sa = math.cos(a), math.sin(a); k = 1 if ca > 0 else -1    # k: 도성 바깥(부암동) 쪽
    T = lambda u, w: (v["x"]+u*ca-w*sa, v["y"]+u*sa+w*ca); L, W, h = 17, 7.62, 5.5; z = min(zat(v["x"]+p, v["y"]+q) for p in (-4, 0, 4) for q in (-4, 0, 4))
    arch_block(m, *T(0, k*W/4), z, L, W/2, h, a, [(0, 3.87, 3.75)]); arch_block(m, *T(0, -k*W/4), z, L, W/2, h, a, [(0, 4.83, 3.75)]); t = z+h
    def para(u, w, l, an): m.box(*T(u, w), t, l, .55, 1.3, a+an, 8); m.box(*T(u, w), t+1.3, l+.04, .8, .22, a+an, 0, taper=.16, c=(86, 86, 88))
    for s in (-1, 1):
        for i in range(6): para(-L/2+L*(i+.5)/6, s*(W/2-.3), L/6-.05, 0)
        for w in (-1, 1): para(s*(L/2-.3), w*2.25, 2.4, math.pi/2)                    # 측면 여장, 가운데가 협문
        for w in (-1, 1): m.box(*T(s*(L/2-.3), w*.98), t, .22, .22, 2.1, a, 1)
        m.box(*T(s*(L/2-.3), 0), t+2.05, 1.0, 2.5, .2, a, 0, c=(84, 86, 90)); m.box(*T(s*(L/2-.3), 0), t+2.25, .5, 2.5, .2, a, 0, taper=.1, c=(84, 86, 90))
        for i in range(16): u = s*(L/2+.35*(i+.5)); m.box(*T(u, -k*(W/2-1.6)), z-2, .36, 2.0, h+2-(i+1)*h/17, a, 5)   # 등성계단
    hanok(m, v["x"], v["y"], t, a, 9.6, 4.9, 2.7, 2.7, "ujingak", 3, True, .3, t-.1)
    for su in (-1, 1):                                                                       # 내림마루 잡상
        for sv in (-1, 1):
            for i in range(4): q = .62+.075*i; u, w = su*(9.6/2+1.1-3.55*(1-q)), sv*3.55*q; d = 1-q; m.box(*T(u, w), t+3.0+2.7*(.72*d+.28*d*d)-.55+.55*(abs(u)/5.9)**5*(.25+.75*q**3)+.25, .2, .2, .42, a, 7)
    m.obj("창의문(자하문)", HM, CL)
changuimun()
zg = gate("hongjimun", "홍지문", 12, 8, 4.8, 3.6, 3.9, 8.6, 4.8, 3)
# 오간대수문(26.72 x 6.8 m, 월단 5칸)
v = LM["hongjimun"]; ca, sa = math.cos(v["ang"]), math.sin(v["ang"]); RV = np.concatenate(S["riv"]); d = RV-[v["x"], v["y"]]; near = d[np.argmin(np.hypot(*d.T))]; s = 1 if near@[ca, sa] > 0 else -1
m = M(); u = s*(6+13.36); ox, oy = v["x"]+u*ca, v["y"]+u*sa; arch_block(m, ox, oy, zg-1.8, 26.72, 6.8, 6.2, v["ang"], [(-10.6+5.3*i, 3.8, 5.0) for i in range(5)]); merlons(m, ox, oy, zg+4.4, 26.72, 6.8, v["ang"]); m.obj("오간대수문", HM, CL)
# 한옥 랜드마크
def comp(nm, k, items, wall=None):
    v = LM[k]; m = M(); a = v["ang"]; ca, sa = math.cos(a), math.sin(a)
    for u, w, L, W, da, st, h in items:
        x, y = v["x"]+u*ca-w*sa, v["y"]+u*sa+w*ca; zz = [zat(x+p*ca-q*sa, y+p*sa+q*ca) for p in (-L/2, 0, L/2) for q in (-W/2, 0, W/2)]; hanok(m, x, y, .6*max(zz)+.4*sum(zz)/9, a+da, L, W, h, None, st, zmin=min(zz)-1)
    if wall:
        l, w_ = wall; P = [(-l, -w_), (l, -w_), (l, w_), (-l, w_)]
        for (a0, b0), (a1, b1) in zip(P, P[1:]+P[:1]):
            n = int(math.hypot(a1-a0, b1-b0)/3)
            for i in range(n):
                if (a0, b0) == P[0] and abs(i-n/2) < 1.2: continue
                q = (i+.5)/n; uu, ww = a0+(a1-a0)*q, b0+(b1-b0)*q; x, y = v["x"]+uu*ca-ww*sa, v["y"]+uu*sa+ww*ca; an = a+math.atan2(b1-b0, a1-a0); z = zat(x, y); m.box(x, y, z-1.5, 3.05, .4, 3.1, an, 5); m.box(x, y, z+1.6, 3.05, .9, .3, an, 0, taper=.2, c=(80, 82, 86))
    m.obj(nm, HM, CL)
Q = math.pi/2
comp("석파정", "seokpajeong", [(2, -13, 18.2, 4, 0, "matbae", 2.6),                                             # 행랑채 정면 7칸
    (5, -5, 14, 4, 0, "paljak", 2.8), (5, 5, 14, 4, 0, "paljak", 2.8), (0, 0, 7, 3.6, Q, "matbae", 2.6), (10, 0, 7, 3.6, Q, "matbae", 2.6),  # 안채 ㅁ자
    (-11, 1, 12.5, 5.5, 0, "matbae", 3), (-14.6, -5, 7, 4.6, Q, "matbae", 2.9),                                  # 사랑채 ㄱ자
    (-3, 14.5, 15, 4.8, 0, "paljak", 3)], (22, 19))                                                          # 별채 6칸 x 2칸
comp("무계원", "mugyewon", [(-3, 6, 13, 5.5, 0, "paljak", 3), (7, -2, 10, 5, Q, "paljak", 2.9), (-6, -7, 9, 4.6, 0, "paljak", 2.8)], (14, 12))
comp("석파랑(석파정 별당)", "seokparang", [(0, 0, 11, 5.5, 0, "paljak", 3), (-4, 8, 8, 4.5, Q, "matbae", 2.7)])
v = LM["library"]; comp("청운문학도서관", "library", [(0, 0, min(v["L"], 22), min(v["W"], 9), 0, "paljak", 3.3)])
v = LM["segeomjeong"]; m = M(); z = max(zat(v["x"]+5*math.cos(q), v["y"]+5*math.sin(q)) for q in range(7))+.3; a = v["ang"]; ca, sa = math.cos(a), math.sin(a)      # 丁자형 평면 팔작지붕, 화강암 암반 위
hanok(m, v["x"], v["y"], z, a, 7.2, 3.0, 2.5, 1.9, "paljak", 3, True, .5, z-.2); hanok(m, v["x"]-2.9*sa, v["y"]+2.9*ca, z+.03, a+Q, 4.6, 2.8, 2.5, 1.8, "paljak", 2, True, .5, z-.2)
for u, w, r in ((0, 1, 6.2), (-4, -1, 3.6), (4.2, 2.5, 3.8), (.5, 5, 4)): m.cyl(v["x"]+u*ca-w*sa, v["y"]+u*sa+w*ca, z-5, r*1.25, 5+.12*u/4, 9, 9, r*.86)
m.obj("세검정", HM+[mat("암반", (178, 166, 148), .95)], CL)
# 백석동천 별서터(주춧돌, 연못)
v = LM["baeksasil"]; m = M()
for i in range(4):
    for j in range(3): x, y = v["x"]+i*2.4-4, v["y"]+j*2.4; m.box(x, y, zat(x, y)-.6, .5, .5, 1.5, 0, 0)
m.cyl(v["x"], v["y"]-9, v["z"]-1.2, 7, 1.5, 0, 28); m.cyl(v["x"], v["y"]-9, v["z"]-1, 6.4, 1.34, 1, 28); m.obj("백석동천_별서터", [mFort, mWat], CL)
LMM = [mWhite, mGran, mGlass, mMetal, mWall, mRoof, mFound, mDark]
def local(v):
    a = v["ang"]; ca, sa = math.cos(a), math.sin(a); return a, lambda u, w: (v["x"]+u*ca-w*sa, v["y"]+u*sa+w*ca)
# 서울미술관
v = LM["seoulmuseum"]; a, T = local(v); m = M(); z = min(zat(*T(u, w)) for u in (-20, 0, 20) for w in (-10, 0, 10)); m.box(*T(0, 0), z-3, 50, 27, 15, a, 0); m.box(*T(0, 0), z+12, 50.4, 27.4, .35, a, 0)   # 지상 3층, 연면적 8,650㎡
q_ = LM["seokpajeong"]; ex, ey = q_["x"]+31*math.cos(q_["ang"]), q_["y"]+31*math.sin(q_["ang"]); ze = zat(ex, ey); m.box(ex, ey, ze-3, 11, 16, 13.5, q_["ang"], 2)
for f in range(4): m.box(ex, ey, ze+.2+f*3.4, 11.5, 16.5, .3, q_["ang"], 0)      # 신관 M2(통유리 3층, 위치 추정)
for s in (-1, 1):
    m.box(*T(4, s*13.5), z+.3, 30, .25, 3.6, a, 2)
    for i in range(7): m.box(*T(-18+i*6, s*13.5), z+6, 1.1, .3, 3.8, a, 2)
m.obj("서울미술관", LMM, CL)
# 환기미술관: 화강석 매스 + 반원통 볼트
v = LM["whanki"]; a, T = local(v); m = M(); z = v["z"]+.8
def vault(cu, cw, L, r, zz, da):
    an = a+da; c0 = T(cu, cw); ca, sa = math.cos(an), math.sin(an); P = lambda u, w, q: (c0[0]+u*ca-w*sa, c0[1]+u*sa+w*ca, q); n = 16; A = [(-r*math.cos(math.pi*i/n), r*.8*math.sin(math.pi*i/n)) for i in range(n+1)]
    for p, q in zip(A, A[1:]): m.face([P(-L/2, p[0], zz+p[1]), P(-L/2, q[0], zz+q[1]), P(L/2, q[0], zz+q[1]), P(L/2, p[0], zz+p[1])][::-1], 1)
    for s in (-1, 1): m.face([P(s*L/2, w, zz+h) for w, h in (A if s < 0 else A[::-1])], 1); m.face([P(s*(L/2+.05), w*.6, zz+h*.6) for w, h in (A if s < 0 else A[::-1])], 2)
m.box(*T(0, 5), z-5, 20, 14, 13.5, a, 1); m.box(*T(2, -9), z-5, 14, 11, 10.5, a+.12, 1); vault(0, 1.6, 20, 3.3, z+8.5, 0); vault(0, 8.4, 20, 3.3, z+8.5, 0); vault(2, -9, 14, 3.6, z+5.5, .12); m.box(*T(-15, -4), z-5, 8, 9, 9, a, 1); m.box(*T(2, -14.6), z, 4, .3, 3, a+.12, 2)
for i in range(4): m.box(*T(-6+4*i, 12), z+3, 1.2, .3, 3, a, 2)
m.obj("환기미술관", LMM, CL)
# 클럽에스프레소(붉은 벽돌)
v = LM["espresso"]; a, T = local(v); m = M(); m.box(*T(0, 0), v["z"]-2, 13, 9, 9.5, a, 4, c=(150, 74, 54), bid=3.5, brick=1.); pitched(m, v["x"], v["y"], v["z"]+7.5, a, 13, 9, 2.4, False, 5, (92, 74, 66)); m.obj("클럽에스프레소", LMM, CL)
# 세검정교회 첨탑
v = LM["gyobu1"]; m = M(); mR = mat("붉은십자가", (230, 40, 30), .5, 0, 1.2); m.box(v["x"], v["y"], v["z"]-2, 5, 5, 20, v["ang"], 0); m.box(v["x"], v["y"], v["z"]+18, 5, 5, 9, v["ang"], 1, taper=2.45); m.box(v["x"], v["y"], v["z"]+27, .3, .3, 3.2, v["ang"], 2); m.box(v["x"], v["y"], v["z"]+28.8, 1.8, .3, .3, v["ang"], 2); m.obj("세검정교회_첨탑", [mWhite, mMetal, mR], CL)

# ---------------- 성곽 ----------------
def citywall(nm, P, hh=5.2, wd=2.4, skip=()):
    P = np.asarray(P, float); t = np.gradient(P[:, :2], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-9; n = np.c_[-t[:, 1], t[:, 0]]; k = np.ones(5)/5
    z = np.convolve(np.pad(P[:, 2], 2, "edge"), k, "valid") if len(P) > 4 else P[:, 2]; m = M(); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]
    for i in range(len(P)-1):
        if any(math.hypot(P[i, 0]-a, P[i, 1]-b) < r for a, b, r in skip): continue
        A = [(P[j, :2]+n[j]*o*wd/2*w) for j in (i, i+1) for o, w in ((-1, 1.25), (1, 1.25), (-1, 1), (1, 1))]; zt = z[i]+hh, z[i+1]+hh; zb = P[i, 2]-2, P[i+1, 2]-2; u = s[i], s[i+1]
        m.face([(*A[0], zb[0]), (*A[4], zb[1]), (*A[6], zt[1]), (*A[2], zt[0])], 0, [(u[0], 0), (u[1], 0), (u[1], hh+2), (u[0], hh+2)]); m.face([(*A[5], zb[1]), (*A[1], zb[0]), (*A[3], zt[0]), (*A[7], zt[1])], 0, [(u[1], 0), (u[0], 0), (u[0], hh+2), (u[1], hh+2)])
        m.face([(*A[2], zt[0]), (*A[6], zt[1]), (*A[7], zt[1]), (*A[3], zt[0])], 0)
        L = s[i+1]-s[i]; an = math.atan2(*(P[i+1, :2]-P[i, :2])[::-1]); side = OUTSIDE(P[i]); c = (P[i, :2]+P[i+1, :2])/2+n[i]*side*(wd/2-.4); zz = min(zt); m.box(*c, zz-.3, L-.22, .75, 1.55+abs(zt[1]-zt[0]), an, 1); m.box(*c, zz+1.25+abs(zt[1]-zt[0]), L-.1, 1.0, .28, an, 1, taper=.18)
    if m.f: m.obj(nm, [mFort, mCap], CW)
def OUTSIDE(p):   # 여장은 도성 바깥(부암동 쪽=북서)을 향함
    i = np.argmin(np.hypot(*(cur[:, :2]-p[:2]).T)); j = min(i+1, len(cur)-1); i = j-1; d = cur[j, :2]-cur[i, :2]; return 1 if (-d[1]*-.5+d[0]*.86) > 0 else -1
g = LM["changuimun"]
for i, cur in enumerate(S["walls"]): citywall(f"한양도성_{i}", cur, skip=[(g["x"], g["y"], 6.5)])

# ---------------- 고가/교량 ----------------
m = M()
for D in S["decks"]:
    p = D["p"]; t = np.gradient(p[:, :2], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-9; n = np.c_[-t[:, 1], t[:, 0]]; w = D["w"]/2
    for i in range(len(p)-1):
        a, b = p[i], p[i+1]; L = [(*(q[:2]+n[j]*o), q[2]+dz) for q, j in ((a, i), (b, i+1)) for o in (-w, w) for dz in (0, -1.4)]
        m.face([L[0], L[4], L[6], L[2]], 1); m.face([L[3], L[7], L[5], L[1]], 0); m.face([L[1], L[5], L[4], L[0]], 0); m.face([L[2], L[6], L[7], L[3]], 0)
        for o in (-1, 1): c = (a[:2]+b[:2])/2+n[i]*o*(w-.15); m.box(*c, min(a[2], b[2]), math.dist(a[:2], b[:2])+.1, .3, 1, math.atan2(t[i, 1], t[i, 0]), 0)
        if D["cls"] == "trunk" and i % 7 == 3: m.cyl(a[0], a[1], D["ground"][i]-2, 1.1, a[2]-1.4-D["ground"][i]+2, 0, 12)
m.obj("고가도로_교량", [mDeck, mAsp], CS)

# ---------------- 인스턴스(나무/차량/전신주) ----------------
def quads(rg, c, r, n, sz, flat=1.):
    d = rg.standard_normal((n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; rad = rg.uniform(.72, 1.02, n)[:, None]; p = np.array(c)+d*rad*np.array(r); nr = d+rg.standard_normal((n, 3))*.55; nr[:, 2] = nr[:, 2]*flat+.25; nr /= np.linalg.norm(nr, axis=1)[:, None]
    a = np.cross(nr, rg.standard_normal((n, 3))); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(nr, a); s = rg.uniform(.6, 1.2, n)[:, None]*sz; return np.stack([p-a*s-b*s*.6, p+a*s-b*s*.6, p+a*s*.7+b*s*.8, p-a*s*.7+b*s*.8], 1)
def tree(i):
    rg = np.random.default_rng(100+i); m = M(); pine = i < 2; h = rg.uniform(8.5, 10) if pine else rg.uniform(7.5, 9.5); m.cyl(0, 0, -1, .2, h*.75+1, 1, 6, .07); Qs = []
    if pine:
        for k in range(7): a = k*2.4+rg.uniform(0, .5); q = rg.uniform(.9, 2.0)*(1.1-k*.1); Qs.append(quads(rg, (math.cos(a)*q, math.sin(a)*q, h*(.5+.075*k)), (1.75-k*.1, 1.75-k*.1, .62), 230, .23, 1.6))
    else:
        for k in range(8): a = k*2.4; q = rg.uniform(.7, 1.9)*(k < 7); Qs.append(quads(rg, (math.cos(a)*q, math.sin(a)*q, h*rg.uniform(.45, .85)), (1.75, 1.75, 1.5), 240, .24))
    for f in np.concatenate(Qs): m.face(f, 0)
    # 안쪽 채움(빛샘 방지)
    m.cyl(0, 0, h*.42, 1.3, h*.3, 0, 7, 1.0) if not pine else None
    return m.obj(f"나무_{'소나무' if pine else '활엽수'}_{i}", [mLeaf[i], mPBark if pine else mBark], CP)
def scatter(nm, pts, scale, rot, kind, protos, col, vp=1.):
    c = bpy.data.collections.new(nm+"_원형"); CP.children.link(c)
    for o in protos: CP.objects.unlink(o); c.objects.link(o)
    me = bpy.data.meshes.new(nm); me.vertices.add(len(pts)); me.vertices.foreach_set("co", np.asarray(pts, "f4").ravel())
    for n_, d, ty in (("scl", scale, "FLOAT"), ("rot", rot, "FLOAT"), ("kind", kind, "INT")): x = me.attributes.new(n_, ty, "POINT"); x.data.foreach_set("value", np.asarray(d, "f4" if ty == "FLOAT" else "i4"))
    ob = bpy.data.objects.new(nm, me); col.objects.link(ob); ng = bpy.data.node_groups.new(nm+"_GN", "GeometryNodeTree"); ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nn, lk = ng.nodes.new, ng.links.new; a, z = nn("NodeGroupInput"), nn("NodeGroupOutput"); ip = nn("GeometryNodeInstanceOnPoints"); ci = nn("GeometryNodeCollectionInfo"); ci.inputs[0].default_value = c; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True
    def at(n_, ty): k = nn("GeometryNodeInputNamedAttribute"); k.data_type = ty; k.inputs[0].default_value = n_; return k.outputs[0]
    cx_ = nn("ShaderNodeCombineXYZ"); lk(at("rot", "FLOAT"), cx_.inputs[2]); mp = nn("GeometryNodeMeshToPoints"); lk(a.outputs[0], mp.inputs[0]); lk(mp.outputs[0], ip.inputs["Points"]); lk(ci.outputs[0], ip.inputs["Instance"]); ip.inputs["Pick Instance"].default_value = True; lk(at("kind", "INT"), ip.inputs["Instance Index"]); lk(cx_.outputs[0], ip.inputs["Rotation"]); lk(at("scl", "FLOAT"), ip.inputs["Scale"])
    if vp < 1:   # 뷰포트에서는 일부만 표시
        iv = nn("GeometryNodeIsViewport"); sw = nn("GeometryNodeSwitch"); sw.input_type = "FLOAT"; lk(iv.outputs[0], sw.inputs[0]); sw.inputs[1].default_value = 1; sw.inputs[2].default_value = vp; rv = nn("FunctionNodeRandomValue"); cp = nn("FunctionNodeCompare"); cp.operation = "LESS_THAN"
        fo = next(o for o in rv.outputs if o.enabled); lk(fo, cp.inputs[0]); lk(sw.outputs[0], cp.inputs[1]); lk(cp.outputs[0], ip.inputs["Selection"])
    lk(ip.outputs[0], z.inputs[0]); md = ob.modifiers.new("GN", "NODES"); md.node_group = ng; return ob
T_ = S["trees"]; scatter("수목", T_[:, :3], T_[:, 3], T_[:, 4], T_[:, 5], [tree(i) for i in range(6)], CV, .12)
def car(i):
    m = M(); c = [(235, 235, 235), (30, 30, 34), (150, 152, 156), (60, 80, 120), (150, 34, 30), (60, 130, 80)][i]; bus = i == 5; L, W, h = (10.5, 2.5, 2.6) if bus else (4.5, 1.85, .75); m.box(0, 0, .35, L, W, h, 0, 0)
    if bus: m.box(0, 0, 1.6, L+.04, W+.04, .9, 0, 1)
    else: m.box(-.2, 0, 1.1, 2.7, 1.65, .55, 0, 1, taper=.25)
    for u in (-L*.3, L*.3): m.box(u, 0, 0, .65, W+.02, .6, 0, 1)
    return m.obj(f"차량_{i}", [mat(f"차체_{i}", c, .3), mGlass], CP)
C_ = np.array(S["cars"]); scatter("차량", C_[:, :3], np.ones(len(C_)), C_[:, 3], C_[:, 4], [car(i) for i in range(6)], CS)
m = M(); m.cyl(0, 0, -.5, .17, 9.5, 0, 7, .11); m.box(0, 0, 8.1, .12, 1.8, .12, 0, 0); m.box(0, 0, 7.4, .12, 1.3, .12, 0, 0); m.cyl(0, .45, 6.2, .22, .7, 1, 8); po = m.obj("전신주_0", [mDeck, mMetal], CP)
P_ = np.array(S["poles"]); scatter("전신주", P_[:, :3], np.ones(len(P_)), P_[:, 3], np.zeros(len(P_)), [po], CS)
def exclude(lc):
    for c in lc.children:
        if c.collection == CP: c.exclude = True
exclude(bpy.context.view_layer.layer_collection)

# ---------------- 행정경계 ----------------
b = S["boundary"]; cu_ = bpy.data.curves.new("부암동_행정경계", "CURVE"); cu_.dimensions = "3D"; cu_.bevel_depth = 2.2; sp = cu_.splines.new("POLY"); sp.points.add(len(b)-1); sp.points.foreach_set("co", np.c_[b[:, :2], b[:, 2]+13, np.ones(len(b))].astype("f4").ravel()); sp.use_cyclic_u = True
o = bpy.data.objects.new("부암동_행정경계", cu_); cu_.materials.append(mat("경계선", (255, 70, 40), .5, 0, 3)); CA.objects.link(o); o.hide_render = True

# ---------------- 조명/카메라 ----------------
wd = bpy.data.worlds.new("하늘"); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; sk = nt.nodes.new("ShaderNodeTexSky"); sk.sky_type = [e for e in ("MULTIPLE_SCATTERING", "NISHITA") if e in sk.bl_rna.properties["sky_type"].enum_items.keys()][0]; sk.sun_elevation = math.radians(38); sk.sun_rotation = math.radians(120); sk.sun_disc = False
nt.links.new(sk.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = .13
su = bpy.data.lights.new("태양", "SUN"); su.energy = 4.6; su.angle = .009; su.color = (1, .91, .78); so = bpy.data.objects.new("태양", su); sc.collection.objects.link(so)
from mathutils import Vector
so.rotation_euler = Vector((-.70, .42, -.72)).to_track_quat("-Z", "Y").to_euler()      # 동남쪽 오전 햇빛
def cam(n, p, tgt, lens, ortho=None, agl=False):
    c = bpy.data.cameras.new(n); c.lens = lens; c.clip_end = 200000; o = bpy.data.objects.new(n, c); p = Vector(p); tgt = Vector(tgt)
    if agl: p.z += zat(p.x, p.y); tgt.z += zat(tgt.x, tgt.y)
    o.location = p; o.rotation_euler = (tgt-p).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
    if ortho: c.type = "ORTHO"; c.ortho_scale = ortho; o.rotation_euler = (0, 0, 0)
    return o
g = LM["changuimun"]; s_ = LM["seokpajeong"]; h_ = LM["hongjimun"]; wk = LM["whanki"]
cam("cam_01_전경", (760, -1230, 720), (-70, 20, 90), 34); cam("cam_02_수직", (0, 0, 3000), (0, 0, 0), 50, 2800)
cam("cam_03_골짜기에서본인왕산", (430, 520, 330), (-40, -420, 120), 32); cam("cam_04_북한산방향", (330, -900, 330), (-60, 300, 70), 30)
n_ = (-math.sin(g["ang"]), math.cos(g["ang"])); k = 1 if n_[1] > 0 else -1
cam("cam_05_창의문", (g["x"]+n_[0]*k*38+10, g["y"]+n_[1]*k*38, g["z"]+13), (g["x"], g["y"], g["z"]+5), 30)
cam("cam_06_석파정", (s_["x"]+75, s_["y"]+60, s_["z"]+48), (s_["x"]+8, s_["y"], s_["z"]+2), 38); g_ = LM["segeomjeong"]; cam("cam_10_세검정", (g_["x"]-24, g_["y"]-20, g_["z"]+17), (g_["x"], g_["y"], g_["z"]+4), 38); cam("cam_07_환기미술관", (wk["x"]-52, wk["y"]-55, wk["z"]+40), (wk["x"], wk["y"], wk["z"]+4), 35)
cam("cam_08_홍지문", (h_["x"]+45, h_["y"]+52, h_["z"]+26), (h_["x"]+4, h_["y"]+2, h_["z"]+4), 32)
sc.camera = bpy.data.objects["cam_01_전경"]
# 대기 원근(합성 대신 안개 박스)
sc.render.engine = "CYCLES"; sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .03; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = .25; sc.unit_settings.system = "METRIC"
for m_ in bpy.data.materials: haze(m_)
for i in bpy.data.images:
    if i.filepath: i.pack()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); print("saved", os.path.getsize(OUT)/1e6, "MB; faces", sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"))
