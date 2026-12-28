import sys,re,io,json,requests,pyarrow.parquet as pq,pyarrow.compute as pc,shapely
from concurrent.futures import ThreadPoolExecutor as T
W,S,E,N=126.944,37.582,126.982,37.612
H="https://overturemaps-us-west-2.s3.amazonaws.com/"; R="release/2026-12-16.0/"
ses=requests.Session(); ses.mount("https://",requests.adapters.HTTPAdapter(pool_maxsize=64,max_retries=4))
class F(io.RawIOBase):
    def __init__(s,k,n): s.k,s.n,s.p=k,n,0
    def seekable(s):return True
    def readable(s):return True
    def tell(s):return s.p
    def seek(s,o,w=0): s.p=[o,s.p+o,s.n+o][w]; return s.p
    def read(s,n=-1):
        if n<0:n=s.n-s.p
        if n==0:return b""
        r=ses.get(H+s.k,headers={"Range":f"bytes={s.p}-{s.p+n-1}"},timeout=60); r.raise_for_status(); s.p+=len(r.content); return r.content
def ls(p):
    tok=None;o=[]
    while 1:
        q={"list-type":2,"prefix":p}
        if tok:q["continuation-token"]=tok
        x=ses.get(H,params=q,timeout=60).text
        o+=[(a,int(b)) for a,b in re.findall(r"<Key>([^<]+)</Key>.*?<Size>(\d+)</Size>",x)]
        m=re.search(r"<NextContinuationToken>([^<]+)",x)
        if not m:return o
        tok=m[1]
def hit(f):
    k,n=f; pf=pq.ParquetFile(F(k,n)); md=pf.metadata; ix={md.row_group(0).column(i).path_in_schema:i for i in range(md.num_columns)}
    g=[]
    for r in range(md.num_row_groups):
        s=lambda c:md.row_group(r).column(ix["bbox."+c]).statistics
        if s("xmin").min<=E and s("xmax").max>=W and s("ymin").min<=N and s("ymax").max>=S:g.append(r)
    def rd(r):
        t=pq.ParquetFile(F(k,n),metadata=md).read_row_group(r); b=pc.struct_field
        c=t["bbox"]; m=pc.and_(pc.and_(pc.less_equal(b(c,"xmin"),E),pc.greater_equal(b(c,"xmax"),W)),pc.and_(pc.less_equal(b(c,"ymin"),N),pc.greater_equal(b(c,"ymax"),S)))
        return t.filter(m).to_pylist()
    return [x for r in g for x in rd(r)]
th,ty=sys.argv[1].split("/")
fs=ls(f"{R}theme={th}/type={ty}/")
with T(48) as ex: rows=[x for l in ex.map(hit,fs) for x in l]
fe=[]
for x in rows:
    g=shapely.from_wkb(x.pop("geometry")); x.pop("bbox",None)
    if th=="divisions" and x.get("subtype") in("country","region"):continue
    fe.append({"type":"Feature","geometry":shapely.geometry.mapping(g),"properties":x})
json.dump({"type":"FeatureCollection","features":fe},open(f"data/{ty}.geojson","w"),default=str,ensure_ascii=False)
print(ty,len(fs),len(fe),flush=True)
