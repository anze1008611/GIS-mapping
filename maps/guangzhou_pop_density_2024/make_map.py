"""广州市各区常住人口密度分级图（2024 年）—— PyQGIS 无界面出图脚本。

用法（需 QGIS 3.34+ 的 Python）：
    QT_QPA_PLATFORM=offscreen python3 make_map.py <边界数据目录>

边界数据目录内需有阿里云 DataV GeoAtlas 下载的：
    440100_full.json  广州市分区边界
    440000_full.json  广东省分市边界（用于周边城市底图）
"""
import csv
import os
import sys


from qgis.core import (
    Qgis, QgsApplication, QgsCoordinateReferenceSystem, QgsCoordinateTransform,
    QgsFeature, QgsField, QgsFillSymbol, QgsLayoutExporter, QgsLayoutItemLabel,
    QgsLayoutItemLegend, QgsLayoutItemMap, QgsLayoutItemPicture,
    QgsLayoutItemScaleBar, QgsLayoutMeasurement, QgsLayoutPoint, QgsLayoutSize,
    QgsLegendStyle, QgsPalLayerSettings, QgsPrintLayout, QgsProject,
    QgsRendererRange, QgsGraduatedSymbolRenderer, QgsSingleSymbolRenderer,
    QgsTextBufferSettings, QgsTextFormat, QgsUnitTypes, QgsVectorFileWriter,
    QgsVectorLayer, QgsVectorLayerSimpleLabeling, QgsLineSymbol, QgsLayoutItemPage,
    QgsLayerTreeLayer, QgsProperty, QgsLegendRenderer, QgsSimpleLineCallout,
    QgsCallout,
)
from qgis.PyQt.QtCore import QRectF, QVariant, Qt
from qgis.PyQt.QtGui import QColor, QFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1]
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "output")
GPKG = os.path.join(DATA, "guangzhou_pop_density_2024.gpkg")
FONT = "Noto Sans CJK SC"

# 分级断点（人/km²）：人工取整断点，便于阅读和不同年份对比
CLASSES = [
    (0, 1000, "< 1 000", "#ffffb2"),
    (1000, 3000, "1 000 – 3 000", "#fecc5c"),
    (3000, 10000, "3 000 – 10 000", "#fd8d3c"),
    (10000, 20000, "10 000 – 20 000", "#f03b20"),
    (20000, 40000, "≥ 20 000", "#bd0026"),
]

QgsApplication.setPrefixPath("/usr", True)
app = QgsApplication([], False)
app.initQgis()
CRS = QgsCoordinateReferenceSystem("EPSG:4547")  # CGCS2000 / 3-degree GK CM 114E
assert CRS.isValid() and CRS.mapUnits() == QgsUnitTypes.DistanceMeters, CRS.description()
project = QgsProject.instance()
project.setCrs(CRS)
project.setTitle("广州市各区常住人口密度（2024年）")


def text_format(size, color="#000000", bold=False, buffer=False):
    f = QFont(FONT)
    f.setBold(bold)
    tf = QgsTextFormat()
    tf.setFont(f)
    tf.setSize(size)
    tf.setColor(QColor(color))
    if buffer:
        b = QgsTextBufferSettings()
        b.setEnabled(True)
        b.setSize(0.6)
        b.setColor(QColor(255, 255, 255, 220))
        tf.setBuffer(b)
    return tf


def write_layer(src_path, name, keep, overwrite):
    """GeoJSON -> 重投影到 EPSG:4547，写入 GeoPackage 图层，返回新图层。"""
    src = QgsVectorLayer(src_path, name, "ogr")
    assert src.isValid(), src_path
    mem = QgsVectorLayer(f"MultiPolygon?crs={CRS.authid()}", name, "memory")
    fields = [QgsField("adcode", QVariant.Int), QgsField("name", QVariant.String)]
    extra = keep(None)
    fields += extra
    mem.dataProvider().addAttributes(fields)
    mem.updateFields()
    xf = QgsCoordinateTransform(src.crs(), CRS, project)
    feats = []
    for f in src.getFeatures():
        vals = keep(f)
        if vals is False:
            continue
        g = f.geometry()
        g.transform(xf)
        nf = QgsFeature(mem.fields())
        nf.setGeometry(g)
        nf.setAttributes([int(f["adcode"]), f["name"]] + vals)
        feats.append(nf)
    mem.dataProvider().addFeatures(feats)
    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName = "GPKG"
    opts.layerName = name
    opts.fileEncoding = "UTF-8"
    opts.actionOnExistingFile = (QgsVectorFileWriter.CreateOrOverwriteFile if overwrite
                                 else QgsVectorFileWriter.CreateOrOverwriteLayer)
    err = QgsVectorFileWriter.writeAsVectorFormatV3(mem, GPKG, project.transformContext(), opts)
    assert err[0] == QgsVectorFileWriter.NoError, err
    lyr = QgsVectorLayer(f"{GPKG}|layername={name}", name, "ogr")
    assert lyr.isValid()
    return lyr


