"""부암동 GIS 데이터 -> Blender 입력(scene.pkl, ground.jpg, far.jpg). 사용: prep.py <data_dir> <out_dir>"""
import sys, json, math, pickle, warnings
import numpy as np, pyproj, shapely, shapely.geometry as G
from shapely.ops import substring, unary_union
from scipy import ndimage as nd
from PIL import Image, ImageDraw, ImageFilter
warnings.filterwarnings("ignore")
D, O = sys.argv[1], sys.argv[2]
X0, Y0, H = 196776.5862, 555104.0978, 1400
rng = np.random.default_rng(613)
T = pyproj.Transformer.from_crs(4326, 5186, always_xy=True)
def ll(lon, lat):
    x, y = T.transform(lon, lat); return x-X0, y-Y0
def geo(g): return shapely.transform(g, lambda a: np.c_[T.transform(a[:,0], a[:,1])]-[X0, Y0])
def load(t):
    return [(geo(G.shape(f["geometry"])), f["properties"]) for f in json.load(open(f"{D}/{t}.geojson"))["features"]]
name = lambda p: (p.get("names") or {}).get("primary") or ""
BOX = G.box(-H, -H, H, H)
polys = lambda g: [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 1]
lines = lambda g: [q for q in getattr(g, "geoms", [g]) if q.geom_type == "LineString" and q.length > .5]

gr = np.load(f"{D}/grids.npz")
# ---------- 지형 ----------
N = 801; step = 2*H/(N-1)
src = nd.gaussian_filter(gr["dem"][::-1], 2.6)           # row0 = 남쪽
ax = np.linspace(-H, H, N)
def grid(a, x, y, order=1): return nd.map_coordinates(a, [(np.asarray(y)+H)/5-.5, (np.asarray(x)+H)/5-.5], order=order, mode="nearest")
gx, gy = np.meshgrid(ax, ax)
Z = grid(src, gx, gy, 3).astype("f8")
def zat(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); sh = x.shape; x, y = np.atleast_1d(x), np.atleast_1d(y)
    return nd.map_coordinates(Z, [(np.asarray(y, float)+H)/step, (np.asarray(x, float)+H)/step], order=1, mode="nearest").reshape(sh)

# ---------- 도로 ----------
WD = dict(trunk=11, primary=10.5, secondary=9, tertiary=8, residential=4.6, unclassified=5, service=3.6, living_street=4, pedestrian=4, track=3, footway=2, path=1.6, steps=2.2, cycleway=2)
roads, decks = [], []
for g, p in load("segment"):
    c = p.get("class")
    if c not in WD or g.geom_type != "LineString": continue
    cut, br = [], []
    for f in p.get("road_flags") or []:
        b = f.get("between") or [0, 1]
        if "is_tunnel" in f["values"]: cut.append(b)
        if "is_bridge" in f["values"]: br.append(b)
    L = g.length
    keep = [(0, 1)]
    for a, b in cut+br:
        keep = [k for s, e in keep for k in ((s, min(e, a)), (max(s, b), e)) if k[1]-k[0] > 1e-4]
    for s, e in keep:
        for q in lines(substring(g, s*L, e*L).intersection(BOX)): roads.append((q, c, name(p)))
    if c in ("trunk", "primary", "tertiary"):
        for s, e in br:
            for q in lines(substring(g, s*L, e*L).intersection(BOX)): decks.append((q, c, name(p)))
drive = [r for r in roads if r[1] not in ("footway", "path", "steps", "pedestrian", "cycleway")]
# 도로 종단을 매끄럽게 만들어 지형에 새김
num = np.zeros_like(Z); den = np.zeros_like(Z)
for q, c, _ in drive:
    s = np.arange(0, q.length, 1.5); pt = shapely.get_coordinates(shapely.line_interpolate_point(q, s))
    z = nd.gaussian_filter1d(zat(pt[:,0], pt[:,1]), 14, mode="nearest"); w = WD[c]/2+1.5; r = int(w/step)+2
    ci = np.round((pt+H)/step).astype(int)
    for di in range(-r, r+1):
        for dj in range(-r, r+1):
            i, j = ci[:,1]+di, ci[:,0]+dj; ok = (i>=0)&(i<N)&(j>=0)&(j<N)
            d = np.hypot(j*step-H-pt[:,0], i*step-H-pt[:,1]); k = np.clip(1-(d-w)/4, 0, 1)*ok
            m = k > 0; np.add.at(num, (i[m], j[m]), (k*z)[m]); np.add.at(den, (i[m], j[m]), k[m])
