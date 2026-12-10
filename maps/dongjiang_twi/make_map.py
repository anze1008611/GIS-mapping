"""东江流域地形湿度指数（TWI）图 —— PyQGIS 无界面出图脚本（A4 横向）。

先运行 compute_twi.py 生成 data/twi.tif，再运行：
    QT_QPA_PLATFORM=offscreen /usr/bin/python3.12 make_map.py

底图图层取自 ../dongjiang_basin_study_area/data（晕渲、水库、驻地、省界、河流名称）
和 ../dongjiang_stream_network/data（GRASS 流域边界）。
"""
import csv
import os

import numpy as np
from osgeo import gdal
from qgis.core import (
    Qgis, QgsApplication, QgsColorRampShader, QgsContrastEnhancement,
    QgsCoordinateReferenceSystem, QgsFillSymbol, QgsInvertedPolygonRenderer, QgsLayoutExporter,
    QgsLayoutItemLabel, QgsLayoutItemLegend, QgsLayoutItemMap, QgsLayoutItemMapGrid,
    QgsLayoutItemPage, QgsLayoutItemPicture, QgsLayoutItemScaleBar, QgsLayoutMeasurement,
    QgsLayoutPoint, QgsLayoutSize, QgsLegendRenderer, QgsLegendStyle, QgsLineSymbol,
    QgsMapLayerLegendUtils, QgsMarkerSymbol, QgsPalLayerSettings, QgsPrintLayout, QgsProject,
    QgsProperty, QgsRasterLayer, QgsRasterShader, QgsRectangle, QgsRuleBasedLabeling,
    QgsSingleBandGrayRenderer, QgsSingleBandPseudoColorRenderer, QgsSingleSymbolRenderer,
    QgsTextBufferSettings, QgsTextFormat, QgsUnitTypes, QgsVectorLayer,
    QgsVectorLayerSimpleLabeling,
)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor, QFont, QPainter

gdal.UseExceptions()
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
BASE = os.path.join(HERE, "..", "dongjiang_basin_study_area", "data")
SGPKG = os.path.join(HERE, "..", "dongjiang_stream_network", "data", "stream_network.gpkg")
BGPKG = os.path.join(BASE, "dongjiang.gpkg")
OUT = os.path.join(HERE, "output")
NAME = "dongjiang_twi"
FONT = "Noto Sans CJK SC"
# TWI 分级：人工取整断点（参考分位数 p5≈5.7、中位数≈7.1、p95≈13）；配色 ColorBrewer YlGnBu 7 级
TWI_CLASSES = [
    (6, "< 6", "#ffffcc"), (7, "6 – 7", "#c7e9b4"), (8, "7 – 8", "#7fcdbb"),
    (10, "8 – 10", "#41b6c4"), (12, "10 – 12", "#1d91c0"), (15, "12 – 15", "#225ea8"),
    (999, "≥ 15", "#0c2c84"),
]

QgsApplication.setPrefixPath("/usr", True)
app = QgsApplication([], False)
app.initQgis()
CRS = QgsCoordinateReferenceSystem("EPSG:4547")
assert CRS.isValid() and CRS.mapUnits() == QgsUnitTypes.DistanceMeters
project = QgsProject.instance()
project.setCrs(CRS)
project.setTitle("东江流域地形湿度指数（WhiteboxTools）")


def text_format(size, color="#000000", bold=False, italic=False, buffer=False, buf_size=0.6):
    f = QFont(FONT)
    f.setBold(bold)
    f.setItalic(italic)
    tf = QgsTextFormat()
    tf.setFont(f)
    tf.setSize(size)
    tf.setColor(QColor(color))
    if buffer:
        b = QgsTextBufferSettings()
        b.setEnabled(True)
        b.setSize(buf_size)
        b.setColor(QColor(255, 255, 255, 230))
        tf.setBuffer(b)
    return tf


def vlayer(path, name, title):
    lyr = QgsVectorLayer(f"{path}|layername={name}", title, "ogr")
    assert lyr.isValid(), name
    return lyr


