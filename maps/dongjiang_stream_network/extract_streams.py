"""东江流域河网提取 —— GRASS GIS 处理脚本。

用法（在 GRASS 会话中运行，<GRASSDB>/<location> 的坐标系为 EPSG:4547）：
    grass -c EPSG:4547 <GRASSDB>/dongjiang -e
    grass <GRASSDB>/dongjiang/PERMANENT --exec /usr/bin/python3.12 extract_streams.py

输入：../dongjiang_basin_study_area/data/dem_4547.tif
      （Copernicus GLO-90 DEM，CGCS2000 / 3 度带高斯-克吕格 114°E，90 m）
输出：data/stream_network.gpkg（图层 streams、basin、outlet）
      shp/dongjiang_streams.shp、shp/dongjiang_basin_grass.shp
      data/stream_stats.csv（各级河流条数、长度）

步骤：
  1. r.in.gdal      导入 DEM
  2. r.watershed    计算汇流累积量（多流向 MFD，内部用 A* 最小代价搜索穿过洼地，不需要先填洼）
  3. r.stream.extract  按集水面积阈值 10 km² 提取河网，同时输出单流向（D8）流向
  4. r.water.outlet 以石龙为出口划定流域范围
  5. 计算 Strahler 河流分级（numpy，沿 D8 流向从源头向下游累加）
  6. 用流域边界裁剪河网，导出 GeoPackage 和 Shapefile
"""
import csv
import os
import subprocess
from collections import defaultdict

import numpy as np
import grass.script as gs
from grass.script import array as garray
from osgeo import ogr

ogr.UseExceptions()
HERE = os.path.dirname(os.path.abspath(__file__))
DEM = os.path.join(HERE, "..", "dongjiang_basin_study_area", "data", "dem_4547.tif")
DATA = os.path.join(HERE, "data")
SHP = os.path.join(HERE, "shp")
GPKG = os.path.join(DATA, "stream_network.gpkg")
CELL = 90.0
THRESHOLD_KM2 = 10
THRESHOLD = round(THRESHOLD_KM2 * 1e6 / CELL ** 2)  # 1 235 个栅格
# 流域出口：石龙（HydroRIVERS 东江干流最下游一段的终点，EPSG:4547）
OUTLET = (485701.2, 2556772.5)
SNAP_M = 3000  # 在出口 3 km 范围内找汇流累积量最大的河道栅格

os.makedirs(DATA, exist_ok=True)
os.makedirs(SHP, exist_ok=True)
gs.run_command("r.in.gdal", input=DEM, output="dem", overwrite=True, flags="o")
gs.run_command("g.region", raster="dem")
reg = gs.region()
print(f"区域：{reg['cols']} × {reg['rows']}，分辨率 {reg['nsres']} m；阈值 {THRESHOLD} 个栅格")

# ---------- 2–3. 汇流累积与河网 ----------
gs.run_command("r.watershed", elevation="dem", accumulation="acc", flags="a",
               memory=4000, overwrite=True)
gs.run_command("r.stream.extract", elevation="dem", accumulation="acc", threshold=THRESHOLD,
               stream_raster="streams", stream_vector="streams_v", direction="fdir",
               memory=4000, overwrite=True)

# ---------- 4. 出口与流域 ----------
acc = np.abs(garray.array("acc"))
stream = garray.array("streams", null=0).astype(np.int64)
n, s, w, e = reg["n"], reg["s"], reg["w"], reg["e"]
r0 = int((n - OUTLET[1]) / CELL)
c0 = int((OUTLET[0] - w) / CELL)
k = int(SNAP_M / CELL)
win = np.where(stream[r0 - k:r0 + k + 1, c0 - k:c0 + k + 1] > 0,
               acc[r0 - k:r0 + k + 1, c0 - k:c0 + k + 1], 0)