cov = np.clip(den/2, 0, 1); Z = Z*(1-cov)+np.where(den > 0, num/np.maximum(den, 1e-6), 0)*cov

# ---------- 토지 분류 ----------
ndvi = grid(gr["ndvi"][::-1], gx, gy); red = gr["octB04"][::-1]; blu = gr["octB02"][::-1]; nir = gr["octB08"][::-1]
def raster(gs, n=2800, val=1):      # 1 m 격자 (row0=북)
    im = Image.new("L", (n, n)); d = ImageDraw.Draw(im); k = n/(2*H)
    for g in gs:
        for q in polys(g): d.polygon([((x+H)*k, (H-y)*k) for x, y, *_ in q.exterior.coords], fill=val)
    return np.array(im)[::-1]
B = load("building"); parts = load("building_part"); land = load("land"); use = load("land_use"); wat = load("water"); inf = load("infrastructure")
bnd = max((g for g, p in load("division_area") if name(p) == "부암동"), key=lambda g: g.area)
rockp = raster([g for g, p in land if p.get("subtype") == "rock"])
rm = nd.gaussian_filter(rockp[::1].astype("f4"), 2)
e1 = np.linspace(-H+.5, H-.5, 2800); ex, ey = np.meshgrid(e1, e1)
ndv1 = grid(gr["ndvi"][::-1], ex, ey); slope = np.hypot(*np.gradient(Z, step)); sl1 = nd.zoom(slope, 2800/N, order=1)
built = nd.gaussian_filter((ndv1 < .42).astype("f4"), 6)
urban1 = nd.gaussian_filter((ndv1 < .5).astype("f4"), 14) > .33
nat = (ndv1 < .72) & ~urban1 & (nd.zoom(Z, 2800/N, order=1) > 110)
rock1 = np.clip(rm + nd.gaussian_filter(nat.astype("f4"), 3)*np.clip((sl1-.12)*3, 0, .8), 0, 1)
road1 = raster([q.buffer(WD[c]/2+.6) for q, c, _ in roads]) ; bigroad = raster([q.buffer(WD[c]/2+2) for q, c, _ in drive])
river = [g for g, p in wat if g.geom_type in ("Polygon", "MultiPolygon")]
stream = [(g, p.get("subtype")) for g, p in wat if g.geom_type == "LineString" and g.intersects(BOX)]
river += [g.buffer(4.5) for g, s in stream if s == "river"]; brook = [g.buffer(1) for g, s in stream if s == "stream"]
riv = unary_union([g.buffer(0) for g in river]).intersection(BOX)
water1 = raster(polys(riv)); 
pitch = [g for g, p in use if p.get("class") in ("pitch", "playground", "recreation_ground")]
opens = pitch + [g for g, p in inf if p.get("class") == "parking"]
# 하천 바닥 낮추기
dw = nd.distance_transform_edt(raster(polys(riv.buffer(1.5))) == 0)
cut = np.clip(1-nd.zoom(dw, N/2800, order=1)/2.5, 0, 1); Z -= 4.2*cut*(cov < .4)
# 바위 질감 변위
def noise(s, o=5, seed=0):
    r = np.random.default_rng(seed); a = 0
    for k in range(o): a = a+_oct(r, s/2**k)/2**k
    return a
def _oct(r, s):
    n = int(2*H/s)+4; q = r.standard_normal((n, n)).astype("f4"); u = np.linspace(1, n-2, N); a, b = np.meshgrid(u, u, indexing="ij")
    return nd.map_coordinates(q, [a, b], order=3)
rockN = nd.zoom(rock1, N/2800, order=1); free = np.clip(1-cov*2, 0, 1)*(1-np.clip(nd.zoom(built, N/2800, order=1)*2, 0, 1))
Z += rockN*free*(np.abs(noise(45, 4, 1))*-2.6+2.2) + free*(1-rockN)*noise(30, 3, 2)*.35

# ---------- 랜드마크 ----------
LM = {}
def lm(k, lon, lat, clear, **kw): x, y = ll(lon, lat); LM[k] = dict(x=x, y=y, clear=clear, **kw)
gate = next(g for g, p in B if name(p) == "창의문"); hj = next(g for g, p in B if name(p).startswith("홍지문"))
def mrr(g):
    c = np.array(g.minimum_rotated_rectangle.exterior.coords)[:4]; a, b = c[1]-c[0], c[2]-c[1]
    if np.hypot(*a) < np.hypot(*b): a, b = b, a
    return c.mean(0), np.hypot(*a), np.hypot(*b), math.atan2(a[1], a[0])
