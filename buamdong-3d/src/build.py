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
def stone(n, col, w, h, mort=.03, var=.8, jn=.45):
    m = mat(n, rough=.9); t = NT(m); b = t.n("ShaderNodeTexBrick", Color1=rgb(col), Color2=rgb([v*var for v in col]), Mortar=rgb([v*jn for v in col]), Scale=1., Mortar_Size=mort, Mortar_Smooth=.4, Brick_Width=w, Row_Height=h, Vector=t.n("ShaderNodeUVMap", {"uv_map": "UV"}).outputs[0])
    t.set(t.b.inputs["Base Color"], t.mix(t.m("MULTIPLY", t.noise(.8, 6.), .7), b.outputs[0], t.mix(1., b.outputs[0], rgb((165, 155, 140)), "MULTIPLY"))); t.bump(t.m("SUBTRACT", t.noise(3., 5.), b.outputs[1]), .7, .08); return m
mFound = stone("축대석", (158, 150, 138), .7, .45); mFort = stone("성돌", (196, 186, 168), .75, .5); mCap = stone("여장", (206, 198, 184), .5, .28, .02)
mWood = mat("단청기둥", (122, 48, 34), .6); mDan = mat("단청_녹", (52, 98, 84), .6); mPl = mat("회벽", (232, 226, 212), .9); mPaper = mat("창호지", (226, 212, 182), .9); mDeck = mat("고가콘크리트", (164, 162, 156), .8); mAsp = mat("아스팔트", (66, 67, 70), .9)
mWhite = mat("백색콘크리트", (232, 230, 224), .55); mGran = stone("화강석판", (200, 194, 182), 1.2, .6, .012); mGlass = mat("유리", (40, 56, 66), .08); mMetal = mat("금속지붕", (120, 134, 136), .35, .7); mDark = mat("어두움", (20, 20, 22), .9)
def lattice(n, col, bar, pu=.17, pv=.24):      # 창살(띠살) 창호
    m = mat(n, rough=.85); t = NT(m); u = t.n("ShaderNodeSeparateXYZ", _0=t.n("ShaderNodeUVMap", {"uv_map": "UV"}).outputs[0]); f = lambda k, p, w: t.m("LESS_THAN", t.m("FRACT", t.m("DIVIDE", u.outputs[k], p)), w)
    t.set(t.b.inputs["Base Color"], t.mix(t.m("MAXIMUM", f(0, pu, .26), t.m("MAXIMUM", f(1, pv, .16), f(0, pu*6, .12))), rgb(col), rgb(bar))); return m
def ribs(n, col, pitch=.42, dep=.42):             # 세로 골 콘크리트
    m = mat(n, rough=.85); t = NT(m); u = t.n("ShaderNodeSeparateXYZ", _0=t.n("ShaderNodeUVMap", {"uv_map": "UV"}).outputs[0]); w = t.m("LESS_THAN", t.m("FRACT", t.m("DIVIDE", u.outputs[0], pitch)), .38)
    c = t.mix(t.m("MULTIPLY", t.noise(.5, 5.), .5), rgb(col), rgb([v*.86 for v in col])); t.set(t.b.inputs["Base Color"], t.mix(w, c, rgb([v*dep for v in col]))); t.bump(t.m("SUBTRACT", 1., w), .8, .1); return m
def rubble(n, col, sc_=1.6, joint=.5):            # 막돌쌓기
    m = mat(n, rough=.95); t = NT(m); P = t.n("ShaderNodeNewGeometry").outputs["Position"]; e = t.n("ShaderNodeTexVoronoi", {"feature": "DISTANCE_TO_EDGE"}, Vector=P, Scale=sc_).outputs["Distance"]; q = t.n("ShaderNodeSeparateColor", _0=t.n("ShaderNodeTexVoronoi", Vector=P, Scale=sc_).outputs["Color"]).outputs[0]
    t.set(t.b.inputs["Base Color"], t.mix(t.m("LESS_THAN", e, .045), t.mix(q, rgb(col), rgb([v*.72 for v in col])), rgb([v*joint for v in col]))); t.bump(t.m("MINIMUM", e, .12), .9, .5); return m