# ---------- 数据 ----------
stats = {}
with open(os.path.join(DATA, "gz_district_pop_2024.csv"), encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        stats[int(r["adcode"])] = r


def keep_district(f):
    if f is None:
        return [QgsField("area_km2", QVariant.Double), QgsField("pop_10k", QVariant.Double),
                QgsField("density", QVariant.Int)]
    r = stats[int(f["adcode"])]
    assert r["name"] == f["name"], (r["name"], f["name"])
    return [float(r["area_km2"]), float(r["pop_resident_10k"]), int(r["density_per_km2"])]


def keep_neighbor(f):
    if f is None:
        return []
    return False if int(f["adcode"]) == 440100 else []


districts = write_layer(os.path.join(SRC, "440100_full.json"), "districts", keep_district, True)
neighbors = write_layer(os.path.join(SRC, "440000_full.json"), "neighbors", keep_neighbor, False)
assert districts.featureCount() == 11

# ---------- 样式 ----------
neighbors.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple(
    {"color": "#f2f2f2", "outline_color": "#bdbdbd", "outline_width": "0.2"})))
nl = QgsPalLayerSettings()
nl.fieldName = "name"
nl.setFormat(text_format(8, "#8c8c8c"))
nl.placement = Qgis.LabelPlacement.OverPoint if hasattr(Qgis, "LabelPlacement") else QgsPalLayerSettings.OverPoint
nl.centroidInside = True
neighbors.setLabeling(QgsVectorLayerSimpleLabeling(nl))
neighbors.setLabelsEnabled(True)

ranges = []
for lo, hi, label, color in CLASSES:
    sym = QgsFillSymbol.createSimple(
        {"color": color, "outline_color": "#ffffff", "outline_width": "0.35"})
    ranges.append(QgsRendererRange(lo, hi, sym, label))
rend = QgsGraduatedSymbolRenderer("density", ranges)
districts.setRenderer(rend)

dl = QgsPalLayerSettings()
dl.fieldName = "name"
dl.setFormat(text_format(9, "#1a1a1a", buffer=True))
dl.centroidInside = True
dl.placement = QgsPalLayerSettings.OverPoint
# 中心城区几个小区：手动偏移，避免压盖（单位 mm，可在 QGIS 中再调）
offsets = {"越秀区": (-10, -9), "荔湾区": (-9, 2), "海珠区": (2, 1), "天河区": (3, -2)}
xexpr = "CASE " + " ".join(f"WHEN \"name\"='{k}' THEN {v[0]}" for k, v in offsets.items()) + " ELSE 0 END"
yexpr = "CASE " + " ".join(f"WHEN \"name\"='{k}' THEN {v[1]}" for k, v in offsets.items()) + " ELSE 0 END"
props = dl.dataDefinedProperties()
props.setProperty(QgsPalLayerSettings.OffsetXY,
                  QgsProperty.fromExpression(f"concat({xexpr}, ',', {yexpr})"))
dl.setDataDefinedProperties(props)
dl.offsetUnits = QgsUnitTypes.RenderMillimeters
dl.displayAll = True
co = QgsSimpleLineCallout()
co.setEnabled(True)
co.setMinimumLength(4)
co.setMinimumLengthUnit(QgsUnitTypes.RenderMillimeters)
co.setAnchorPoint(QgsCallout.PointOnSurface)
co.setLineSymbol(QgsLineSymbol.createSimple({"color": "#4d4d4d", "width": "0.25"}))
dl.setCallout(co)
districts.setLabeling(QgsVectorLayerSimpleLabeling(dl))
districts.setLabelsEnabled(True)

project.addMapLayer(neighbors)
project.addMapLayer(districts)

# ---------- 版面 A4 纵向 ----------
layout = QgsPrintLayout(project)
layout.initializeDefaults()
layout.setName("A4_广州人口密度")
page = layout.pageCollection().page(0)
page.setPageSize("A4", QgsLayoutItemPage.Portrait)
W, H = 210, 297
M = 12  # 页边距

title = QgsLayoutItemLabel(layout)
title.setText("广州市各区常住人口密度（2024年）")
title.setTextFormat(text_format(18, bold=True))
title.attemptMove(QgsLayoutPoint(M, M))
title.attemptResize(QgsLayoutSize(W - 2 * M, 12))
title.setHAlign(Qt.AlignHCenter)
layout.addLayoutItem(title)

