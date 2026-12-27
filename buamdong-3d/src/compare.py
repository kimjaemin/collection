"""Sentinel-2 위성영상(좌)과 모델 수직 렌더(우)를 같은 범위로 비교. 사용: compare.py <data_dir> <수직.jpg> <out.jpg>"""
import sys, numpy as np
from PIL import Image
g = np.load(sys.argv[1]+"/grids.npz"); a = np.stack([g["octB0"+b] for b in "432"], -1)
n = 1100; a = Image.fromarray((np.clip((a-150)/2300, 0, 1)**.6*255).astype("u1")).resize((n, n), 3); b = Image.open(sys.argv[2]).resize((n, n), 1)
im = Image.new("RGB", (2*n+20, n), "white"); im.paste(a, (0, 0)); im.paste(b, (n+20, 0)); im.save(sys.argv[3], quality=92)