mPaper = lattice("창호지", (222, 206, 174), (118, 78, 48)); mPaperB = lattice("창호_검은살", (196, 186, 166), (34, 30, 28))
mPine = mat("소나무목재", (168, 104, 54), .6); mPineD = mat("소나무목재_진", (138, 82, 42), .65); mOld = mat("고목재", (108, 66, 42), .7); mOldD = mat("고목재_진", (84, 52, 34), .75); mBlk = mat("검은목재", (36, 32, 30), .6)
mBrG = stone("회갈전돌", (158, 146, 124), .3, .085, .012); mBrR = stone("붉은전돌", (168, 84, 60), .3, .1, .012); mRub = rubble("막돌_분홍", (188, 158, 132), 1.5); mRubW = rubble("막돌담", (196, 178, 150), 2.1, .85); mWSt = stone("백색석재", (218, 212, 200), .6, .3, .008, .96, .78); mPlain = mat("백색돌기둥", (206, 200, 188), .85)
mRib = ribs("세로골_서울미술관", (190, 160, 114)); mFlute = ribs("세로골_M2", (226, 208, 178), .5, .7); mTeal = ribs("U글라스", (142, 176, 176), .3, .82); mTeal.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .18
mLead = stone("납판", (116, 126, 136), .9, 1.1, .012); mGranW = stone("화강석_환기", (220, 209, 186), 1.15, .58, .012, .95, .72); mGrass = mat("잔디", (118, 122, 62), 1); t = NT(mGrass); t.set(t.b.inputs["Base Color"], t.mix(t.noise(.6, 6.), rgb((92, 108, 52)), rgb((150, 138, 84))))
mBlock = stone("시멘트블록", (184, 180, 168), .62, .31, .016); mRust = mat("붉은조각", (120, 34, 40), .5); mRock = mat("화강암반", rough=.95); t = NT(mRock); t.set(t.b.inputs["Base Color"], t.mix(t.noise(.55, 8.), rgb((150, 126, 100)), rgb((206, 188, 160)))); t.bump(t.noise(1.4, 8.), .6, .3)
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
    def box(s, cx, cy, z0, l, w, h, an=0, mi=0, taper=0, nb=False, **kw):
        ca, sa = math.cos(an), math.sin(an); P = lambda k: [(cx+u*ca-v*sa, cy+u*sa+v*ca) for u, v in ((-l/2+k, -w/2+k), (l/2-k, -w/2+k), (l/2-k, w/2-k), (-l/2+k, w/2-k))]
        a, b = P(0), P(taper)
        for i in range(4):
            j = (i+1) % 4; L = math.dist(a[i], a[j]); s.face([(*a[i], z0), (*a[j], z0), (*b[j], z0+h), (*b[i], z0+h)], mi, [(0, 0), (L, 0), (L, h), (0, h)], **kw)
        s.face([(*p, z0+h) for p in b], mi, **kw); nb or s.face([(*p, z0) for p in a[::-1]], mi, **kw)
    def cyl(s, x, y, z0, r, h, mi=0, n=8, r2=None, **kw):
        r2 = r if r2 is None else r2; A = [(math.cos(2*math.pi*i/n), math.sin(2*math.pi*i/n)) for i in range(n)]
        for i in range(n):
            a, b = A[i], A[(i+1) % n]; s.face([(x+a[0]*r, y+a[1]*r, z0), (x+b[0]*r, y+b[1]*r, z0), (x+b[0]*r2, y+b[1]*r2, z0+h), (x+a[0]*r2, y+a[1]*r2, z0+h)], mi, [(i*.3, 0), (i*.3+.3, 0), (i*.3+.3, h), (i*.3, h)], **kw)
        if r2 > 0: s.face([(x+a[0]*r2, y+a[1]*r2, z0+h) for a in A], mi, **kw)
    def prism(s, poly, z0, z1, mi=0, top=None, **kw):
        """poly: 반시계 (x,y); z1: 높이 또는 꼭짓점별 높이"""
        n = len(poly); z1 = z1 if hasattr(z1, "__len__") else [z1]*n; u = 0
        for i in range(n):
            j = (i+1) % n; a, b = poly[i], poly[j]; L = math.dist(a, b); s.face([(*a, z0), (*b, z0), (*b, z1[j]), (*a, z1[i])], mi, [(u, 0), (u+L, 0), (u+L, z1[j]-z0), (u, z1[i]-z0)], **kw); u += L
        s.face([(*q, z) for q, z in zip(poly, z1)], mi if top is None else top, **kw)
    def rock(s, x, y, z, rx, ry, rz, mi=0, an=0, seed=0, nu=22, nv=12):
        r = np.random.default_rng(seed); W_ = r.normal(0, 1, (7, 3)); ph = r.uniform(0, 6.3, 7); ca, sa = math.cos(an), math.sin(an)
        def P(i, j):
            t, f = 2*math.pi*(i % nu)/nu, math.pi*(j/nv-.5); d = np.array([math.cos(f)*math.cos(t), math.cos(f)*math.sin(t), math.sin(f)]); k = 1+.055*np.sin(W_@d*2.4+ph).sum(); d = np.sign(d)*abs(d)**.8*k; return (x+d[0]*rx*ca-d[1]*ry*sa, y+d[0]*rx*sa+d[1]*ry*ca, z+d[2]*rz)
        for i in range(nu):
            for j in range(nv): s.face([P(i, j), P(i+1, j), P(i+1, j+1), P(i, j+1)], mi)
    def disc(s, c, an, r, mi, half=False, r0=0, n=24):
        """수직 원판(법선 방위각 an). r0>0이면 고리"""
        ta = (-math.sin(an), math.cos(an)); m_ = n//2 if half else n; A = [math.pi*(1 if half else 2)*i/m_ for i in range(m_+1)]; P = lambda q, t: (c[0]+ta[0]*q*math.cos(t), c[1]+ta[1]*q*math.cos(t), c[2]+q*math.sin(t))
        for a, b in zip(A, A[1:]): 
            f = [P(r0, a), P(r, a), P(r, b), P(r0, b)] if r0 else [P(0, 0), P(r, a), P(r, b)]; s.face(f, mi, [(r*math.cos(q)+5, r*math.sin(q)+5) for q in (a, a, b, b)][:len(f)])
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
WC = dict(brick=(150, 82, 62), brick2=(122, 72, 58), beige=(198, 176, 142), white=(228, 225, 218), granite=(188, 184, 176), grey=(142, 142, 142), stucco=(214, 202, 178), greybrick=(170, 164, 156), darkbrick=(98, 94, 92))
RC = dict(green=(74, 122, 88), white=(206, 204, 198), grey=(148, 147, 143), terrace=(150, 104, 82), red_flat=(166, 88, 60), hip_red=(158, 80, 56), hip_dark=(70, 70, 74), gable_red=(172, 92, 62), mono=(150, 156, 160))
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
    p, z, h = b["poly"], b["z0"], b["h"]; j = rng.uniform(.9, 1.08); wc = tuple(min(250, v*j) for v in WC[b["wall"]]); rc = tuple(min(250, v*rng.uniform(.9, 1.1)) for v in RC[b["roof"]]); br = float(b["wall"] in ("brick", "brick2", "beige", "greybrick", "darkbrick")); K = dict(c=wc, bid=i % 997+.5, brick=br)
    m.strip(p, b["zmin"], z, 3, c=(158, 150, 138)); m.strip(p, z, z+h, 0, voff=0, **K)
    cx, cy, an, L, W = rect(p)
    if b["roof"] == "mono":
        ca, sa = math.cos(an), math.sin(an); dn = W*.24; hz = [z+h+(.5+((x-cx)*-sa+(y-cy)*ca)/W)*dn for x, y in p]; q = inset(p, -.18); n = len(p)
        for a_ in range(n): e = (a_+1) % n; m.face([(*p[a_], z+h), (*p[e], z+h), (*p[e], hz[e]), (*p[a_], hz[a_])], 1, c=tuple(v*.96 for v in wc))
        m.prism(q, min(hz)-.02, [v+.16 for v in hz], 4, c=rc); return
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
def hroof(m, cx, cy, z, an, L, W, rise, style="paljak", mi=0, ov=1.1, lift=.55, nu=28, nv=16, gm=3):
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
            e = [P(q*(L/2-.05), v_, -.25) for v_ in np.linspace(-W/2, W/2, 9)]; b_ = [(x, y, z-.1) for x, y, _ in (e[0], e[-1])]; f_ = [b_[0], b_[1]]+e[::-1]; m.face(f_ if q > 0 else f_[::-1], gm, [(math.dist(e_[:2], b_[0][:2]), e_[2]-z+3) for e_ in (f_ if q > 0 else f_[::-1])])
    rl = l-(0 if style == "matbae" else .42*w if style == "paljak" else w)
    def ridge(p, q, n, r=.17, zadd=.12):
        for k in range(n):
            a = P(p[0]+(q[0]-p[0])*k/n, p[1]+(q[1]-p[1])*k/n, zadd); b = P(p[0]+(q[0]-p[0])*(k+1)/n, p[1]+(q[1]-p[1])*(k+1)/n, zadd); L_ = math.dist(a[:2], b[:2]) or 1; nx, ny = -(b[1]-a[1])/L_*r, (b[0]-a[0])/L_*r
            for s in (1, -1): m.face([(a[0]+s*nx, a[1]+s*ny, a[2]-.25), (b[0]+s*nx, b[1]+s*ny, b[2]-.25), (b[0]+s*nx, b[1]+s*ny, b[2]+.2), (a[0]+s*nx, a[1]+s*ny, a[2]+.2)][::s], mi, c=(92, 93, 95))
            m.face([(a[0]+nx, a[1]+ny, a[2]+.2), (a[0]-nx, a[1]-ny, a[2]+.2), (b[0]-nx, b[1]-ny, b[2]+.2), (b[0]+nx, b[1]+ny, b[2]+.2)], mi, c=(60, 62, 66))
    ridge((-rl, 0), (rl, 0), 10)
    if style != "matbae":
        for su in (-1, 1):
            for sv in (-1, 1): ridge((su*rl, 0) if style == "ujingak" else (su*(l-.42*w), sv*w*.58), (su*l*.985, sv*w*.985), 8, .13, .06)