map_top, map_h = M + 16, 238
mp = QgsLayoutItemMap(layout)
mp.attemptMove(QgsLayoutPoint(M, map_top))
mp.attemptResize(QgsLayoutSize(W - 2 * M, map_h))
mp.setCrs(CRS)
mp.setLayers([districts, neighbors])
ext = districts.extent()
ext.grow(ext.width() * 0.04)
mp.zoomToExtent(ext)
mp.setFrameEnabled(True)
mp.setFrameStrokeWidth(QgsLayoutMeasurement(0.3))
mp.setBackgroundColor(QColor("#ffffff"))
layout.addLayoutItem(mp)

# 图例
legend = QgsLayoutItemLegend(layout)
legend.setLinkedMap(mp)
legend.setAutoUpdateModel(False)
root = legend.model().rootGroup()
root.clear()
root.addLayer(districts)
node = root.findLayer(districts.id())
node.setCustomProperty("legend/title-label", "常住人口密度（人/km²）")
QgsLegendRenderer.setNodeLegendStyle(node, QgsLegendStyle.Subgroup)
legend.setTitle("")
for st, size in ((QgsLegendStyle.Subgroup, 10), (QgsLegendStyle.SymbolLabel, 9)):
    legend.setStyleFont(st, QFont(FONT, size))
legend.setSymbolWidth(8)
legend.setSymbolHeight(5)
legend.setBackgroundEnabled(True)
legend.setBackgroundColor(QColor(255, 255, 255, 230))
legend.setFrameEnabled(False)
legend.refresh()
legend.attemptMove(QgsLayoutPoint(M + 4, map_top + map_h - 52))
layout.addLayoutItem(legend)

# 指北针
na = QgsLayoutItemPicture(layout)
na.setPicturePath(os.path.join(QgsApplication.pkgDataPath(), "svg", "arrows", "NorthArrow_02.svg"))
na.attemptMove(QgsLayoutPoint(M + 6, map_top + 5))
na.attemptResize(QgsLayoutSize(13, 18))
na.setLinkedMap(mp)
na.setNorthMode(QgsLayoutItemPicture.GridNorth)
layout.addLayoutItem(na)

# 比例尺
sb = QgsLayoutItemScaleBar(layout)
sb.setStyle("Single Box")
sb.setLinkedMap(mp)
sb.setUnits(QgsUnitTypes.DistanceKilometers)
sb.setUnitLabel("km")
sb.setUnitsPerSegment(10)
sb.setNumberOfSegments(2)
sb.setNumberOfSegmentsLeft(0)
sb.setHeight(2)
sb.setTextFormat(text_format(8))
sb.attemptMove(QgsLayoutPoint(W - M - 42, map_top + map_h - 12))
layout.addLayoutItem(sb)
sb.update()
sb.resizeToMinimumWidth()
print("map scale 1:%d, scale bar width %.1f mm" % (mp.scale(), sb.rect().width()))

# 资料来源
note = QgsLayoutItemLabel(layout)
note.setText("数据来源：《广州统计年鉴2025》表1-2（常住人口与行政区域面积，2024年末）；"
             "行政区划边界：阿里云 DataV.GeoAtlas。\n"
             "投影：CGCS2000 / 3度带高斯-克吕格投影（中央经线114°E，EPSG:4547）。")
note.setTextFormat(text_format(7.5, "#404040"))
note.attemptMove(QgsLayoutPoint(M, map_top + map_h + 3))
note.attemptResize(QgsLayoutSize(W - 2 * M, 12))
layout.addLayoutItem(note)

project.layoutManager().addLayout(layout)

# ---------- 导出 ----------
os.makedirs(OUT, exist_ok=True)
exp = QgsLayoutExporter(layout)
img = QgsLayoutExporter.ImageExportSettings()
img.dpi = 300
r1 = exp.exportToImage(os.path.join(OUT, "guangzhou_pop_density_2024_A4_300dpi.png"), img)
pdf = QgsLayoutExporter.PdfExportSettings()
pdf.dpi = 300
pdf.forceVectorOutput = True
pdf.textRenderFormat = Qgis.TextRenderFormat.AlwaysText if hasattr(Qgis, "TextRenderFormat") else 1
r2 = exp.exportToPdf(os.path.join(OUT, "guangzhou_pop_density_2024_A4.pdf"), pdf)
svg = QgsLayoutExporter.SvgExportSettings()
svg.dpi = 300
r3 = exp.exportToSvg(os.path.join(OUT, "guangzhou_pop_density_2024_A4.svg"), svg)
project.write(os.path.join(HERE, "guangzhou_pop_density_2024.qgz"))
print("export results (0 = ok):", r1, r2, r3)

# 核对：每个区的密度与所属分级
for f in districts.getFeatures():
    cls = next(c[2] for c in CLASSES if c[0] <= f["density"] < c[1])
    print(f["name"], f["density"], "->", cls)