def single(lyr, sym):
    lyr.setRenderer(QgsSingleSymbolRenderer(sym))


# ---------- 图层 ----------
twi = QgsRasterLayer(os.path.join(DATA, "twi.tif"), "地形湿度指数 TWI")
hs = QgsRasterLayer(os.path.join(BASE, "hillshade_4547.tif"), "晕渲")
hs_top = QgsRasterLayer(os.path.join(BASE, "hillshade_4547.tif"), "晕渲（叠加）")
assert twi.isValid() and hs.isValid() and hs_top.isValid()
basin = vlayer(SGPKG, "basin", "流域边界")
basin_mask = vlayer(SGPKG, "basin", "流域外遮罩")
sea = vlayer(BGPKG, "sea_mask", "海域")
lakes = vlayer(BGPKG, "lakes", "水库")
seats = vlayer(BGPKG, "seats", "驻地")
provinces = vlayer(BGPKG, "provinces", "省界")
river_names = vlayer(BGPKG, "river_names", "河流名称")

shader = QgsColorRampShader()
shader.setColorRampType(QgsColorRampShader.Discrete)
shader.setColorRampItemList([QgsColorRampShader.ColorRampItem(v, QColor(c), lab)
                             for v, lab, c in TWI_CLASSES])
rs = QgsRasterShader()
rs.setRasterShaderFunction(shader)
twi.setRenderer(QgsSingleBandPseudoColorRenderer(twi.dataProvider(), 1, rs))


def gray(layer, lo, opacity, multiply):
    r = QgsSingleBandGrayRenderer(layer.dataProvider(), 1)
    ce = QgsContrastEnhancement(layer.dataProvider().dataType(1))
    ce.setContrastEnhancementAlgorithm(QgsContrastEnhancement.StretchToMinimumMaximum)
    ce.setMinimumValue(lo)
    ce.setMaximumValue(255)
    r.setContrastEnhancement(ce)
    layer.setRenderer(r)
    layer.setOpacity(opacity)
    if multiply:
        layer.setBlendMode(QPainter.CompositionMode_Multiply)


gray(hs, 40, 0.55, False)       # 流域外底图
gray(hs_top, 90, 0.35, True)    # 叠在 TWI 上，显出地形起伏

single(sea, QgsFillSymbol.createSimple({"color": "#e3eef6", "outline_style": "no"}))
single(provinces, QgsFillSymbol.createSimple(
    {"color": "0,0,0,0", "outline_color": "#4d4d4d", "outline_width": "0.45",
     "outline_style": "dash dot"}))
basin_mask.setRenderer(QgsInvertedPolygonRenderer(QgsSingleSymbolRenderer(
    QgsFillSymbol.createSimple({"color": "255,255,255,150", "outline_style": "no"}))))
single(basin, QgsFillSymbol.createSimple(
    {"color": "0,0,0,0", "outline_color": "#c51b7d", "outline_width": "0.7"}))
single(lakes, QgsFillSymbol.createSimple(
    {"color": "#f2f2f2", "outline_color": "#737373", "outline_width": "0.15"}))
seats.setSubsetString("\"level\" = 2")
single(seats, QgsMarkerSymbol.createSimple(
    {"name": "circle", "color": "#ffffff", "outline_color": "#000000",
     "outline_width": "0.35", "size": "2.4"}))
single(river_names, QgsLineSymbol.createSimple({"line_style": "no"}))

# ---------- 标注 ----------
CITY_LABEL = {"源城区": "河源市", "惠城区": "惠州市", "东莞市": "东莞市"}
sl = QgsPalLayerSettings()
sl.fieldName = ("CASE " + " ".join(f"WHEN \"name\"='{k}' THEN '{v}'" for k, v in CITY_LABEL.items())
                + " ELSE \"name\" END")
sl.isExpression = True
sl.setFormat(text_format(7, "#1a1a1a", buffer=True))
sl.placement = QgsPalLayerSettings.OrderedPositionsAroundPoint
sl.dist = 0.8
sl.displayAll = True
seats.setLabeling(QgsVectorLayerSimpleLabeling(sl))
seats.setLabelsEnabled(True)