mJeon = stone("전돌여장", (128, 124, 118), .34, .1, .012)
HM = [mGiwa, mWood, mDan, mPl, mPaper, mFort, mCap, mDark, mJeon]
def hanok(m, cx, cy, z, an, L, W, h=2.9, rise=None, style="paljak", bays=None, open_=False, base=.6, zmin=None, gm=3, wm=3, ww=.62, wz=None, bx=1.4, ov=1.1):
    ca, sa = math.cos(an), math.sin(an); T = lambda u, v: (cx+u*ca-v*sa, cy+u*sa+v*ca); zmin = z-3 if zmin is None else zmin
    m.box(cx, cy, zmin, L+bx, W+bx, z+base-zmin, an, 5); z += base; bays = bays or max(2, round(L/2.6)); bw = max(1, round(W/2.6))
    cols = [(-L/2+L*i/bays, s*W/2) for i in range(bays+1) for s in (-1, 1)]+[(s*L/2, -W/2+W*i/bw) for i in range(1, bw) for s in (-1, 1)]
    for u, v in cols: m.cyl(*T(u, v), z, .17, h, 1, 8)
    m.box(cx, cy, z+h-.38, L+.35, W+.35, .4, an, 2)
    if not open_:
        m.box(cx, cy, z, L-.12, W-.12, h-.3, an, wm); wz = wz or (.45, h*.62)
        for i in range(bays):
            for s in (-1, 1): u = -L/2+L*(i+.5)/bays; m.box(*T(u, s*(W/2-.03)), z+wz[0], L/bays*ww, .1, wz[1], an, 4)
    else:
        for s in (-1, 1): m.box(*T(0, s*W/2), z+.75, L, .1, .12, an, 1); m.box(*T(s*L/2, 0), z+.75, .12, W, .12, an, 1)
    hroof(m, cx, cy, z+h, an, L, W, rise or W*.42, style, gm=gm, ov=ov)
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
def brickpara(m, v, t, L, W):      # 전돌 여장(측면 협문), 석루조
    a = v["ang"]; ca, sa = math.cos(a), math.sin(a); T = lambda u, w: (v["x"]+u*ca-w*sa, v["y"]+u*sa+w*ca)
    def pr(u, w, l, an): m.box(*T(u, w), t, l, .5, 1.15, a+an, 8); m.box(*T(u, w), t+1.15, l+.04, .75, .2, a+an, 0, taper=.16, c=(86, 86, 88))
    for s in (-1, 1):
        pr(0, s*(W/2-.28), L, 0); [m.box(*T(q*2.9, s*(W/2+.3)), t-1.25, .45, .9, .45, a, 6, taper=.08) for q in (-1, 1)]
        for w in (-1, 1): pr(s*(L/2-.28), w*(W/4+.5), W/2-1, math.pi/2)
def gate(k, nm, L, W, h, aw, ah, pl, pw, bays):
    v = LM[k]; m = M(); z = min(zat(v["x"]+a, v["y"]+b) for a in (-4, 0, 4) for b in (-4, 0, 4))
    arch_block(m, v["x"], v["y"], z, L, W, h, v["ang"], [(0, aw, ah)]); brickpara(m, v, z+h, L, W); hanok(m, v["x"], v["y"], z+h, v["ang"], pl, pw, 2.9, 2.9, "ujingak", bays, True, .3, z+h-.1); m.obj(nm, HM, CL); return z
# 창의문: 체성 높이 5.5 m, 폭 7.62 m, 홍예 바깥 3.75x3.87 m, 안 3.75x4.83 m, 총안 없는 전돌 여장, 좌우 등성계단과 협문, 잡상
def changuimun():
    v = LM["changuimun"]; m = M(); a = v["ang"]; ca, sa = math.cos(a), math.sin(a); k = 1 if ca > 0 else -1    # k: 도성 바깥(부암동) 쪽
    T = lambda u, w: (v["x"]+u*ca-w*sa, v["y"]+u*sa+w*ca); L, W, h = 17, 7.62, 5.5; z = min(zat(v["x"]+p, v["y"]+q) for p in (-4, 0, 4) for q in (-4, 0, 4))
    arch_block(m, *T(0, k*W/4), z, L, W/2, h, a, [(0, 3.87, 3.75)]); arch_block(m, *T(0, -k*W/4), z, L, W/2, h, a, [(0, 4.83, 3.75)]); t = z+h
    def para(u, w, l, an): m.box(*T(u, w), t, l, .55, 1.3, a+an, 8); m.box(*T(u, w), t+1.3, l+.04, .8, .22, a+an, 0, taper=.16, c=(86, 86, 88))
    for s in (-1, 1):
        para(0, s*(W/2-.3), L, 0); [m.box(*T(q*2.9, s*(W/2+.3)), t-1.3, .5, .95, .5, a, 6, taper=.08) for q in (-1, 1)]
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
# 사진 대조로 다시 만든 한옥들. 재질 번호: 0 기와 1 목재 2 부재 3 벽 4 창호 5 기단 6 돌 7 어두움 8 전돌여장 9 회갈전돌 10 막돌 11 백색석재 12 붉은전돌
hmx = lambda wood, dark, paper=mPaper, rub=mRubW: [mGiwa, wood, dark, mPl, paper, mFort, mCap, mDark, mJeon, mBrG, rub, mWSt, mBrR, mPlain]
EXTRA = []       # 손으로 배치한 나무 (x, y, z, 크기, 회전, 종류)
def site(k): v = LM[k]; a = v["ang"]; ca, sa = math.cos(a), math.sin(a); return v, a, lambda u, w: (v["x"]+u*ca-w*sa, v["y"]+u*sa+w*ca), v.get("zp", v["z"])
def rail(m, T, a, p, q, z, h=.75, mi=1, st=.55):
    L = math.dist(p, q); an = a+math.atan2(q[1]-p[1], q[0]-p[0]); c = T((p[0]+q[0])/2, (p[1]+q[1])/2); [m.box(*c, z+k*h, L, .08, .08, an, mi) for k in (.12, .55, 1)]
    for i in range(int(L/st)+1): f = min(1, i*st/L); m.box(*T(p[0]+(q[0]-p[0])*f, p[1]+(q[1]-p[1])*f), z, .07, .07, h, an, mi)