dr, dc = np.unravel_index(np.argmax(win), win.shape)
orow, ocol = r0 - k + dr, c0 - k + dc
ox, oy = w + (ocol + 0.5) * CELL, n - (orow + 0.5) * CELL
print(f"出口栅格 ({ox:.0f}, {oy:.0f})，距给定出口 {np.hypot(ox - OUTLET[0], oy - OUTLET[1]):.0f} m，"
      f"多流向汇流面积 {acc[orow, ocol] * CELL ** 2 / 1e6:.0f} km²（平原区分流，流域面积以下面 D8 结果为准）")
gs.run_command("r.water.outlet", input="fdir", output="basin", coordinates=(ox, oy), overwrite=True)
basin = garray.array("basin", null=0) > 0
area_km2 = basin.sum() * CELL ** 2 / 1e6
print(f"GRASS 流域面积 {area_km2:.0f} km²")

# ---------- 5. Strahler 分级 ----------
# GRASS 流向编码：1–8 表示从正东起逆时针每 45°（1=东北，2=北，…，8=东）
fdir = garray.array("fdir", null=0).astype(np.int64)
DR = {1: -1, 2: -1, 3: -1, 4: 0, 5: 1, 6: 1, 7: 1, 8: 0}
DC = {1: 1, 2: 0, 3: -1, 4: -1, 5: -1, 6: 0, 7: 1, 8: 1}
rr, cc = np.nonzero(stream)
ids = stream[rr, cc]
d = fdir[rr, cc]
valid = d > 0
dr_ = np.zeros_like(d)
dc_ = np.zeros_like(d)
for code in range(1, 9):
    m = d == code
    dr_[m], dc_[m] = DR[code], DC[code]
nr, nc = rr + dr_, cc + dc_
inside = valid & (nr >= 0) & (nr < stream.shape[0]) & (nc >= 0) & (nc < stream.shape[1])
down_id = np.zeros_like(ids)
down_id[inside] = stream[nr[inside], nc[inside]]
downstream = {}  # 河段 → 下游河段
for a, b in zip(ids[(down_id != ids) & (down_id > 0)], down_id[(down_id != ids) & (down_id > 0)]):
    downstream[int(a)] = int(b)
upstream = defaultdict(list)
for a, b in downstream.items():
    upstream[b].append(a)
segments = set(int(x) for x in np.unique(ids))
order = {}


def strahler(seg):
    stack = [seg]
    while stack:
        x = stack[-1]
        pending = [u for u in upstream[x] if u not in order]
        if pending:
            stack.extend(pending)
            continue
        stack.pop()
        ups = [order[u] for u in upstream[x]]
        if not ups:
            order[x] = 1
        else:
            m = max(ups)
            order[x] = m + 1 if ups.count(m) >= 2 else m
    return order[seg]


for sgm in segments:
    if sgm not in downstream:  # 从各个出口往上算
        strahler(sgm)
assert len(order) == len(segments)

# 属于本流域的河段：一半以上栅格落在流域内（再用流域边界裁剪几何）
cnt = defaultdict(lambda: [0, 0])
for sid, b in zip(ids, basin[rr, cc]):
    cnt[int(sid)][0] += 1
    cnt[int(sid)][1] += int(b)
keep = {sid for sid, (tot, ib) in cnt.items() if ib * 2 >= tot}

# ---------- 6. 导出 ----------
tmp = os.path.join(DATA, "_grass_tmp.gpkg")
for f in (tmp, GPKG):
    if os.path.exists(f):
        os.remove(f)
gs.run_command("v.out.ogr", input="streams_v", type="line", output=tmp, format="GPKG",
               output_layer="streams", overwrite=True)
gs.run_command("r.to.vect", input="basin", output="basin_v", type="area", overwrite=True)
gs.run_command("v.out.ogr", input="basin_v", type="area", output=tmp, format="GPKG",
               output_layer="basin", flags="u", overwrite=True)

src = ogr.Open(tmp)
out = ogr.GetDriverByName("GPKG").CreateDataSource(GPKG)
srs = src.GetLayer("streams").GetSpatialRef()