for k, g in (("changuimun", gate), ("hongjimun", hj)):
    c, L, W, an = mrr(g); LM[k] = dict(x=c[0], y=c[1], L=L, W=W, ang=an, clear=11)
lm("seoulmuseum", 126.96318, 37.59500, 0); lm("seokpajeong", 126.96245, 37.59478, 34); lm("whanki", 126.9661, 37.59412, 24)
lm("mugyewon", 126.9636, 37.59189, 20); lm("seokparang", 126.95877, 37.59935, 23); lm("espresso", 126.96593, 37.59266, 9)
lm("baeksasil", 126.96641, 37.60015, 12); lm("gyobu1", 126.95914, 37.60001, 0); lm("yundongju", 126.96711, 37.59212, 0); lm("library", 126.96591, 37.59038, 0)
lm("segeomjeong", 126.9606, 37.6012, 8)
def near(x, y, cls=None):
    P = G.Point(x, y); q = min((r for r in drive if (cls is None or r[1] in cls)), key=lambda r: r[0].distance(P)); s = q[0].project(P)
    a, b = q[0].interpolate(max(0, s-4)), q[0].interpolate(min(q[0].length, s+4)); return q[0].distance(P), math.atan2(b.y-a.y, b.x-a.x), q[0].interpolate(s)
d, an, p = near(LM["seoulmuseum"]["x"], LM["seoulmuseum"]["y"], ("primary",)); nrm = np.array([LM["seoulmuseum"]["x"]-p.x, LM["seoulmuseum"]["y"]-p.y]); nrm = np.array([-math.sin(an), math.cos(an)])*np.sign(-math.sin(an)*(LM["seokpajeong"]["x"]-p.x)+math.cos(an)*(LM["seokpajeong"]["y"]-p.y))
LM["seoulmuseum"].update(x=p.x+nrm[0]*24, y=p.y+nrm[1]*24, ang=an, clear=29)
# 세검정: 가장 가까운 하천변
# 주소 세검정로 244: 도로명주소는 20 m마다 번호가 2씩 늘므로 우체국(258번)에서 서남쪽으로 약 140 m
po = G.Point(*ll(126.9613, 37.60136)); rd = unary_union([r[0] for r in roads if r[2] == "세검정로"]).intersection(po.buffer(145).boundary); P = min(rd.geoms if hasattr(rd, "geoms") else [rd], key=lambda q: q.x+q.y); print("세검정 추정", round(P.x), round(P.y))
e = riv.boundary.interpolate(riv.boundary.project(P)); d_ = math.hypot(P.x-e.x, P.y-e.y); LM["segeomjeong"].update(x=e.x+(P.x-e.x)/d_*3.5, y=e.y+(P.y-e.y)/d_*3.5)      # 도로 쪽 물가 암반
a_ = LM["seoulmuseum"]["ang"]; q = LM["seokpajeong"]      # 석파정 정면(-w)이 서울미술관을 향하도록
LM["seokpajeong"]["ang"] = a_ if -math.sin(a_)*(LM["seoulmuseum"]["x"]-q["x"])+math.cos(a_)*(LM["seoulmuseum"]["y"]-q["y"]) < 0 else a_+math.pi
for k in LM: LM[k].setdefault("ang", near(LM[k]["x"], LM[k]["y"])[1])
for g, p in B:
    if name(p) == "윤동주문학관": LM["yundongju"]["poly"] = 1
    if name(p) == "청운문학도서관": c, L, W, a = mrr(g); LM["library"].update(x=c[0], y=c[1], L=L, W=W, ang=a, clear=max(L, W)/2+2)

# 대지 고르기: 사진에서 확인한 마당/단 차이를 지형에 반영 (u0,u1,w0,w1,기준점 대비 높이)
PADS = [("mugyewon", -16, 16, -15, 4, .4), ("mugyewon", -16, 16, 8, 14, -1.9), ("seokpajeong", -21, 21, -15, 8, 0), ("seokpajeong", -13, 9, 12, 19, 3.6),
    ("whanki", -17, 20, -9, 17, 0), ("seokparang", -17, 15, -3, 9, 0), ("seokparang", -15, 14, -19, -10, 5.4)]