rl = QgsPalLayerSettings()
rl.fieldName = "name"
rl.setFormat(text_format(8, "#081d58", italic=True, buffer=True, buf_size=0.8))
rl.placement = QgsPalLayerSettings.Curved
rl.placementFlags = QgsPalLayerSettings.AboveLine | QgsPalLayerSettings.BelowLine
rl.repeatDistance = 0
rl.displayAll = True
river_names.setLabeling(QgsVectorLayerSimpleLabeling(rl))
river_names.setLabelsEnabled(True)

ll = QgsPalLayerSettings()
ll.fieldName = "name"
ll.setFormat(text_format(7, "#252525", buffer=True))
ll.placement = QgsPalLayerSettings.AroundPoint
ll.dist = 1.0
ll.displayAll = True
quad = {"白盆珠水库": QgsPalLayerSettings.QuadrantBelow, "枫树坝水库": QgsPalLayerSettings.QuadrantRight,
        "新丰江水库": QgsPalLayerSettings.QuadrantLeft}
lp = ll.dataDefinedProperties()
lp.setProperty(QgsPalLayerSettings.OffsetQuad, QgsProperty.fromExpression(
    "CASE " + " ".join(f"WHEN \"name\"='{k}' THEN {int(v)}" for k, v in quad.items()) + " END"))
ll.setDataDefinedProperties(lp)
lrule = QgsRuleBasedLabeling.Rule(ll)
lrule.setFilterExpression("\"name\" <> ''")
lroot = QgsRuleBasedLabeling.Rule(None)
lroot.appendChild(lrule)
lakes.setLabeling(QgsRuleBasedLabeling(lroot))
lakes.setLabelsEnabled(True)

LAYERS = [seats, river_names, basin, lakes, hs_top, twi, basin_mask, provinces, sea, hs]
for lyr in reversed(LAYERS):
    project.addMapLayer(lyr)

# ---------- 版面 ----------
layout = QgsPrintLayout(project)
layout.initializeDefaults()
layout.setName("A4横向_东江流域TWI")
layout.pageCollection().page(0).setPageSize("A4", QgsLayoutItemPage.Landscape)
W, H, M = 297, 210, 10

title = QgsLayoutItemLabel(layout)
title.setText("东江流域地形湿度指数（TWI）分布图")
title.setTextFormat(text_format(16, bold=True))
title.attemptMove(QgsLayoutPoint(M, 7))
title.attemptResize(QgsLayoutSize(W - 2 * M, 10))
title.setHAlign(Qt.AlignHCenter)
layout.addLayoutItem(title)