def tilewall(m, T, a, p, q, h=1.8, mi=10, z=None, th=.42):
    L = math.dist(p, q); n = max(1, round(L/2.6)); an = a+math.atan2(q[1]-p[1], q[0]-p[0])
    for i in range(n): f = (i+.5)/n; c = T(p[0]+(q[0]-p[0])*f, p[1]+(q[1]-p[1])*f); zz = zat(*c) if z is None else z; m.box(*c, zz-1.5, L/n+.02, th, h+1.5, an, mi); m.box(*c, zz+h, L/n+.02, th+.5, .32, an, 0, taper=.2, c=(80, 82, 86))
def steps(m, T, a, u, wd, w0, w1, z0, z1, mi=5):
    n = max(2, round(abs(z1-z0)/.19)); d = (w1-w0)/n
    for i in range(n): m.box(*T(u, w0+d*(i+.5)), min(z0, z1)-1, wd, abs(d)+.02, z0+(z1-z0)*(i+1)/n-min(z0, z1)+1, a, mi)
# 석파정: 정면(-w) 7칸 행랑채(아래 장대석과 회색 전돌, 위 회벽과 작은 창), 왼쪽 팔작 사랑채, 뒤 높은 단의 별채
v, a, T, z = site("seokpajeong"); m = M(); hk = lambda u, w, L, W, da, st, h, dz=0, **k: hanok(m, *T(u, w), z+dz, a+da, L, W, h, None, st, zmin=z+dz-2.5, **k)
hk(3, -13, 19, 4, 0, "paljak", 2.7, bays=7, ww=.34, wz=(1.95, .55)); m.box(*T(4.3, -15.08), z-.5, 16, .22, 1.9, a, 11); m.box(*T(4.3, -15.06), z+1.4, 16, .18, 1.0, a, 9); m.box(*T(-5.1, -15.1), z+.6, 2.3, .16, 2.3, a, 1)
hk(5, -4.5, 13, 4, 0, "paljak", 2.8); hk(5, 5, 14, 4, 0, "paljak", 2.8); hk(0, .5, 7, 3.6, Q, "matbae", 2.6); hk(10.5, .5, 7, 3.6, Q, "matbae", 2.6)
hk(-13, -3, 13, 5.6, 0, "paljak", 3.1, bays=4, ww=.8); hk(-9.5, 2.5, 7.5, 4.4, Q, "paljak", 2.9)
m.box(*T(-2, 11.2), z-1, 23, .5, 5.2, a, 9); tilewall(m, T, a, (-13.4, 11.2), (9.4, 11.2), .25, 9, z+4.2); hk(-2, 15, 15, 4.6, 0, "paljak", 2.9, 3.6, bays=6, ww=.72)
for p_, q_ in (((22, -13), (22, 19)), ((22, 19.5), (-21, 19.5)), ((-21, 19.5), (-21, 4)), ((13, -13.5), (22, -13.5))): tilewall(m, T, a, p_, q_, 1.9)
m.obj("석파정", hmx(mOld, mOldD), CL); PINE = (*T(-25, -9), zat(*T(-25, -9)))
# 유수성중관풍루(계곡의 정자)와 너럭바위: 위치는 추정
x, y = T(-30, 40); zz = zat(x, y)+.6; m = M(); m.box(x, y, zz-3, 4.6, 4.6, 3, a, 10)
for i in (-1, 1):
    for j in (-1, 1): m.box(x+i*1.35*math.cos(a)-j*1.35*math.sin(a), y+i*1.35*math.sin(a)+j*1.35*math.cos(a), zz, .22, .22, 2.6, a, 1)
m.box(x, y, zz+2.3, 3.1, 3.1, .35, a, 2); m.box(x, y, zz+2.65, 4.9, 4.9, 1.0, a, 7, taper=1.6); m.box(x, y, zz+3.65, 1.7, 1.7, .7, a, 7, taper=.6); m.obj("석파정_관풍루", hmx(mOld, mOldD), CL)
x, y = T(-46, 26); m = M(); m.rock(x, y, zat(x, y)+1.5, 9, 6, 6.5, 0, a, 3, 40, 22); m.rock(x+9*math.cos(a), y+9*math.sin(a), zat(x, y), 6, 5, 3.4, 0, a, 4, 30, 16); m.obj("석파정_너럭바위", [mRock], CL)
# 무계원: 정면(+w) 사주문과 꽃담, 한 단 위 안마당, 안채(뒤)·행랑채(왼쪽)·돌기둥 위 누마루 사랑채(오른쪽)
v, a, T, z0 = site("mugyewon"); z, zf = z0+.4, z0-1.9; m = M(); hk = lambda u, w, L, W, da, st, h, dz=0, **k: hanok(m, *T(u, w), z+dz, a+da, L, W, h, None, st, zmin=z+dz-2, **k)
hk(1, -10.5, 18, 4.8, 0, "paljak", 2.7, ww=.8, bays=6); hk(-5, -9, 8, 4.4, Q, "paljak", 2.8, bays=3); hk(12.6, -3, 13, 4.6, Q, "paljak", 2.7, ww=.7, bays=5); rail(m, T, a, (-7.2, -4.4), (-2.8, -4.4), z+.6)
for u0, u1 in ((-16, 1.6), (5.4, 16)): m.box(*T((u0+u1)/2, 6), zf-1, u1-u0, .7, z-zf+1.15, a, 10)
steps(m, T, a, 3.5, 3.6, 8.6, 5.7, zf, z, 5)
sw, fl = 4.6, z+.55; m.box(*T(-9, sw), zf-1, 13.4, 5.4, fl-zf+1, a, 11); hanok(m, *T(-9, sw), fl, a, 13, 5.8, 2.7, 2.7, "paljak", 4, zmin=fl-.25, base=.05, ww=.86, bx=.3, ov=1.35)
for i in range(5): m.box(*T(-15.3+12.6*i/4, sw+3.35), zf-.5, .75, .75, fl-zf+.3, a, 13, taper=.12)
m.box(*T(-9, sw+3.3), fl-.32, 12.6, 1.0, .28, a, 1); rail(m, T, a, (-15.2, sw+3.75), (-2.8, sw+3.75), fl, .8)
for i in range(3): m.box(*T(-13.6+4.1*i, sw+2.75), zf+.9, 2.2, .12, 1.1, a, 7)
for u0, u1 in ((-16, 7.6), (12.4, 16)): tilewall(m, T, a, (u0, 14), (u1, 14), 1.5, 9, zf, .5)
for q in (-1, 1): m.box(*T(10+q*1.55, 14), zf-.5, .34, .34, 3.3, a, 1); m.box(*T(10+q*2.15, 14), zf-.5, .8, 1.2, 2.8, a, 9); m.box(*T(10+q*1.1, 13.4), zf+.15, .9, .1, 2.3, a+q*1.2, 2)
m.box(*T(10, 14), zf+2.55, 3.9, .3, .3, a, 1); m.box(*T(10, 14.25), zf+2.15, 1.5, .08, .42, a, 3); hroof(m, *T(10, 14), zf+2.85, a, 4.0, 1.6, .95, "matbae", ov=.75, lift=.2, nu=16, nv=10)
m.box(*T(6.6, 3), z-.5, 1.15, 1.15, 3.9, a, 9); m.box(*T(6.6, 3), z+3.4, 1.6, 1.6, .5, a, 0, taper=.4, c=(80, 82, 86))
for p_, q_ in (((16.3, 14), (16.3, -14)), ((16.3, -14.4), (-16.3, -14.4)), ((-16.3, -14.4), (-16.3, 1))): tilewall(m, T, a, p_, q_, 1.7, 10)
for u, w, r, k in ((1, -1.5, .85, 4), (-5.5, -1, .42, 5), (14.2, 8.6, .6, 0)): x, y = T(u, w); zz = zat(x, y); m.cyl(x, y, zz-.3, 1.5*r+.4, .6, 6, 14); EXTRA.append((x, y, zz, r, u, k))
m.obj("무계원", hmx(mPine, mPineD), CL)
# 석파랑: 길가 검은 목재 한옥 + 분홍빛 막돌 계단과 축대 위의 석파정 별당(ㄱ자, 벽돌 박공에 둥근창·반원창·네모창)
v, a, T, z = site("seokparang"); zt = z+5.4; m = M(); F_ = a+Q
m.box(*T(-3.2, -8.4), z-1.5, 24.5, .8, 7.7, a, 10); steps(m, T, a, 11.4, 2.6, 7, -9.5, z, zt, 5)
for u in (9.75, 13.05): m.prism([T(u-.3, -9.6), T(u+.3, -9.6), T(u+.3, 7.4), T(u-.3, 7.4)], z-2, [zt+1.0, zt+1.0, z+.9, z+.9], 10)
arch_block(m, *T(11.4, -11.2), zt, 4.4, .9, 3.3, a, [(0, 2.1, 2.6)], 10)
hanok(m, *T(-4.6, -14.6), zt, a, 13, 4.2, 2.45, 1.75, "matbae", 4, zmin=zt-2, gm=9, ww=.8); hanok(m, *T(4.8, -13), zt, F_, 7.6, 5, 2.5, 2.0, "matbae", 2, zmin=zt-2, gm=9, wm=9, ww=.01, ov=.7)
m.box(*T(4.8, -13), zt+.5, 5.46, 8.06, 2.5, a, 9); m.box(*T(4.8, -13), zt-.5, 5.6, 8.2, 1.05, a, 13); m.box(*T(-11.1, -14.6), zt+.5, .3, 4.45, 2.55, a, 9)
wx = (*T(-11.3, -14.6), zt+2.1); m.disc(wx, a+math.pi, 1.02, 12, r0=.72); wx = (*T(-11.29, -14.6), zt+2.1); m.disc(wx, a+math.pi, .72, 4)
wx = (*T(4.8, -8.93), zt+1.75); m.disc(wx, F_, 1.0, 11, True, .78); m.disc(wx, F_, .78, 4, True); m.box(*T(7.55, -13), zt+1.4, .12, 1.5, 1.2, a, 4)
fl = z+1.5; hanok(m, *T(-5, 1.8), fl, a, 13, 5.6, 2.7, 2.4, "paljak", 4, zmin=fl-.2, base=.05, bx=.4, wm=1, ww=.86); m.box(*T(-5, 1.8), z-1, 11.6, 3.8, 2.4, a, 7)
for i in range(5):
    for s_ in (-1, 1): m.box(*T(-11.3+12.6*i/4, 1.8+s_*2.6), z-.6, .55, .55, 2.0, a, 13, taper=.06)