Zp = Z.copy(); PADP = []
for k, u0, u1, w0, w1, dz in PADS:
    q = LM[k]; ca, sa = math.cos(q["ang"]), math.sin(q["ang"]); u, w = (gx-q["x"])*ca+(gy-q["y"])*sa, -(gx-q["x"])*sa+(gy-q["y"])*ca
    d = np.hypot(np.maximum(np.maximum(u0-u, u-u1), 0), np.maximum(np.maximum(w0-w, w-w1), 0)); f = np.clip(1-d/3.6, 0, 1); f = f*(1-np.clip(cov*2, 0, 1)*(d > 0)); q.setdefault("zp", float(zat(q["x"], q["y"]))); Zp = Zp*(1-f)+(q["zp"]+dz)*f
    PADP.append((k, G.Polygon([(q["x"]+a*ca-b*sa, q["y"]+a*sa+b*ca) for a, b in ((u0, w0), (u1, w0), (u1, w1), (u0, w1))])))
Z = Zp

# ---------- 건물 ----------
sat = lambda a, x, y: grid(a, [x], [y])[0]
def style(area, x, y, real):
    r = float(sat(red, x, y)/max(sat(blu, x, y), 1)); br = float(sat(red, x, y)); u = rng.random()
    if area > 230 and r > 1.62: roof = "gable_red"
    elif area < 190 and r > 1.55 and u < .6: roof = "hip_red"
    elif area < 170 and u < .22: roof = "hip_dark"
    elif u < .52: roof = "green"
    elif br > 1500 or u < .72: roof = "white"
    elif u < .84: roof = "grey"
    elif area < 200 and u < .96: roof = "mono"          # 외쪽지붕 신축 단독주택(백석동길 사례)
    else: roof = "terrace"
    wall = rng.choice(["brick", "brick2", "beige", "white", "granite", "grey", "stucco", "greybrick", "darkbrick"], p=[.25, .12, .14, .13, .10, .06, .07, .08, .05])
    if roof == "mono": wall = rng.choice(["greybrick", "white", "darkbrick"], p=[.6, .25, .15])
    return roof, wall
bl = []; occ = np.maximum(np.maximum(bigroad, water1), raster([g.buffer(1) for g in opens]))
occ = occ.copy()
for v in LM.values():
    if v["clear"]: occ |= raster([G.Point(v["x"], v["y"]).buffer(v["clear"])])
walls_all = [g for g, p in inf if p.get("class") == "city_wall" and g.geom_type in ("LineString", "MultiLineString")]
occ |= raster([g.buffer(7) for g in walls_all]); occ |= (rockp > 0).astype("u1")
SKIP = ("창의문", "홍지문 및 탕춘대성", "청운문학도서관")
for g, p in B:
    if not BOX.contains(g) or name(p) in SKIP: continue
    c = g.centroid
    if any(v["clear"] and math.hypot(v["x"]-c.x, v["y"]-c.y) < v["clear"] for v in LM.values()): continue
    for q in polys(g.simplify(.5)):
        q = shapely.geometry.polygon.orient(q); a = q.area
        if a < 14: continue
        fl = p.get("num_floors"); h = p.get("height")
        if h: h = float(h)
        else:
            if not fl: fl = 1 if a < 45 else int(rng.choice([2, 3], p=[.6, .4])) if a < 110 else int(rng.choice([2, 3, 4], p=[.3, .45, .25])) if a < 260 else int(rng.choice([3, 4, 5], p=[.3, .4, .3]))
            if a < 260 and bnd.contains(c): fl = min(fl, 3) if rng.random() < .85 else fl      # 사진 속 부암동 주택은 대부분 2~3층
            h = fl*3.1
        roof, wall = style(a, c.x, c.y, 1)
        if name(p) == "윤동주문학관": roof, wall, h = "white", "white", 4.2
        if fl and fl > 7: roof, wall = "grey", "white"
        rr = q.minimum_rotated_rectangle
        if roof in ("hip_red", "hip_dark", "gable_red", "mono") and a/rr.area < .8: roof = "green" if roof[0] in "hm" else "red_flat"
        bl.append(dict(poly=[tuple(t[:2]) for t in q.exterior.coords[:-1]], h=h, roof=roof, wall=wall, real=1, name=name(p), inb=bnd.contains(c)))
