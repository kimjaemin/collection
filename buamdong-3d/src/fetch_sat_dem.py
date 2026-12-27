import rasterio,numpy as np
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_bounds
import pyproj
T=pyproj.Transformer.from_crs(4326,5186,always_xy=True)
x0,y0=T.transform(126.9635,37.5955); print("origin",x0,y0)
H=1400
tr=from_bounds(x0-H,y0-H,x0+H,y0+H,560,560)
o={}
b="https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/52/S/CG/2026/"
for s,n in(("may","5/S2B_52SCG_20260531_0"),("oct","10/S2B_52SCG_20261008_0")):
  for k in("B02","B03","B04","B08"):
    with rasterio.open(b+n+"_L2A/"+k+".tif") as d:
      a=np.zeros((560,560),"f4"); reproject(rasterio.band(d,1),a,dst_transform=tr,dst_crs="EPSG:5186",resampling=Resampling.cubic); o[s+k]=a
import glob,requests,os
os.makedirs("data",exist_ok=True)
for x in(13969,13970,13971):
  for y in(6342,6343): open(f"data/dem_{x}_{y}.tif","wb").write(requests.get(f"https://s3.amazonaws.com/elevation-tiles-prod/geotiff/14/{x}/{y}.tif",timeout=60).content)
Z=np.full((560,560),np.nan,"f4")
for f in glob.glob("data/dem_*.tif"):
  with rasterio.open(f) as d:
    a=np.full((560,560),np.nan,"f4"); reproject(rasterio.band(d,1),a,dst_transform=tr,dst_crs="EPSG:5186",dst_nodata=np.nan,resampling=Resampling.bilinear); Z=np.where(np.isnan(Z),a,Z)
print("dem",np.isnan(Z).sum(),np.nanmin(Z),np.nanmax(Z)); o["dem"]=Z
nd=lambda s:(o[s+"B08"]-o[s+"B04"])/(o[s+"B08"]+o[s+"B04"]+1)
o["ndvi"]=np.maximum(nd("may"),nd("oct")); print(np.percentile(o["ndvi"],[1,10,30,50,70,90]),np.percentile(o["octB04"],[5,50,95]))
np.savez_compressed("data/grids.npz",**o)