hanok(m, *T(-14.6, -2), z+.4, F_, 9, 4.6, 2.7, 2.1, "paljak", 3, zmin=z-2, wm=9, ww=.5)
arch_block(m, *T(4, 6.2), z, 3.4, 1.2, 2.7, a, [(0, 1.5, 2.1)], 9); hroof(m, *T(4, 6.2), z+2.75, a, 3.4, 1.2, .8, "matbae", ov=.5, lift=.2, nu=14, nv=8, gm=9)
for u, w, r, k in ((6.8, 3, .5, 0), (1.9, -5, .5, 3), (-14, 7, .55, 1), (15.5, -14, .9, 0), (-13.5, -18, 1, 1), (1, -19, 1.05, 0)): x, y = T(u, w); EXTRA.append((x, y, zat(x, y), r, u, k))
m.obj("석파랑(석파정 별당)", hmx(mBlk, mBlk, mPaperB, mRub), CL)
v = LM["library"]; comp("청운문학도서관", "library", [(0, 0, min(v["L"], 22), min(v["W"], 9), 0, "paljak", 3.3)])
# 세검정: 큰 화강암 바위 위 흰 돌기둥, 개천(-w) 쪽으로 가운데 한 칸이 나온 丁자형 팔작지붕
v, a, T, _ = site("segeomjeong"); m = M(); z = max(zat(*T(5*math.cos(q), 5*math.sin(q))) for q in range(7))+1.5
hanok(m, *T(0, 1), z, a, 6.6, 2.8, 2.5, 1.7, "paljak", 3, True, .22, z, bx=.4); hanok(m, *T(0, -1.7), z+.02, a+Q, 4.4, 2.3, 2.5, 1.6, "paljak", 2, True, .22, z, bx=.4)
for p_, q_ in (((-3.3, 2.4), (3.3, 2.4)), ((-3.3, -.4), (-3.3, 2.4)), ((3.3, -.4), (3.3, 2.4)), ((-3.3, -.4), (-1.15, -.4)), ((1.15, -.4), (3.3, -.4)), ((-1.15, -.4), (-1.15, -3.9)), ((1.15, -.4), (1.15, -3.9)), ((-1.15, -3.9), (1.15, -3.9))): rail(m, T, a, p_, q_, z+.22, .6, 2, .3)
for u, w in ((-3.2, 2.3), (-1.1, 2.3), (1.1, 2.3), (3.2, 2.3), (-3.2, -.3), (3.2, -.3), (-1.1, -3.8), (1.1, -3.8), (-1.1, -.3), (1.1, -.3)): m.box(*T(u, w), z-2.6, .8, .8, 2.6, a, 13, taper=.17)
m.obj("세검정", hmx(mWood, mDan), CL); m = M(); x, y = T(.6, -1.2); m.rock(x, y, z-3.7, 4.6, 4.0, 2.9, 0, a, 11, 44, 26)
for u, w, rx, ry, rz, dz, q in ((-5, -6.5, 5, 3, 1.3, -5.4, 1), (6, -7.5, 7, 3.6, 1.5, -5.6, 2), (13, -6.5, 5, 3, 1.4, -5.3, 5), (-3.6, -3.4, 2.6, 2, 1.6, -4.4, 6)): x, y = T(u, w); m.rock(x, y, z+dz, rx, ry, rz, 0, a, q, 34, 18)
m.obj("세검정_암반", [mRock], CL)
# 백석동천 별서터(주춧돌, 연못)
v = LM["baeksasil"]; m = M()
for i in range(4):
    for j in range(3): x, y = v["x"]+i*2.4-4, v["y"]+j*2.4; m.box(x, y, zat(x, y)-.6, .5, .5, 1.5, 0, 0)