MX, MY, MW, MH = M + 6, 22, 178, 176
mp = QgsLayoutItemMap(layout)
mp.attemptMove(QgsLayoutPoint(MX, MY))
mp.attemptResize(QgsLayoutSize(MW, MH))
mp.setCrs(CRS)
mp.setLayers(LAYERS)
ext = basin.extent()
cx, cy = ext.center().x(), ext.center().y()
h = ext.height() * 1.06
w = h * MW / MH
mp.setExtent(QgsRectangle(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
mp.setScale(round(mp.scale() / 50000) * 50000)
mp.setFrameEnabled(True)
mp.setFrameStrokeWidth(QgsLayoutMeasurement(0.3))
mp.setBackgroundColor(QColor("#ffffff"))
layout.addLayoutItem(mp)

grid = QgsLayoutItemMapGrid("经纬网", mp)
grid.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
grid.setIntervalX(0.5)
grid.setIntervalY(0.5)
grid.setStyle(QgsLayoutItemMapGrid.FrameAnnotationsOnly)
grid.setFrameStyle(QgsLayoutItemMapGrid.InteriorTicks)
grid.setFrameWidth(1.5)
grid.setFramePenSize(0.3)
grid.setAnnotationEnabled(True)
grid.setAnnotationFormat(QgsLayoutItemMapGrid.DegreeMinutePadded)
grid.setAnnotationPrecision(0)
grid.setAnnotationTextFormat(text_format(6.5, "#333333"))
grid.setAnnotationFrameDistance(0.8)
for side in (QgsLayoutItemMapGrid.Left, QgsLayoutItemMapGrid.Right):
    grid.setAnnotationDirection(QgsLayoutItemMapGrid.Vertical, side)
for side, show in ((QgsLayoutItemMapGrid.Left, QgsLayoutItemMapGrid.LatitudeOnly),
                   (QgsLayoutItemMapGrid.Bottom, QgsLayoutItemMapGrid.LongitudeOnly)):
    grid.setAnnotationDisplay(show, side)
    grid.setAnnotationPosition(QgsLayoutItemMapGrid.OutsideMapFrame, side)
for side in (QgsLayoutItemMapGrid.Right, QgsLayoutItemMapGrid.Top):
    grid.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, side)
mp.grids().addGrid(grid)
mp.updateBoundingRect()

na = QgsLayoutItemPicture(layout)
na.setPicturePath(os.path.join(QgsApplication.pkgDataPath(), "svg", "arrows", "NorthArrow_02.svg"))
na.attemptMove(QgsLayoutPoint(MX + 5, MY + 5))
na.attemptResize(QgsLayoutSize(10, 14))
na.setLinkedMap(mp)
na.setNorthMode(QgsLayoutItemPicture.TrueNorth)
layout.addLayoutItem(na)

sb = QgsLayoutItemScaleBar(layout)
sb.setStyle("Single Box")
sb.setLinkedMap(mp)
sb.setUnits(QgsUnitTypes.DistanceKilometers)
sb.setUnitLabel("km")
sb.setUnitsPerSegment(20)
sb.setNumberOfSegments(3)
sb.setNumberOfSegmentsLeft(0)
sb.setHeight(1.6)
sb.setTextFormat(text_format(7))
sb.setBackgroundEnabled(False)
layout.addLayoutItem(sb)
sb.update()
sb.resizeToMinimumWidth()
sb.attemptMove(QgsLayoutPoint(MX + MW - sb.rect().width() - 5, MY + MH - 12))

# ---------- 右栏：图例 ----------
RX = MX + MW + 6
RW = W - M - RX
legend = QgsLayoutItemLegend(layout)
legend.setLinkedMap(mp)
legend.setAutoUpdateModel(False)
root = legend.model().rootGroup()
root.clear()
for lyr, label in ((twi, "地形湿度指数 TWI"), (basin, None), (lakes, None), (seats, None),
                   (provinces, None)):
    root.addLayer(lyr)
    node = root.findLayer(lyr.id())
    if label:
        node.setCustomProperty("legend/title-label", label)
        QgsLegendRenderer.setNodeLegendStyle(node, QgsLegendStyle.Subgroup)
    else:
        QgsLegendRenderer.setNodeLegendStyle(node, QgsLegendStyle.Hidden)
        node.setName({seats: "地级市驻地", basin: "流域边界（石龙以上）", lakes: "水库（库面不计算）"}.get(lyr, lyr.name()))
        node.setUseLayerName(True)
tnode = root.findLayer(twi.id())
QgsMapLayerLegendUtils.setLegendNodeOrder(tnode, list(range(1, len(TWI_CLASSES) + 1)))  # 去掉 “Band 1” 行
legend.model().refreshLayerLegend(tnode)
legend.setTitle("图  例")
legend.rstyle(QgsLegendStyle.Title).setTextFormat(text_format(9, bold=True))
legend.rstyle(QgsLegendStyle.Subgroup).setTextFormat(text_format(7.5, bold=True))
legend.rstyle(QgsLegendStyle.SymbolLabel).setTextFormat(text_format(7))
legend.rstyle(QgsLegendStyle.Symbol).setMargin(QgsLegendStyle.Top, 0.9)
legend.setSymbolWidth(7)
legend.setSymbolHeight(3.2)
legend.setBackgroundEnabled(False)
legend.setFrameEnabled(False)
legend.refresh()
legend.attemptMove(QgsLayoutPoint(RX, MY))
layout.addLayoutItem(legend)

# ---------- 右栏：各级面积占比 ----------
ds = gdal.Open(os.path.join(DATA, "twi.tif"))
arr = ds.GetRasterBand(1).ReadAsArray()
px = abs(ds.GetGeoTransform()[1] * ds.GetGeoTransform()[5]) / 1e6
v = arr[arr != -9999]
edges = [-np.inf] + [c[0] for c in TWI_CLASSES[:-1]] + [np.inf]
counts, _ = np.histogram(v, bins=edges)
stats = dict(csv.reader(open(os.path.join(DATA, "twi_stats.csv"), encoding="utf-8-sig")))
td = 'style="padding:0.5px 3px; text-align:right"'
html = ('<div style="font-family:\'Noto Sans CJK SC\'; font-size:7pt">'
        '<b style="font-size:7.5pt">各级面积</b>'
        '<table style="border-collapse:collapse; margin-top:2px; font-size:6.8pt">'
        f'<tr><th style="text-align:left">TWI</th><th {td}>面积（km²）</th><th {td}>占比</th></tr>')
for (_, lab, _c), n in zip(TWI_CLASSES, counts):
    html += f'<tr><td>{lab.replace("<", "&lt;")}</td><td {td}>{n * px:,.0f}</td><td {td}>{n / v.size:.1%}</td></tr>'
html += ('</table>'
         f'<p style="margin-top:3px">全流域 TWI 均值 {float(stats["mean"]):.1f}，'
         f'中位数 {float(stats["p50"]):.1f}</p></div>')
tab = QgsLayoutItemLabel(layout)
tab.setMode(QgsLayoutItemLabel.ModeHtml)
tab.setText(html)
tab.attemptMove(QgsLayoutPoint(RX, MY + 78))
tab.attemptResize(QgsLayoutSize(RW, 44))
layout.addLayoutItem(tab)
ds = None

note = QgsLayoutItemLabel(layout)
note.setText(
    "TWI = ln(a / tanβ)，a 为单位汇水面积（m²/m），β 为坡度。数值越大，"
    "越容易汇水、土壤越湿润：河谷和平原高，山脊和陡坡低。水库库面平坦，TWI 无意义，未计算。\n\n"
    "计算方法（WhiteboxTools 2.4）：BreachDepressionsLeastCost 消除洼地 → "
    "DInfFlowAccumulation 计算单位汇水面积（D∞ 流向）→ Slope → WetnessIndex\n\n"
    "数据来源：高程 Copernicus GLO-90 DEM（90 m）；流域边界由 GRASS GIS 提取；"
    "水库 HydroLAKES；河流名称 HydroRIVERS；行政区划 阿里云 DataV.GeoAtlas\n"
    "投影：CGCS2000 / 3度带高斯-克吕格投影（中央经线 114°E，EPSG:4547）")
note.setTextFormat(text_format(6, "#404040"))
note.setMode(QgsLayoutItemLabel.ModeFont)
note.attemptResize(QgsLayoutSize(RW, 52))
note.attemptMove(QgsLayoutPoint(RX, MY + MH - 52))
note.setVAlign(Qt.AlignBottom)
layout.addLayoutItem(note)

project.layoutManager().addLayout(layout)

# ---------- 导出 ----------
os.makedirs(OUT, exist_ok=True)
exp = QgsLayoutExporter(layout)
img = QgsLayoutExporter.ImageExportSettings()
img.dpi = 300
r1 = exp.exportToImage(os.path.join(OUT, f"{NAME}_A4_300dpi.png"), img)
pdf = QgsLayoutExporter.PdfExportSettings()
pdf.dpi = 300
pdf.rasterizeWholeImage = False
pdf.textRenderFormat = Qgis.TextRenderFormat.AlwaysText
r2 = exp.exportToPdf(os.path.join(OUT, f"{NAME}_A4.pdf"), pdf)
project.write(os.path.join(HERE, f"{NAME}.qgz"))
print("map scale 1:%d; legend bottom %.1f mm" % (mp.scale(), legend.pos().y() + legend.rect().height()))
print("class counts:", counts.tolist())
print("export results (0 = ok):", r1, r2)
