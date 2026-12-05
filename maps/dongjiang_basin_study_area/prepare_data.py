"""东江流域研究区概况图 —— 数据预处理（GDAL/OGR，不依赖 QGIS）。

用法：
    /usr/bin/python3.12 prepare_data.py <原始数据目录>

原始数据目录结构（下载地址见 README.md）：
    hybas_as_lev12_v1c.shp            HydroBASINS v1c 亚洲 12 级子流域
    HydroRIVERS_v10_as.shp            HydroRIVERS v1.0 亚洲河网
    HydroLAKES_polys_v10.shp          HydroLAKES v1.0 湖泊/水库面
    dem/*.tif                         Copernicus GLO-90 DEM 分幅（N22–N25，E113–E116）

行政区划边界直接读取仓库内的 data/boundaries_datav/（阿里云 DataV.GeoAtlas）。

输出到 data/：
    dongjiang.gpkg      basin / rivers / river_names / lakes / counties / seats / provinces
    dem_4547.tif        流域范围 DEM（EPSG:4547，90 m，流域外为 NoData）
    hillshade_4547.tif  全图幅晕渲（EPSG:4547，90 m）
"""
import glob
import json
import os
import sys

from osgeo import gdal, ogr, osr

gdal.UseExceptions()
ogr.UseExceptions()

RAW = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
GPKG = os.path.join(DATA, "dongjiang.gpkg")

# 流域出口：HydroBASINS 12 级子流域 4120979930，包含石龙镇东江干流
# （HydroRIVERS 河段 41073451，上游集水面积 28 533 km²）。
OUTLET_BASIN = 4120979930
EPSG = 4547  # CGCS2000 / 3-degree Gauss-Kruger CM 114E
BBOX = (112.5, 21.5, 117.5, 26.5)  # 裁剪范围（经纬度）

WGS84 = osr.SpatialReference()
WGS84.ImportFromEPSG(4326)
WGS84.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
PRJ = osr.SpatialReference()
PRJ.ImportFromEPSG(EPSG)
PRJ.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
TO_PRJ = osr.CoordinateTransformation(WGS84, PRJ)


def find(pattern):
    hits = glob.glob(os.path.join(RAW, "**", pattern), recursive=True)
    assert hits, pattern
    return hits[0]


def open_clip(path):
    ds = ogr.Open(path)
    lyr = ds.GetLayer(0)
    lyr.SetSpatialFilterRect(*BBOX)
    return ds, lyr


out_ds = ogr.GetDriverByName("GPKG").CreateDataSource(GPKG) if not os.path.exists(GPKG) else None
if out_ds is None:
    os.remove(GPKG)
    out_ds = ogr.GetDriverByName("GPKG").CreateDataSource(GPKG)


def new_layer(name, gtype, fields):
    lyr = out_ds.CreateLayer(name, PRJ, gtype)
    for fname, ftype in fields:
        lyr.CreateField(ogr.FieldDefn(fname, ftype))
    return lyr


def add(lyr, geom_wgs, **attrs):
    g = geom_wgs.Clone()
    g.Transform(TO_PRJ)
    f = ogr.Feature(lyr.GetLayerDefn())
    for k, v in attrs.items():
        f[k] = v
    f.SetGeometry(g)
    lyr.CreateFeature(f)


# ---------- 1. 流域边界：从出口子流域向上游追踪 ----------
hb_ds, hb = open_clip(find("hybas_as_lev12_v1c.shp"))
ups, geoms, areas = {}, {}, {}
for f in hb:
    ups.setdefault(f["NEXT_DOWN"], []).append(f["HYBAS_ID"])
    geoms[f["HYBAS_ID"]] = f.GetGeometryRef().Clone()
    areas[f["HYBAS_ID"]] = f["SUB_AREA"]
sel, stack = set(), [OUTLET_BASIN]
while stack:
    b = stack.pop()
    sel.add(b)
    stack += ups.get(b, [])
basin = None
for b in sel:
    g = geoms[b].Buffer(0)
    basin = g if basin is None else basin.Union(g)
assert basin.GetGeometryType() == ogr.wkbPolygon, "流域应为单个多边形"
basin_area = sum(areas[b] for b in sel)
print(f"流域：{len(sel)} 个 12 级子流域，面积 {basin_area:.0f} km²")
lyr = new_layer("basin", ogr.wkbMultiPolygon, [("name", ogr.OFTString), ("area_km2", ogr.OFTReal)])
add(lyr, ogr.ForceToMultiPolygon(basin), name="东江流域（石龙以上）", area_km2=round(basin_area))