m.cyl(v["x"], v["y"]-9, v["z"]-1.2, 7, 1.5, 0, 28); m.cyl(v["x"], v["y"]-9, v["z"]-1, 6.4, 1.34, 1, 28); m.obj("백석동천_별서터", [mFort, mWat], CL)
LMM = [mWhite, mGran, mGlass, mMetal, mWall, mRoof, mFound, mDark]
def local(v):
    a = v["ang"]; ca, sa = math.cos(a), math.sin(a); return a, lambda u, w: (v["x"]+u*ca-w*sa, v["y"]+u*sa+w*ca)
# 서울미술관: 길(+w) 쪽 꺾인 세로골 외벽, 북쪽 끝 청록 유리면, 잔디 언덕과 단, 옥상 정원
v, a, T, _ = site("seoulmuseum"); m = M(); z = min(zat(*T(u, 15)) for u in (-24, -8, 8, 24)); zt = z+14.2; RM = [mRib, mGrass, mTeal, mWhite, mat("현수막", (70, 98, 132), .7), mBlk, mRust, mGlass]
BP = [(-26, -14), (26, -14), (26, -8), (9, 0), (4, -1), (-3, 6), (-8, 4), (-15, 11), (-26, 13)]; m.prism([T(*q) for q in BP], z-4, zt+.9, 0, 1); m.prism([T(*q) for q in [(-25.6, -13.6), (25.6, -13.6), (25.6, -8.4), (9, -.5), (4, -1.5), (-3, 5.5), (-8, 3.5), (-15, 10.5), (-25.6, 12.5)]], zt+.8, zt+.93, 1)
fac = lambda u: float(np.interp(u, [-26, -15, -8, -3, 4, 9, 26], [13, 11, 4, 6, -1, 0, -8]))
m.box(*T(-26.15, -.5), z-1, .35, 26.6, 15, a, 2)
for f in range(1, 4): m.box(*T(-26.4, -.5), z+f*3.7, .15, 26.8, .22, a, 3)
ns, nt_ = 26, 14
def hill(i, j):
    s_, t_ = i/ns, j/nt_; u = -9.5*(1-t_)+3*t_; u = u+(29-u)*s_; w = 12.6+(fac(u)-12.6)*t_; return (*T(u, w), z+2.3+(zt-3.3-z)*(t_*(1.35-.35*t_))+.5*math.sin(3*s_+2)*math.sin(math.pi*t_))
for i in range(ns):
    for j in range(nt_): m.face([hill(i+1, j), hill(i, j), hill(i, j+1), hill(i+1, j+1)], 1)
for i, n_ in ((0, 0), (ns, 0)):
    for j in range(nt_): p_, q_ = hill(i, j), hill(i, j+1); m.face([(p_[0], p_[1], z-3), (q_[0], q_[1], z-3), (q_[0], q_[1], q_[2]+.35), (p_[0], p_[1], p_[2]+.35)], 0, [(j*.9, 0), (j*.9+.9, 0), (j*.9+.9, 9), (j*.9, 9)])
for i, (w, h) in enumerate(((13, 2.5), (14.1, 1.6), (15.2, .8))): m.box(*T(8, w), z-2.5, 36-i*1.5, 1.1, h+2.5, a, 0)
for p_, q_ in zip(BP[5:], BP[6:]):         # 작은 사각창
    L = math.dist(p_, q_); an = a+math.atan2(q_[1]-p_[1], q_[0]-p_[0])
    for k in range(int(L/2.4)): f = (k+.6)/(L/2.4); m.box(*T(p_[0]+(q_[0]-p_[0])*f, p_[1]+(q_[1]-p_[1])*f), z+4+((k*37) % 5)*1.5, .75, .3, .75, an, 7)
an = a+math.atan2(2, -11); m.box(*T(-21.3, 12.35), z+5.2, 5.4, .3, 5.6, an, 4)      # 현수막
for i in range(len(BP)-1): rail(m, T, a, BP[i], BP[i+1], zt+.9, 1.0, 5, 1.4)
x, y = T(-1, -3)                                                                       # 옥상 고리 조각
for i in range(28):
    for j in range(10): m.face([(x+(1.5+.42*math.cos(q))*math.cos(p)*math.cos(a)-.42*math.sin(q)*math.sin(a), y+(1.5+.42*math.cos(q))*math.cos(p)*math.sin(a)+.42*math.sin(q)*math.cos(a), zt+2.7+(1.5+.42*math.cos(q))*math.sin(p)) for p, q in ((2*math.pi*(i+c)/28, 2*math.pi*(j+d)/10) for c, d in ((0, 0), (1, 0), (1, 1), (0, 1)))], 6)
m.obj("서울미술관", RM, CL)
for i, j, r in ((13, 4, .3), (17, 7, .36), (21, 5, .33), (22, 9, .4), (12, 9, .33), (17, 11, .42), (24, 12, .42), (7, 6, .24)): x, y, zz = hill(i, j); EXTRA.append((x, y, zz-.1, r, i, j % 2))
for u, w, r, k in ((-18, -4, .45, 1), (-10, -9, .4, 0), (8, -9, .5, 0), (17, -11, .45, 3), (-21, -10, .4, 4)): EXTRA.append((*T(u, w), zt+.9, r, u, k))
if True:      # 간판(Blender 내장 글꼴의 한글 대체 글꼴 사용)
    def sign(tx, p_, an_, size, mt):
        cu = bpy.data.curves.new("간판_"+tx, "FONT"); cu.body = tx; cu.size = size; cu.extrude = .07; cu.align_x = "CENTER"; cu.materials.append(mt); o = bpy.data.objects.new("간판_"+tx, cu); o.location = p_; o.rotation_euler = (math.pi/2, 0, an_); CL.objects.link(o)
    sign("서울미술관", (*T(5, 13.3), z+2.7), a+math.pi, 2.0, mWhite); sign("석파정", (*T(-21.2, 12.45), z+12.6), a+math.pi-math.atan2(2, 11), 1.0, mWhite); sign("서울미술관", (*T(-21.2, 12.45), z+11.4), a+math.pi-math.atan2(2, 11), 1.0, mWhite)