nreal = len(bl)
occ = np.maximum(occ, raster([G.Polygon(b["poly"]).buffer(1.6) for b in bl]))
# 위성영상 시가지 화소 중 윤곽 데이터가 없는 곳 -> 추정 건물
res = [r for r in drive if r[1] in ("residential", "service", "primary", "tertiary", "unclassified", "living_street")]
tree = shapely.STRtree([r[0] for r in res])
cand = np.argwhere((built > .42) & (occ == 0) & (sl1 < .75)); rng.shuffle(cand)
for i, j in cand[:140000]:
    if occ[i, j]: continue
    x, y = j-H+.5, i-H+.5; P = G.Point(x, y); k = tree.nearest(P); ln = res[k][0]; dist = ln.distance(P)
    if dist > 60: continue
    s = ln.project(P); a, b = ln.interpolate(max(0, s-5)), ln.interpolate(min(ln.length, s+5)); an = math.atan2(b.y-a.y, b.x-a.x)+rng.normal(0, .04)
    w, l = rng.uniform(8, 11.5), rng.uniform(9, 15); ca, sa = math.cos(an), math.sin(an)
    u, v = np.meshgrid(np.linspace(-l/2-.8, l/2+.8, 12), np.linspace(-w/2-.8, w/2+.8, 10)); px, py = x+u*ca-v*sa, y+u*sa+v*ca
    ii, jj = np.floor(py+H).astype(int), np.floor(px+H).astype(int)
    if ii.min() < 8 or jj.min() < 8 or ii.max() > 2791 or jj.max() > 2791 or occ[ii, jj].any() or ndv1[ii, jj].mean() > .5: continue
    occ[ii, jj] = 1
    c = [(x+u*ca-v*sa, y+u*sa+v*ca) for u, v in ((-l/2, -w/2), (l/2, -w/2), (l/2, w/2), (-l/2, w/2))]
    if rng.random() < .22:   # L자형 평면
        t = rng.uniform(.35, .5); c = [(x+u*ca-v*sa, y+u*sa+v*ca) for u, v in ((-l/2, -w/2), (l/2, -w/2), (l/2, w/2-w*t), (l*.1, w/2-w*t), (l*.1, w/2), (-l/2, w/2))]
    roof, wall = style(w*l, x, y, 0); fl = int(rng.choice([2, 3, 4], p=[.6, .36, .04] if bnd.contains(P) else [.45, .4, .15]))
    if len(c) > 4 and roof[:3] in ("hip", "gab", "mon"): roof = "green"
    bl.append(dict(poly=c, h=fl*3.1, roof=roof, wall=wall, real=0, name="", inb=bnd.contains(P)))
for b in bl:
    c = np.array(b["poly"]); z = zat(np.r_[c[:,0], c[:,0].mean()], np.r_[c[:,1], c[:,1].mean()]); b["z0"] = float(.55*z.max()+.45*z.mean()); b["zmin"] = float(z.min()-1.5)
print("건물: 실측", nreal, "추정", len(bl)-nreal, "| 부암동 내 실측", sum(b["inb"] and b["real"] for b in bl), "추정", sum(b["inb"] and not b["real"] for b in bl))

# ---------- 나무 ----------
s = 6.2; n = int(2*H/s); u = (np.arange(n)+.5)*s-H; tx, ty = np.meshgrid(u, u); tx = (tx+rng.uniform(-2.9, 2.9, tx.shape)).ravel(); ty = (ty+rng.uniform(-2.9, 2.9, ty.shape)).ravel()
ok = (np.abs(tx) < H-3) & (np.abs(ty) < H-3); tx, ty = tx[ok], ty[ok]
ii, jj = (ty+H).astype(int), (tx+H).astype(int)
block = nd.binary_dilation((occ > 0) & (rockp == 0), iterations=2) | (road1 > 0)
rk = rock1[ii, jj]; v = ndv1[ii, jj]
p = np.clip((v-.45)/.2, 0, 1)*(1-np.clip(rk*1.25, 0, .97)); ub = urban1[ii, jj]; p = np.where(ub, np.maximum(p, .30+.4*np.clip(v-.25, 0, 1)), p)
free_ = np.ones(len(tx), bool)      # 한옥 마당은 비우고 담장 밖은 나무 허용
for k_, (l_, w_) in dict(seokpajeong=(23.5, 20.5), mugyewon=(16.5, 15), whanki=(21, 18), seokparang=(18, 20)).items():
    q = LM[k_]; a_ = q["ang"]; dx, dy = tx-q["x"], ty-q["y"]; inn = (np.abs(dx*math.cos(a_)+dy*math.sin(a_)) < l_) & (np.abs(-dx*math.sin(a_)+dy*math.cos(a_)) < w_); near_ = np.hypot(dx, dy) < q["clear"]+2
    block[ii[near_ & ~inn], jj[near_ & ~inn]] = 0; p = np.where(near_ & ~inn, .7, p); free_ &= ~inn