# ---------- 2. 河网 ----------
hr_ds, hr = open_clip(find("HydroRIVERS_v10_as.shp"))
hr.SetSpatialFilter(basin)
R = {}
for f in hr:
    g = f.GetGeometryRef()
    if not basin.Contains(g.Centroid()):
        continue
    R[f["HYRIV_ID"]] = dict(nd=f["NEXT_DOWN"], up=f["UPLAND_SKM"], geom=g.Clone())
ups_r = {}
for k, v in R.items():
    ups_r.setdefault(v["nd"], []).append(k)

lyr = new_layer("rivers", ogr.wkbLineString,
                [("hyriv_id", ogr.OFTInteger64), ("upland_km2", ogr.OFTReal), ("cls", ogr.OFTInteger)])
for k, v in R.items():
    if v["up"] < 100:  # 只画集水面积 ≥ 100 km² 的河段
        continue
    cls = 3 if v["up"] >= 5000 else 2 if v["up"] >= 1000 else 1
    add(lyr, v["geom"], hyriv_id=k, upland_km2=v["up"], cls=cls)


def main_path(start):
    """从某河段沿集水面积最大的上游支路追溯到源头。"""
    path, c = [start], start
    while c in ups_r:
        c = max(ups_r[c], key=lambda x: R[x]["up"])
        path.append(c)
    return path


def merged(path):
    """把一串河段（下游→上游）拼成一条从源头到汇口的折线，方便沿河标注。"""
    line = ogr.Geometry(ogr.wkbLineString)
    for k in reversed(path):  # 每个河段的点序为上游→下游
        g = R[k]["geom"]
        for j in range(g.GetPointCount()):
            x, y = g.GetPoint_2D(j)
            if line.GetPointCount() and (x, y) == line.GetPoint_2D(line.GetPointCount() - 1):
                continue
            line.AddPoint_2D(x, y)
    return ogr.ForceToMultiLineString(line)


outlet = max(R, key=lambda k: R[k]["up"])
stem = main_path(outlet)
stem_set = set(stem)
# 干流上汇入的支流：按汇口位置（经纬度）对应名称，见 README
TRIBS = {
    "西枝江": (114.42, 23.10), "公庄河": (114.50, 23.33), "秋香江": (114.64, 23.42),
    "新丰江": (114.70, 23.74), "浰江": (115.18, 24.26), "定南水": (115.39, 24.45),
}
named = {}
for k in stem:
    for t in ups_r.get(k, []):
        if t in stem_set or R[t]["up"] < 1000:
            continue
        x, y = R[t]["geom"].GetPoint(R[t]["geom"].GetPointCount() - 1)[:2]
        name = min(TRIBS, key=lambda n: (TRIBS[n][0] - x) ** 2 + (TRIBS[n][1] - y) ** 2)
        assert abs(TRIBS[name][0] - x) < 0.05 and abs(TRIBS[name][1] - y) < 0.05, (t, x, y)
        named[name] = (main_path(t), R[t]["up"])
assert set(named) == set(TRIBS), named.keys()
# 干流在定南水汇口（合河坝）以上称寻乌水
dn_conf = R[named["定南水"][0][0]]["nd"]
i = stem.index(dn_conf)
lyr = new_layer("river_names", ogr.wkbMultiLineString,
                [("name", ogr.OFTString), ("upland_km2", ogr.OFTReal)])
add(lyr, merged(stem[:i + 1]), name="东江", upland_km2=R[outlet]["up"])
add(lyr, merged(stem[i + 1:]), name="寻乌水", upland_km2=R[stem[i + 1]]["up"])
for name, (path, up) in named.items():
    add(lyr, merged(path), name=name, upland_km2=up)
    print(f"  {name}: 集水面积 {up:.0f} km²")

# ---------- 3. 水库/湖泊 ----------
LAKE_NAMES = {1491: "新丰江水库", 15513: "枫树坝水库", 15550: "白盆珠水库"}
hl_ds, hl = open_clip(find("HydroLAKES_polys_v10.shp"))
hl.SetSpatialFilter(basin)
lyr = new_layer("lakes", ogr.wkbMultiPolygon,
                [("hylak_id", ogr.OFTInteger), ("name", ogr.OFTString), ("area_km2", ogr.OFTReal)])
found = set()
for f in hl:
    g = f.GetGeometryRef()
    if f["Lake_area"] < 0.5 or not basin.Intersects(g):
        continue
    nm = LAKE_NAMES.get(f["Hylak_id"], "")
    found.add(f["Hylak_id"])
    add(lyr, ogr.ForceToMultiPolygon(g), hylak_id=f["Hylak_id"], name=nm, area_km2=f["Lake_area"])
