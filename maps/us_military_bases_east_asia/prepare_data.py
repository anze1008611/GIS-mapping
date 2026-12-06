"""美军在东亚及西太平洋地区的军事基地分布图 —— 数据预处理。

用法：
    /usr/bin/python3.12 prepare_data.py <Natural Earth 目录>

Natural Earth 目录内需有（下载地址见 README.md）：
    ne_10m_admin_0_countries_chn.shp   国家边界（中国视角版本）

读入 data/ 下的：
    us_bases.csv                 美军基地名录（名称、军种、坐标及坐标来源）
    china_baseline_points.csv    我国领海基线基点（由 parse_baselines.py 生成）
    boundaries_datav/100000_full.json   阿里云 DataV 全国边界（取其中的九段线）

输出：
    data/us_bases_east_asia.gpkg   底图和专题图层（CGCS2000 地理坐标，EPSG:4490）
    shp/us_bases_east_asia.shp     美军基地点（作业提交用，含到领海基线的最短距离）
    shp/china_baselines.shp        领海基线
    shp/shortest_lines.shp         基地到最近基线点的最短距离连线
    data/us_bases_distance.csv     距离计算结果表
"""
import csv
import json
import os
import sys

from osgeo import ogr, osr
from pyproj import Geod

ogr.UseExceptions()
NE = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
SHP = os.path.join(HERE, "shp")
GPKG = os.path.join(DATA, "us_bases_east_asia.gpkg")
BBOX = (90, -15, 160, 55)  # 底图裁剪范围（经纬度）
GEOD = Geod(ellps="GRS80")  # CGCS2000 椭球与 GRS80 几乎相同（扁率差 < 1e-10）

SRS = osr.SpatialReference()
SRS.ImportFromEPSG(4490)
SRS.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)

os.makedirs(SHP, exist_ok=True)
if os.path.exists(GPKG):
    os.remove(GPKG)
gpkg = ogr.GetDriverByName("GPKG").CreateDataSource(GPKG)


def layer(ds, name, gtype, fields, **opts):
    lyr = ds.CreateLayer(name, SRS, gtype, [f"{k}={v}" for k, v in opts.items()])
    for fname, ftype, *w in fields:
        fd = ogr.FieldDefn(fname, ftype)
        if w:
            fd.SetWidth(w[0])
        elif ftype == ogr.OFTReal:  # 经纬度保留 6 位小数，距离保留 1 位
            fd.SetWidth(12)
            fd.SetPrecision(6 if fname in ("lon", "lat") else 1)
        lyr.CreateField(fd)
    return lyr


def add(lyr, geom, **attrs):
    f = ogr.Feature(lyr.GetLayerDefn())
    for k, v in attrs.items():
        f[k] = v
    f.SetGeometry(geom)
    lyr.CreateFeature(f)


def shp_ds(name):
    path = os.path.join(SHP, f"{name}.shp")
    drv = ogr.GetDriverByName("ESRI Shapefile")
    if os.path.exists(path):
        drv.DeleteDataSource(path)
    return drv.CreateDataSource(path)