q = LM["seokpajeong"]; dx, dy = tx-q["x"], ty-q["y"]; u_, w_ = dx*math.cos(q["ang"])+dy*math.sin(q["ang"]), -dx*math.sin(q["ang"])+dy*math.cos(q["ang"]); free_ &= ~((u_ > 22) & (u_ < 41) & (abs(w_) < 14))      # 신관 M2 자리
q = LM["mugyewon"]; dx, dy = tx-q["x"], ty-q["y"]; u_, w_ = dx*math.cos(q["ang"])+dy*math.sin(q["ang"]), -dx*math.sin(q["ang"])+dy*math.cos(q["ang"]); free_ &= ~((abs(u_) < 19) & (w_ > 0) & (w_ < 36))      # 무계원 앞길
p *= free_; keep = (rng.random(len(tx)) < p) & ~block[ii, jj]
tx, ty = tx[keep], ty[keep]; tz = zat(tx, ty); cl = nd.map_coordinates(noise(120, 2, 9), [(ty+H)/step, (tx+H)/step], order=1)
pine = rng.random(len(tx)) < np.clip(.25+.35*cl+rk[keep]*.9+(tz-150)/500, .05, .85)
kind = np.where(pine, rng.integers(0, 2, len(tx)), rng.integers(2, 6, len(tx)))
scale = rng.lognormal(0, .2, len(tx))*np.where(ub[keep], rng.uniform(.28, .75, keep.sum()), 1)*np.where(rk[keep] > .3, .65, 1)
trees = np.c_[tx, ty, tz-.2, scale, rng.uniform(0, 6.28, len(tx)), kind]
q = LM["seokpajeong"]; x_, y_ = q["x"]-20*math.cos(q["ang"])-3*math.sin(q["ang"]), q["y"]-20*math.sin(q["ang"])+3*math.cos(q["ang"]); trees = np.r_[trees, [[x_, y_, float(zat(x_, y_)), 1.35, 0, 0]]]   # 사랑채 옆 노송; print("나무", len(trees))

# ---------- 지면 텍스처 ----------
M = 7000; k = M/(2*H); yy = np.linspace(H, -H, M); xx = np.linspace(-H, H, M)
def up(a, o=1):  # a: 1m row0=남
    return np.array(Image.fromarray(a[::-1].astype("f4")).resize((M, M), Image.BILINEAR))
def nz(s, seed, o=4):
    r = np.random.default_rng(seed); a = np.zeros((M, M), "f4")
    for q in range(o):
        n = max(4, int(2*H/s*2**q)); a += np.array(Image.fromarray(r.standard_normal((n, n)).astype("f4")).resize((M, M), Image.BICUBIC))/2**q
    return a
n1 = nz(24, 1); n2 = nz(3, 2, 3)
C = lambda *c: np.array(c, "f4")
img = np.empty((M, M, 3), "f4"); img[:] = C(70, 72, 42); img += (n1*5+n2*5)[..., None]*C(1, .95, .6)
ur = np.clip(up(nd.gaussian_filter((ndv1 < .5).astype("f4"), 4))*1.6-.2, 0, 1)[..., None]
img = img*(1-ur)+(C(122, 119, 110)+(n1*4+n2*5)[..., None])*ur
rk_ = np.clip(up(rock1)*1.5+n2*.10+n1*.05-.12, 0, 1)[..., None]
img = img*(1-rk_)+(C(162, 148, 130)+(n1*7+n2*9)[..., None])*rk_
del n1; im = Image.fromarray(np.clip(img, 0, 255).astype("u1")); del img
d = ImageDraw.Draw(im); f = lambda c: [((x+H)*k, (H-y)*k) for x, y, *_ in c]
def poly(g, col):
    for q in polys(g): d.polygon(f(q.exterior.coords), fill=col)
for g in pitch: poly(g, (176, 142, 104))
for k_, g in PADP: poly(g, dict(mugyewon=(192, 172, 142), seokpajeong=(198, 180, 150), whanki=(150, 142, 128), seokparang=(112, 110, 106))[k_])
for g, p in inf:
    if p.get("class") == "parking": poly(g, (92, 92, 92))