# 신관 M2: 석파정 마당을 향한 3층, 크림색 세로골 벽과 유리·청록 층간띠, 옥상 유리 상자 (위치·크기 추정)
v, a, T, zs = site("seokpajeong"); m = M(); zz = min(zat(*T(u, w)) for u in (27, 32, 37) for w in (-8, 0, 8))+.3; m.box(*T(32, 0), zz-4, 11, 20, 16, a, 1); m.box(*T(32.3, 0), zz-4, 11, 20.6, 16.3, a, 0)
for w, wd in ((-9.2, 2.4), (-2.2, 2.0), (9.2, 2.4)): m.box(*T(26.3, w), zz-1, .9, wd, 13.3, a, 0)
m.box(*T(26.55, 0), zz, .5, 17, 12, a, 1)
for f in range(1, 4): m.box(*T(26.4, 0), zz+f*4-.75, .5, 18, .85, a, 2)
for i in range(9): m.box(*T(26.28, -8+i*2), zz, .12, .1, 12, a, 4)
m.box(*T(26.1, 3), zz+3.2, 1.8, 9, .25, a, 4); rail(m, T, a, (26.6, -10), (26.6, 10), zz+12.3, 1, 4, 1.5); m.box(*T(31, -5), zz+12.3, 3, 3.4, 2.6, a, 2); m.obj("서울미술관_신관M2", [mFlute, mGlass, mTeal, mWhite, mBlk], CL)
# 환기미술관: 정면 +w. 납판 쌍둥이 볼트와 고창, 화강석 벽, 사선 계단 난간, 떠 있는 입구 상자와 탑, 오른쪽 옥외계단
v, a, T, z = site("whanki"); m = M(); WM = [mGranW, mLead, mTeal, mGlass, mMetal, mWhite, mBlk]
def bx(u0, u1, w0, w1, z0, z1, mi): m.box(*T((u0+u1)/2, (w0+w1)/2), z+z0, u1-u0, w1-w0, z1-z0, a, mi)
bx(-8, 8, -7.6, 7.6, -3, 8.4, 0); bx(-8.05, 8.05, -7.5, 7.5, 8.4, 10.1, 1)
for s_ in (-1, 1):
    bx(-7, 7, s_*7.55-.08, s_*7.55+.08, 8.75, 9.8, 2); [bx(-7+2.33*i-.1, -7+2.33*i+.1, s_*7.6-.12, s_*7.6+.12, 8.7, 9.9, 1) for i in range(7)]; bx(-8.4, 8.4, min(s_*7, s_*8.5), max(s_*7, s_*8.5), 10.0, 10.22, 1)
    r = 3.45; A = [(-r*math.cos(math.pi*i/20), r*.98*math.sin(math.pi*i/20)) for i in range(21)]; P = lambda u, w, h: (*T(u, s_*3.8+w), z+10.2+h)
    for i, (p_, q_) in enumerate(zip(A, A[1:])): m.face([P(8.1, *p_), P(8.1, *q_), P(-8.1, *q_), P(-8.1, *p_)][::-1], 1, [(0, i*.54), (0, i*.54+.54), (16.2, i*.54+.54), (16.2, i*.54)])
    for e_ in (-1, 1): f = [P(e_*8.1, *q) for q in (A if e_ > 0 else A[::-1])]; m.face(f, 1, [(q[0]+9, q[1]) for q in (A if e_ > 0 else A[::-1])])
for e_ in (-1, 1): bx(e_*8.05-.1, e_*8.05+.1, -.45, .45, 3, 11.3, 2); bx(e_*7.2-.9, e_*7.2+.9, -.7, .7, 10.2, 11.7, 1)
for i in range(5): bx(-5.8+2.6*i, -5.25+2.6*i, 7.55, 7.68, 6.3, 6.85, 1)
def para(u0, u1, w0, w1, za, zb_): m.prism([T(u0, w0), T(u1, w0), T(u1, w1), T(u0, w1)], z-2, [z+za, z+zb_, z+zb_, z+za], 0)
para(-6.5, 8.6, 7.6, 9.6, 6.9, 1.2); para(-6.5, 10, 9.6, 11.3, .9, 3.4)
bx(-14, -6.6, 2.2, 10.2, 3.3, 8.6, 0); bx(-13.4, -7, 2.2, 9.2, -.3, 3.3, 2); [bx(-13.4+1.28*i-.05, -13.4+1.28*i+.05, 9.15, 9.3, 0, 3.3, 6) for i in range(6)]; bx(-14.05, -10.6, 8, 10.25, 7.0, 8.4, 2); bx(-14.3, -10.3, 7.7, 10.6, 8.6, 8.8, 1); bx(-14.06, -13.9, 4.2, 5, 4.6, 6.4, 2)
bx(-14.6, -8, -5.5, 2.4, -2, 10.2, 0); bx(-14.8, -10.4, -4.6, .6, 10.2, 13, 0); bx(-15.4, -14.7, -3.6, -.4, 11.2, 12.4, 1); bx(-15, -10.2, -4.8, .8, 13, 13.2, 1)
steps(m, T, a, -17, 3, 11, -8, z, z+5.5, 0); para(-15.4, -14.7, -8, 11.5, 1.1, 1.1); m.prism([T(-19.2, -8), T(-18.6, -8), T(-18.6, 11.5), T(-19.2, 11.5)], z-2, [z+6.6, z+6.6, z+1.1, z+1.1], 0)
bx(11, 19, 5, 12.5, -2, 3.3, 0); bx(11.3, 18.7, 5.3, 12.2, 3.3, 6.4, 0); bx(10.9, 11.1, 5.8, 11.8, .2, 3, 3); bx(11.2, 11.35, 6.2, 11.4, 3.8, 6, 3); bx(11, 19, 5, 12.5, 6.4, 6.7, 1)          # 별관
bx(11.5, 19, -7, 1, -2, 3.4, 5); bx(11.4, 11.55, -6, 0, .3, 2.8, 3); bx(11.1, 19.4, -7.4, 1.4, 3.4, 3.65, 1)                                                                                                      # 수향산방(달관)
bx(-1, 20, 15.8, 16.2, -2, 1.7, 0); bx(-1, 20, 15.7, 16.3, 1.7, 1.85, 1); bx(19.8, 20.2, -8, 16, -2, 1.7, 0)
for u, w, r in ((4.5, 13.6, .62), (-1.5, 14.2, .55), (9.2, 13.8, .4)): x, y = T(u, w); EXTRA.append((x, y, zat(x, y), r, u, 0 if u > 0 else 1))
m.obj("환기미술관", WM, CL)
# 클럽에스프레소(붉은 벽돌)
v = LM["espresso"]; a, T = local(v); m = M(); m.box(*T(0, 0), v["z"]-2, 13, 9, 9.5, a, 4, c=(150, 74, 54), bid=3.5, brick=1.); pitched(m, v["x"], v["y"], v["z"]+7.5, a, 13, 9, 2.4, False, 5, (92, 74, 66)); m.obj("클럽에스프레소", LMM, CL)
# 세검정교회 첨탑
v = LM["gyobu1"]; m = M(); mR = mat("붉은십자가", (230, 40, 30), .5, 0, 1.2); m.box(v["x"], v["y"], v["z"]-2, 5, 5, 20, v["ang"], 0); m.box(v["x"], v["y"], v["z"]+18, 5, 5, 9, v["ang"], 1, taper=2.45); m.box(v["x"], v["y"], v["z"]+27, .3, .3, 3.2, v["ang"], 2); m.box(v["x"], v["y"], v["z"]+28.8, 1.8, .3, .3, v["ang"], 2); m.obj("세검정교회_첨탑", [mWhite, mMetal, mR], CL)

