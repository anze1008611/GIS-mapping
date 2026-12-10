"""东江流域地形湿度指数（TWI）—— WhiteboxTools 计算脚本。

用法：
    WBT_DIR=<WhiteboxTools 的 WBT 目录> /usr/bin/python3.12 compute_twi.py

WhiteboxTools 下载：https://www.whiteboxgeo.com/download-whiteboxtools/
（Linux 版解压后 WhiteboxTools_linux_amd64/WBT/ 里有 whitebox_tools 可执行文件）
Python 接口：pip install whitebox

输入：../dongjiang_basin_study_area/data/dem_4547.tif   Copernicus GLO-90 DEM（EPSG:4547，90 m）
      ../dongjiang_stream_network/data/stream_network.gpkg  GRASS 提取的流域边界（图层 basin）
输出（data/，已裁到流域内）：
      twi.tif     地形湿度指数 TWI = ln(a / tanβ)
      sca.tif     单位汇水面积 a（m²/m，D∞ 流向）
      slope.tif   坡度 β（度）
      twi_stats.csv  TWI 统计

步骤：
  1. BreachDepressionsLeastCost  以最小代价开挖的方式消除洼地（比填洼对地形改动小）
  2. DInfFlowAccumulation       D∞ 流向（Tarboton, 1997）计算单位汇水面积 a
  3. Slope                      坡度
  4. WetnessIndex               TWI = ln(a / tanβ)
  5. 用流域边界裁剪；水库库面（HydroLAKES）设为无数据
"""
import csv
import os
import shutil

import numpy as np
import whitebox
from osgeo import gdal

gdal.UseExceptions()
HERE = os.path.dirname(os.path.abspath(__file__))
DEM = os.path.join(HERE, "..", "dongjiang_basin_study_area", "data", "dem_4547.tif")
BASIN = os.path.join(HERE, "..", "dongjiang_stream_network", "data", "stream_network.gpkg")
DATA = os.path.join(HERE, "data")
WORK = os.path.join(DATA, "_work")
os.makedirs(WORK, exist_ok=True)

wbt = whitebox.WhiteboxTools()
wbt.set_whitebox_dir(os.environ["WBT_DIR"])
wbt.set_verbose_mode(False)
print(wbt.version().splitlines()[0])


def w(name):
    return os.path.join(WORK, name)


def run(ret, what):
    assert ret == 0, f"{what} 失败"
    print("完成：", what)


run(wbt.breach_depressions_least_cost(DEM, w("dem_breached.tif"), dist=100, fill=True),
    "BreachDepressionsLeastCost")
run(wbt.d_inf_flow_accumulation(w("dem_breached.tif"), w("sca.tif"), out_type="Specific Contributing Area"),
    "DInfFlowAccumulation")
run(wbt.slope(w("dem_breached.tif"), w("slope.tif"), units="degrees"), "Slope")
run(wbt.wetness_index(w("sca.tif"), w("slope.tif"), w("twi.tif")), "WetnessIndex")

# 裁到流域内（压缩存储）
for name in ("twi", "sca", "slope"):
    gdal.Warp(os.path.join(DATA, f"{name}.tif"), w(f"{name}.tif"), cutlineDSName=BASIN,
              cutlineLayer="basin", cropToCutline=True, dstNodata=-9999,
              creationOptions=["COMPRESS=DEFLATE", "PREDICTOR=3", "TILED=YES"])
    print("裁剪：", name)

# 水库库面在 DEM 中是平的，TWI 没有意义：把 HydroLAKES 水库范围设为无数据
LAKES = os.path.join(HERE, "..", "dongjiang_basin_study_area", "data", "dongjiang.gpkg")
t = gdal.Open(os.path.join(DATA, "twi.tif"), gdal.GA_Update)
gdal.Rasterize(t, LAKES, layers=["lakes"], burnValues=[-9999], allTouched=False)
t = None

ds = gdal.Open(os.path.join(DATA, "twi.tif"))
a = ds.GetRasterBand(1).ReadAsArray()
v = a[(a != -9999) & np.isfinite(a)]
sds = gdal.Open(os.path.join(DATA, "slope.tif"))
nod = sds.GetRasterBand(1).ReadAsArray()
n_basin = int((nod != -9999).sum())  # 流域内栅格数（含水库）
pct = np.percentile(v, [1, 5, 25, 50, 75, 95, 99])
stats = {"cells_basin": n_basin, "cells_twi": int(v.size), "min": float(v.min()), "max": float(v.max()),
         "mean": float(v.mean()), "std": float(v.std()),
         **{f"p{p}": float(x) for p, x in zip((1, 5, 25, 50, 75, 95, 99), pct)}}
with open(os.path.join(DATA, "twi_stats.csv"), "w", newline="", encoding="utf-8-sig") as fh:
    wr = csv.writer(fh)
    wr.writerow(["item", "value"])
    for k, x in stats.items():
        wr.writerow([k, round(x, 3) if isinstance(x, float) else x])
for k, x in stats.items():
    print(f"{k:12s} {x:.3f}" if isinstance(x, float) else f"{k:12s} {x}")

sds = ds = None
shutil.rmtree(WORK)  # 删除未裁剪的中间结果