assert set(LAKE_NAMES) <= found

# ---------- 4. 行政区划 ----------
def datav(adcode):
    with open(os.path.join(DATA, "boundaries_datav", f"{adcode}_full.json"), encoding="utf-8") as fh:
        return json.load(fh)["features"]


def jgeom(feat):
    return ogr.CreateGeometryFromJson(json.dumps(feat["geometry"]))


# 省界（用于主图和区位插图）
lyr = new_layer("provinces", ogr.wkbMultiPolygon, [("adcode", ogr.OFTInteger), ("name", ogr.OFTString)])
for ft in datav(100000):
    p = ft["properties"]
    if p.get("adcode") in (None, "100000_JD") or not isinstance(p["adcode"], int):
        continue
    add(lyr, ogr.ForceToMultiPolygon(jgeom(ft)), adcode=p["adcode"], name=p["name"])

# 县级区划：流域涉及的地级市 + 周边地级市（作为底图）
CITY_FILES = [441600, 441300, 440300, 440100, 441400, 440200, 441800, 441500, 360700]
lyr_c = new_layer("counties", ogr.wkbMultiPolygon,
                  [("adcode", ogr.OFTInteger), ("name", ogr.OFTString), ("in_basin", ogr.OFTInteger),
                   ("share", ogr.OFTReal)])
lyr_s = new_layer("seats", ogr.wkbPoint,
                  [("adcode", ogr.OFTInteger), ("name", ogr.OFTString), ("level", ogr.OFTInteger)])
feats = [ft for c in CITY_FILES for ft in datav(c)]
# 东莞市不设县，直接用广东省分市边界
feats += [ft for ft in datav(440000) if ft["properties"]["adcode"] == 441900]
basin_eq = basin.Clone()
basin_eq.Transform(TO_PRJ)
CITY_SEATS = {"河源市": "源城区", "惠州市": "惠城区", "东莞市": "东莞市"}
for ft in feats:
    p = ft["properties"]
    g = jgeom(ft)
    gp = g.Clone()
    gp.Transform(TO_PRJ)
    share = gp.Intersection(basin_eq).GetArea() / gp.GetArea() if gp.Intersects(basin_eq) else 0.0
    inb = 1 if share >= 0.10 else 0  # 至少 10% 面积在流域内才算“流域涉及”
    add(lyr_c, ogr.ForceToMultiPolygon(g), adcode=p["adcode"], name=p["name"], in_basin=inb,
        share=round(share, 3))
    if inb:
        pt = ogr.Geometry(ogr.wkbPoint)
        pt.AddPoint_2D(*p["center"])
        level = 2 if p["name"] in CITY_SEATS.values() else 1
        add(lyr_s, pt, adcode=p["adcode"], name=p["name"], level=level)
        print(f"  涉及县区 {p['name']}: 流域内面积占比 {share:.0%}")
out_ds = None

# ---------- 5. DEM 与晕渲 ----------
vrt = os.path.join(DATA, "_dem.vrt")
gdal.BuildVRT(vrt, sorted(glob.glob(os.path.join(RAW, "dem", "*.tif"))))
env = basin_eq.GetEnvelope()  # xmin, xmax, ymin, ymax
padx, pady = 90000, 40000  # 东西方向多留一些，保证晕渲铺满横向主图
bounds = (env[0] - padx, env[2] - pady, env[1] + padx, env[3] + pady)
full = os.path.join(DATA, "_dem_full.tif")
gdal.Warp(full, vrt, dstSRS=f"EPSG:{EPSG}", outputBounds=bounds, xRes=90, yRes=90,
          resampleAlg="bilinear", outputType=gdal.GDT_Float32)
gdal.DEMProcessing(os.path.join(DATA, "hillshade_4547.tif"), full, "hillshade",
                   multiDirectional=True, zFactor=1.5, computeEdges=True,
                   creationOptions=["COMPRESS=DEFLATE"])
gdal.Warp(os.path.join(DATA, "dem_4547.tif"), full, cutlineDSName=GPKG, cutlineLayer="basin",
          dstNodata=-9999, outputType=gdal.GDT_Int16,
          creationOptions=["COMPRESS=DEFLATE", "PREDICTOR=2"])
for tmp in (vrt, full):
    os.remove(tmp)
dem_ds = gdal.Open(os.path.join(DATA, "dem_4547.tif"))
st = dem_ds.GetRasterBand(1).ComputeStatistics(False)
print(f"流域高程：{st[0]:.0f} – {st[1]:.0f} m，均值 {st[2]:.0f} m")