bl = out.CreateLayer("basin", srs, ogr.wkbMultiPolygon)
bl.CreateField(ogr.FieldDefn("name", ogr.OFTString))
bl.CreateField(ogr.FieldDefn("area_km2", ogr.OFTReal))
geom = ogr.Geometry(ogr.wkbMultiPolygon)
for f in src.GetLayer("basin"):
    g = f.GetGeometryRef()
    if g.GetArea() > 100 * CELL ** 2:  # 去掉沿流域边界残留的零碎小面
        for i in range(g.GetGeometryCount() if g.GetGeometryType() == ogr.wkbMultiPolygon else 1):
            geom.AddGeometry(g.GetGeometryRef(i) if g.GetGeometryType() == ogr.wkbMultiPolygon else g)
bf = ogr.Feature(bl.GetLayerDefn())
bf["name"] = "东江流域（石龙以上，GRASS 提取）"
bf["area_km2"] = round(geom.GetArea() / 1e6, 1)
bf.SetGeometry(geom)
bl.CreateFeature(bf)

sl = out.CreateLayer("streams", srs, ogr.wkbLineString)
for nm, tp in (("seg_id", ogr.OFTInteger), ("strahler", ogr.OFTInteger),
               ("down_id", ogr.OFTInteger), ("length_km", ogr.OFTReal)):
    sl.CreateField(ogr.FieldDefn(nm, tp))
stats = defaultdict(lambda: [0, 0.0])
total_len = 0.0
for f in src.GetLayer("streams"):
    sid = f.GetFID() if f.GetFieldIndex("cat") < 0 else f["cat"]
    if sid not in keep:
        continue
    g = f.GetGeometryRef().Intersection(geom)  # 裁到流域内（出口处的河段只保留出口以上部分）
    if g is None or g.IsEmpty() or g.Length() == 0:
        continue
    parts = [g] if g.GetGeometryType() in (ogr.wkbLineString, ogr.wkbLineString25D) else \
        [g.GetGeometryRef(i) for i in range(g.GetGeometryCount())]
    for part in [x for x in parts if x.GetGeometryType() in (ogr.wkbLineString, ogr.wkbLineString25D)]:
        nf = ogr.Feature(sl.GetLayerDefn())
        L = part.Length() / 1000
        nf["seg_id"], nf["strahler"] = sid, order[sid]
        nf["down_id"] = downstream.get(sid, 0)
        nf["length_km"] = round(L, 3)
        nf.SetGeometry(ogr.ForceTo(part.Clone(), ogr.wkbLineString))
        sl.CreateFeature(nf)
        stats[order[sid]][1] += L
        total_len += L
    stats[order[sid]][0] += 1

ol = out.CreateLayer("outlet", srs, ogr.wkbPoint)
ol.CreateField(ogr.FieldDefn("name", ogr.OFTString))
of = ogr.Feature(ol.GetLayerDefn())
of["name"] = "石龙（流域出口）"
of.SetGeometry(ogr.CreateGeometryFromWkt(f"POINT ({ox} {oy})"))
ol.CreateFeature(of)
src = out = None
os.remove(tmp)

for lyr, name in (("streams", "dongjiang_streams"), ("basin", "dongjiang_basin_grass")):
    subprocess.run(["ogr2ogr", "-overwrite", "-lco", "ENCODING=UTF-8",
                    os.path.join(SHP, f"{name}.shp"), GPKG, lyr], check=True)

with open(os.path.join(DATA, "stream_stats.csv"), "w", newline="", encoding="utf-8-sig") as fh:
    wr = csv.writer(fh)
    wr.writerow(["strahler", "n_segments", "length_km"])
    for o in sorted(stats):
        wr.writerow([o, stats[o][0], round(stats[o][1], 1)])
    wr.writerow(["合计", sum(v[0] for v in stats.values()), round(total_len, 1)])
print(f"流域面积 {area_km2:.0f} km²，河网总长 {total_len:.0f} km，"
      f"河网密度 {total_len / area_km2:.3f} km/km²")
for o in sorted(stats):
    print(f"  {o} 级：{stats[o][0]} 段，{stats[o][1]:.0f} km")