# ---------------- 골목: 담장, 축대, 계단길, 전선 ----------------
m = M(); rg = np.random.default_rng(3)
for x0, y0, z0, x1, y1, z1, h, ty in S["alley"]:
    ty = int(ty); L = math.hypot(x1-x0, y1-y0); an = math.atan2(y1-y0, x1-x0); c = ((x0+x1)/2, (y0+y1)/2); zz = (z0+z1)/2; m.box(*c, min(z0, z1)-1, L+.06, .34 if ty != 1 else .5, zz+h-min(z0, z1)+1, an, ty, nb=True)
    if ty != 1: m.box(*c, zz+h, L+.08, .46, .12, an, 2 if ty == 0 and int(x0) % 2 else 3, nb=True)
    elif h < 3.2: m.box(*c, zz+h, L+.04, .05, .9, an, 4)
m.obj("골목_담장", [mBlock, mRub, mBrR, mWSt, mOldD], CS)
m = M()
for P in S["stairs"]:
    for p_, q_ in zip(P, P[1:]):
        L = math.dist(p_[:2], q_[:2]); an = math.atan2(q_[1]-p_[1], q_[0]-p_[0]); c = (p_[:2]+q_[:2])/2; n = max(1, round(L/.4))
        for i in range(n): f = (i+.5)/n; w_ = p_+(q_-p_)*f; zz = max(p_[2]+(q_[2]-p_[2])*k/n for k in (i, i+1)); m.box(w_[0], w_[1], zz-.7, L/n+.02, 1.9, .78, an, 0, nb=True)
        for o in (1,): m.box(c[0]-math.sin(an)*o, c[1]+math.cos(an)*o, max(p_[2], q_[2])+.85, L, .06, .06, an, 1); m.box(c[0]-math.sin(an)*o, c[1]+math.cos(an)*o, min(p_[2], q_[2]), .06, .06, .95+abs(p_[2]-q_[2]), an, 1)
m.obj("골목_계단길", [mDeck, mBlk], CS)
m = M(); P = np.array(S["poles"])
for p_, q_ in zip(P, P[1:]):
    d = math.dist(p_[:2], q_[:2])
    if not 20 < d < 41: continue
    for o, h in ((-.8, 8.2), (0, 8.25), (.8, 8.2), (.5, 7.4), (-.4, 6.6)):
        C = [(p_[0]+(q_[0]-p_[0])*t-math.sin(p_[3])*o, p_[1]+(q_[1]-p_[1])*t+math.cos(p_[3])*o, p_[2]+(q_[2]-p_[2])*t+h-3.2*t*(1-t)) for t in np.linspace(0, 1, 7)]
        for a_, b_ in zip(C, C[1:]): m.face([(a_[0], a_[1], a_[2]-.022), (b_[0], b_[1], b_[2]-.022), (b_[0], b_[1], b_[2]+.022), (a_[0], a_[1], a_[2]+.022)], 0)
m.obj("전선", [mBlk], CS)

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
m = M(); rg = np.random.default_rng(5); x, y, z = PINE; m.cyl(x, y, z-.5, .42, 3.4, 1, 8, .28)      # 천세송: 낮게 퍼진 수관과 받침대
for i in range(26):
    a_, r_ = i*2.4, 7.6*math.sqrt((i+.5)/26); px, py, pz = x+r_*math.cos(a_), y+r_*math.sin(a_), z+4.3-.018*r_*r_+rg.uniform(-.25, .25)
    for f in quads(rg, (px, py, pz), (1.7, 1.7, .5), 230, .2, 1.8): m.face(f, 0)
    if i % 2: L_ = np.linspace(0, 1, 4); Q_ = [(x+(px-x)*k, y+(py-y)*k, z+2.7+(pz-.3-z-2.7)*k) for k in L_]; [m.face([(p[0], p[1], p[2]-.13), (q[0], q[1], q[2]-.13), (q[0], q[1], q[2]+.13), (p[0], p[1], p[2]+.13)], 1) for p, q in zip(Q_, Q_[1:])]
    if i % 4 == 3: m.cyl(px, py, z-.6, .06, pz-z+.4, 2, 6)
m.obj("석파정_천세송", [mLeaf[0], mPBark, mBlk], CL)
T_ = np.r_[S["trees"], np.array(EXTRA, "f4")]; scatter("수목", T_[:, :3], T_[:, 3], T_[:, 4], T_[:, 5], [tree(i) for i in range(6)], CV, .12)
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

cam("cam_08_홍지문", (h_["x"]+34, h_["y"]+42, h_["z"]+13), (h_["x"]+6, h_["y"]+4, h_["z"]+3), 30)
def lcam(n, k, p, t, lens, d=0):      # 랜드마크 좌표계(u,w,기준점 대비 z) 카메라
    v = LM[k]; ca, sa = math.cos(v["ang"]), math.sin(v["ang"]); f = lambda q: (v["x"]+q[0]*ca-q[1]*sa, v["y"]+q[0]*sa+q[1]*ca, v.get("zp", v["z"])+q[2]); cam(n, f(p), f(t), lens)
lcam("cam_06_석파정", "seokpajeong", (-6, -50, 17), (-2, 0, 2.5), 34); lcam("cam_07_환기미술관", "whanki", (-22, 38, 19), (-1, 0, 5), 30); lcam("cam_10_세검정", "segeomjeong", (-9, -14, 2.6), (.5, 0, 1.5), 22)
lcam("cam_11_서울미술관", "seoulmuseum", (-20, 50, 6), (-3, 0, 3), 30); lcam("cam_12_서울미술관_M2", "seokpajeong", (3, -20, 7), (32, 3, 4), 30); lcam("cam_13_무계원", "mugyewon", (4, 31, 11), (0, 3, -.6), 24); lcam("cam_14_석파랑", "seokparang", (8, 34, 10), (-1, -5, 3), 32)
def acam(n, x, y, an, back, eye=2.6, lens=24):      # 골목 보행 시점: 전신주 위치에서 도로 중심으로 옮겨 도로 방향을 봄
    cx, cy = x+math.sin(an)*2.6, y-math.cos(an)*2.6; d = (math.cos(an), math.sin(an)); p = (cx-d[0]*back, cy-d[1]*back); q = (cx+d[0]*18, cy+d[1]*18); cam(n, (*p, zat(*p)+eye), (*q, zat(*q)+3), lens)
acam("cam_15_골목", 29.91, -320.59, .9, 14); acam("cam_16_골목_비탈", -84.71, 691.5, 1.11, 5); cam("cam_17_주택가", (400, -60, 205), (150, -130, 108), 32)
sc.camera = bpy.data.objects["cam_01_전경"]
# 대기 원근(합성 대신 안개 박스)
sc.render.engine = "CYCLES"; sc.cycles.samples = 96; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .03; sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = .25; sc.unit_settings.system = "METRIC"
for m_ in bpy.data.materials: haze(m_)
for i in bpy.data.images:
    if i.filepath: i.pack()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); print("saved", os.path.getsize(OUT)/1e6, "MB; faces", sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"))