# ---------- 1. 领海基线 ----------
groups = {}
with open(os.path.join(DATA, "china_baseline_points.csv"), encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        g = groups.setdefault(r["group"], {"source": r["source"], "closed": r["closed"] == "1", "pts": []})
        g["pts"].append((float(r["lon"]), float(r["lat"]), r["name"]))

BL_FIELDS = [("group", ogr.OFTString, 80), ("source", ogr.OFTString, 40), ("n_points", ogr.OFTInteger)]
bl_g = layer(gpkg, "baselines", ogr.wkbLineString, BL_FIELDS)
bl_ds = shp_ds("china_baselines")
bl_s = layer(bl_ds, "china_baselines", ogr.wkbLineString, BL_FIELDS, ENCODING="UTF-8")
segments = []  # (group, (lon1, lat1), (lon2, lat2))
for name, g in groups.items():
    pts = g["pts"] + ([g["pts"][0]] if g["closed"] else [])
    line = ogr.Geometry(ogr.wkbLineString)
    for x, y, _ in pts:
        line.AddPoint_2D(x, y)
    for lyr in (bl_g, bl_s):
        add(lyr, line, group=name, source=g["source"], n_points=len(g["pts"]))
    for a, b in zip(pts[:-1], pts[1:]):
        segments.append((name, a[:2], b[:2]))
bl_ds = None
print(f"领海基线：{len(groups)} 段，{len(segments)} 条直线段")


# ---------- 2. 基地到领海基线的最短距离（椭球面测地线） ----------
def densify(a, b, step_m=500):
    """沿测地线在两基点之间每 500 m 取一个点（领海基线为基点间的直线段）。"""
    _, _, d = GEOD.inv(a[0], a[1], b[0], b[1])
    n = max(int(d // step_m), 0)
    return [a] + (GEOD.npts(a[0], a[1], b[0], b[1], n) if n else []) + [b]


dense = []  # (lon, lat, group)
for grp, a, b in segments:
    dense += [(x, y, grp) for x, y in densify(a, b)]
lons = [p[0] for p in dense]
lats = [p[1] for p in dense]


def nearest(lon, lat, only_prc):
    best = None
    pts = [(i, p) for i, p in enumerate(dense)
           if not only_prc or groups[p[2]]["source"].startswith("中华人民共和国")]
    idx = [i for i, _ in pts]
    _, _, dist = GEOD.inv([lon] * len(idx), [lat] * len(idx), [lons[i] for i in idx], [lats[i] for i in idx])
    k = min(range(len(idx)), key=lambda j: dist[j])
    best = dense[idx[k]]
    return dist[k] / 1000, best


bases = list(csv.DictReader(open(os.path.join(DATA, "us_bases.csv"), encoding="utf-8")))
B_FIELDS = [("id", ogr.OFTInteger), ("name_cn", ogr.OFTString, 40), ("name_en", ogr.OFTString, 60),
            ("country", ogr.OFTString, 20), ("service", ogr.OFTString, 10),
            ("category", ogr.OFTString, 30), ("role", ogr.OFTString, 120),
            ("lon", ogr.OFTReal), ("lat", ogr.OFTReal),
            ("dist_km", ogr.OFTReal), ("dist_nmi", ogr.OFTReal), ("near_bl", ogr.OFTString, 80),
            ("dist_prc", ogr.OFTReal), ("coord_src", ogr.OFTString, 80)]
b_g = layer(gpkg, "bases", ogr.wkbPoint, B_FIELDS)
b_ds = shp_ds("us_bases_east_asia")
b_s = layer(b_ds, "us_bases_east_asia", ogr.wkbPoint, B_FIELDS, ENCODING="UTF-8")
L_FIELDS = [("id", ogr.OFTInteger), ("name_cn", ogr.OFTString, 40), ("dist_km", ogr.OFTReal)]
l_g = layer(gpkg, "shortest_lines", ogr.wkbLineString, L_FIELDS)
l_ds = shp_ds("shortest_lines")
l_s = layer(l_ds, "shortest_lines", ogr.wkbLineString, L_FIELDS, ENCODING="UTF-8")
rows = []
for b in bases:
    lon, lat = float(b["lon"]), float(b["lat"])
    d_all, near = nearest(lon, lat, False)
    d_prc, _ = nearest(lon, lat, True)
    pt = ogr.Geometry(ogr.wkbPoint)
    pt.AddPoint_2D(lon, lat)
    attrs = dict(id=int(b["id"]), name_cn=b["name_cn"], name_en=b["name_en"], country=b["country"],
                 service=b["service"], category=b["category"], role=b["role"], lon=lon, lat=lat,
                 dist_km=round(d_all, 1), dist_nmi=round(d_all / 1.852, 1), near_bl=near[2],
                 dist_prc=round(d_prc, 1), coord_src=b["coord_src"])
    for lyr in (b_g, b_s):
        add(lyr, pt, **attrs)
    # 最短距离连线：画成测地线（每 20 km 一点）
    line = ogr.Geometry(ogr.wkbLineString)
    for x, y in densify((lon, lat), near[:2], 20000):
        line.AddPoint_2D(x, y)
    for lyr in (l_g, l_s):
        add(lyr, line, id=attrs["id"], name_cn=attrs["name_cn"], dist_km=attrs["dist_km"])
    rows.append(attrs)
    print(f"{attrs['id']:>2} {attrs['name_cn']}: {attrs['dist_km']:.1f} km（{attrs['dist_nmi']:.1f} 海里），"
          f"最近基线 {near[2]}；仅计我国政府已声明基线 {attrs['dist_prc']:.1f} km")
b_ds = l_ds = None
with open(os.path.join(DATA, "us_bases_distance.csv"), "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=[f[0] for f in B_FIELDS])
    w.writeheader()
    w.writerows(rows)

# ---------- 3. 底图：国家边界（Natural Earth 中国视角版）与九段线 ----------
src = ogr.Open(os.path.join(NE, "ne_10m_admin_0_countries_chn.shp"))
sl = src.GetLayer(0)
sl.SetSpatialFilterRect(*BBOX)
c_g = layer(gpkg, "countries", ogr.wkbMultiPolygon,
            [("name_zh", ogr.OFTString, 40), ("adm0_a3", ogr.OFTString, 3)])
bbox_geom = ogr.CreateGeometryFromWkt(
    "POLYGON(({0} {1},{2} {1},{2} {3},{0} {3},{0} {1}))".format(*BBOX))
for f in sl:
    g = f.GetGeometryRef().Intersection(bbox_geom)
    if g is None or g.IsEmpty():
        continue
    add(c_g, ogr.ForceToMultiPolygon(g), name_zh=f["NAME_ZH"], adm0_a3=f["ADM0_A3"])

with open(os.path.join(DATA, "boundaries_datav", "100000_full.json"), encoding="utf-8") as fh:
    jd = [ft for ft in json.load(fh)["features"] if str(ft["properties"].get("adcode")).endswith("_JD")]
assert len(jd) == 1, "DataV 数据中应有一条九段线要素"
n_g = layer(gpkg, "nine_dash_line", ogr.wkbMultiLineString, [("name", ogr.OFTString, 20)])
jg = ogr.CreateGeometryFromJson(json.dumps(jd[0]["geometry"]))
if jg.GetGeometryType() in (ogr.wkbMultiPolygon, ogr.wkbPolygon):
    jg = jg.Boundary()
add(n_g, ogr.ForceToMultiLineString(jg), name="九段线")
gpkg = None
print("完成。")