for g in brook: poly(g, (74, 84, 74))
order = ["path", "footway", "track", "steps", "cycleway", "pedestrian", "service", "living_street", "unclassified", "residential", "secondary", "tertiary", "primary", "trunk"]
COL = dict(path=(150, 128, 98), footway=(165, 155, 140), track=(150, 130, 100), steps=(176, 168, 154), pedestrian=(168, 158, 146), service=(128, 126, 122), residential=(118, 117, 114), tertiary=(74, 75, 78), secondary=(74, 75, 78), primary=(66, 67, 70), trunk=(66, 67, 70))
for ps in (0, 1, 2):
    for c in order:
        for q, cc, _ in roads:
            if cc != c: continue
            big = c in ("primary", "tertiary", "secondary", "trunk")
            if ps == 0: 
                if big: poly(q.buffer(WD[c]/2+2.2, cap_style=2), (166, 158, 148))
                elif c in ("residential", "service"): poly(q.buffer(WD[c]/2+.35), (150, 147, 140))
            elif ps == 1: poly(q.buffer(WD[c]/2), COL.get(c, (118, 117, 114)))
            elif big:
                e = q.buffer(WD[c]/2-.45, cap_style=2)
                for r in polys(e): d.line(f(r.exterior.coords), fill=(196, 194, 188), width=1)
                if c == "tertiary": d.line(f(q.coords), fill=(214, 168, 52), width=1)
                elif c == "primary":
                    for s in np.arange(0, q.length-3, 8): d.line(f(substring(q, s, s+3).coords), fill=(210, 208, 204), width=1)
a = np.asarray(im).astype("f4")+(n2*3.5)[..., None]; Image.fromarray(np.clip(a, 0, 255).astype("u1")).save(f"{O}/ground.jpg", quality=88)
del a, im, n2
# 원경
fr = np.load(f"{D}/far.npz"); c = fr["rgb"].astype("f4"); Image.fromarray(np.clip(c*1.05+4, 0, 255).astype("u1")).resize((2400, 2400), 3).save(f"{O}/far.jpg", quality=90)

# ---------- 선형 요소 ----------
def dens(g, st):
    s = np.linspace(0, g.length, max(2, int(g.length/st)+1)); return shapely.get_coordinates(shapely.line_interpolate_point(g, s))
W = []
for g in walls_all:
    for q in lines(g.intersection(BOX)): c = dens(q, 3.0); W.append(np.c_[c, zat(c[:,0], c[:,1])])
DK = []
for q, c, nme in decks:
    p = dens(q, 5); z = nd.gaussian_filter1d(zat(p[:,0], p[:,1]), 5, mode="nearest")
    lift = 13 if c == "trunk" else .9; DK.append(dict(p=np.c_[p, z+lift], w=WD[c], cls=c, ground=zat(p[:,0], p[:,1])))
cars = []
for q, c, _ in roads:
    if c in ("primary", "tertiary"):
        for s in np.arange(rng.uniform(5, 30), q.length-5, 34 if c == "primary" else 85):
            s += rng.uniform(-8, 8); a, b = q.interpolate(max(0, s)), q.interpolate(max(0, s)+2); an = math.atan2(b.y-a.y, b.x-a.x); o = rng.choice([-1, 1])*WD[c]*.24
            x, y = a.x-math.sin(an)*o, a.y+math.cos(an)*o; cars.append((x, y, float(zat(x, y)), an, int(rng.integers(6))))
polesL = []
for q, c, _ in roads:
    if c == "residential":
        for s in np.arange(10, q.length, 38):
            a, b = q.interpolate(s), q.interpolate(s+1); an = math.atan2(b.y-a.y, b.x-a.x); x, y = a.x-math.sin(an)*2.8, a.y+math.cos(an)*2.8; any(math.hypot(x-v["x"], y-v["y"]) < v["clear"]+9 for v in LM.values() if v["clear"]) or polesL.append((x, y, float(zat(x, y)), an))
