import requests,math,rasterio,numpy as np,glob
from concurrent.futures import ThreadPoolExecutor as T
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_bounds
import os;os.makedirs('data/far',exist_ok=True)
def g(a):
  x,y=a;open(f"data/far/{x}_{y}.tif","wb").write(requests.get(f"https://s3.amazonaws.com/elevation-tiles-prod/geotiff/12/{x}/{y}.tif",timeout=60).content)
n=4096;f=lambda la,lo:((lo+180)/360*n,(1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*n)
a=f(37.655,126.89);b=f(37.535,127.04)
with T(8) as e:list(e.map(g,[(x,y) for x in range(int(a[0]),int(b[0])+1) for y in range(int(a[1]),int(b[1])+1)]))
x0,y0=196776.586,555104.098;H=6000
tr=from_bounds(x0-H,y0-H,x0+H,y0+H,600,600);Z=np.full((600,600),np.nan,"f4")
for t in glob.glob("data/far/*.tif"):
  with rasterio.open(t) as d:
    q=np.full((600,600),np.nan,"f4");reproject(rasterio.band(d,1),q,dst_transform=tr,dst_crs="EPSG:5186",dst_nodata=np.nan,resampling=Resampling.bilinear);Z=np.where(np.isnan(Z),q,Z)
tr=from_bounds(x0-H,y0-H,x0+H,y0+H,1200,1200);C=np.zeros((3,1200,1200),"u1")
with rasterio.open("https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/52/S/CG/2026/10/S2B_52SCG_20261008_0_L2A/TCI.tif") as d:
  for i in(1,2,3):reproject(rasterio.band(d,i),C[i-1],dst_transform=tr,dst_crs="EPSG:5186",resampling=Resampling.cubic)
print(np.isnan(Z).sum(),np.nanmax(Z),C.mean());np.savez_compressed("data/far.npz",dem=Z,rgb=C.transpose(1,2,0))