# 골목 담장·축대: 주택가 도로 양옆, 건물·교차로는 비움. 종류 0 시멘트블록 1 막돌축대 2 벽돌 3 화강석
AW = []; HEDGE = []; nearb = bnd.buffer(120); bldT = shapely.STRtree([G.Polygon(b["poly"]) for b in bl]); bldG = bldT.geometries; dT = shapely.STRtree([r[0] for r in drive])
lmk = [G.Point(v["x"], v["y"]).buffer(v["clear"]) for v in LM.values() if v["clear"]]
for q, c, _ in roads:
    if c not in ("residential", "service", "unclassified", "living_street") or q.length < 12: continue
    for sd in (-1, 1):
        s = rng.uniform(1, 5)
        while s < q.length-4:
            run = rng.uniform(7, 17); ty, hh = int(rng.choice(4, p=[.38, .27, .23, .12])), rng.uniform(1.5, 2.3); on = rng.random() < .8; e = min(s+run, q.length-1); n = max(1, round((e-s)/2.4))
            for i in range(n):
                P = []
                for t in (s+(e-s)*i/n, s+(e-s)*(i+1)/n):
                    a, b = q.interpolate(max(0, t-1)), q.interpolate(min(q.length, t+1)); L_ = math.hypot(b.x-a.x, b.y-a.y) or 1; o = sd*(WD[c]/2+.55); m_ = q.interpolate(t); nx, ny = -(b.y-a.y)/L_, (b.x-a.x)/L_; P.append((m_.x+nx*o, m_.y+ny*o, nx*sd, ny*sd))
                ln = G.LineString([p_[:2] for p_ in P]); mx, my = ln.centroid.x, ln.centroid.y
                if not on or abs(mx) > H-12 or abs(my) > H-12 or ln.length > 4 or not urban1[int(my+H), int(mx+H)] or not nearb.contains(G.Point(mx, my)): continue
                if any(ln.distance(drive[k][0]) < WD[drive[k][1]]/2+.3 for k in dT.query(ln.buffer(8)) if drive[k][0] is not q) or q.distance(ln) < WD[c]/2+.2: continue
                if len(bldT.query(ln.buffer(.3), predicate="intersects")) or any(z_.intersects(ln) for z_ in lmk): continue
                z0, z1 = zat([P[0][0], P[1][0]], [P[0][1], P[1][1]]); up = max(0., float(zat(mx+P[0][2]*3, my+P[0][3]*3))-min(z0, z1)); AW.append((P[0][0], P[0][1], z0, P[1][0], P[1][1], z1, min(max(hh, up+.9), 4.8), ty))
                if rng.random() < .4: HEDGE.append((mx+P[0][2]*1.1, my+P[0][3]*1.1, float(min(z0, z1))+up*.7, rng.uniform(.26, .42), rng.uniform(0, 6.28), int(rng.integers(2, 6))))
            s = e+(rng.uniform(2.4, 4) if rng.random() < .5 else .1)
stairs = []
for q, c, _ in roads:
    if c == "steps" and q.length > 3: d_ = dens(q, .8); stairs.append(np.c_[d_, nd.gaussian_filter1d(zat(d_[:,0], d_[:,1]), 1.5, mode="nearest")])
print("담장 조각", len(AW), "생울타리", len(HEDGE), "계단길", len(stairs)); trees = np.r_[trees, np.array(HEDGE)]
bc = dens(bnd.exterior, 6); 
wsurf = []
for q in polys(riv.intersection(BOX)): wsurf.append(q)
wp = []
for q in wsurf:
    for t in shapely.constrained_delaunay_triangles(q.segmentize(6)).geoms: c = np.array(t.exterior.coords)[:3]; wp.append(c)
wp = np.array(wp).reshape(-1, 3, 2); low = nd.minimum_filter(Z, 5); lowS = nd.gaussian_filter(low, 3)
wz = nd.map_coordinates(lowS, [(wp[..., 1]+H)/step, (wp[..., 0]+H)/step], order=1)+1.0
for v in LM.values(): v["z"] = float(zat(v["x"], v["y"]))
zf = fr["dem"][::-1]
pickle.dump(dict(H=H, N=N, Z=Z.astype("f4"), rock=rockN.astype("f4"), LM=LM, bld=bl, trees=trees.astype("f4"), walls=W, decks=DK, cars=cars, poles=polesL, alley=np.array(AW), stairs=stairs,
    boundary=np.c_[bc, zat(bc[:,0], bc[:,1])], water=np.concatenate([wp, wz[..., None]], -1), far=zf.astype("f4"), riv=[np.array(q.exterior.coords) for q in wsurf]), open(f"{O}/scene.pkl", "wb"))
print({k: (round(v["x"]), round(v["y"]), round(v["z"])) for k, v in LM.items()}, "walls", [len(w) for w in W], "decks", len(DK), "cars", len(cars), "poles", len(polesL))
