"""东江流域河网提取图（GRASS GIS）—— PyQGIS 无界面出图脚本（A4 横向）。

先在 GRASS 中运行 extract_streams.py 生成 data/stream_network.gpkg，再运行：
    QT_QPA_PLATFORM=offscreen /usr/bin/python3.12 make_map.py

底图图层（晕渲、水库、驻地、行政区划、河流名称）取自 ../dongjiang_basin_study_area/data。
"""
import csv
import os

from qgis.core import (
    Qgis, QgsApplication, QgsCategorizedSymbolRenderer, QgsContrastEnhancement,
    QgsCoordinateReferenceSystem, QgsFillSymbol, QgsLayoutExporter, QgsLayoutItemLabel,
    QgsLayoutItemLegend, QgsLayoutItemMap, QgsLayoutItemMapGrid, QgsLayoutItemPage,
    QgsLayoutItemPicture, QgsLayoutItemScaleBar, QgsLayoutMeasurement, QgsLayoutPoint,
    QgsLayoutSize, QgsLegendRenderer, QgsLegendStyle, QgsLineSymbol, QgsMarkerSymbol,
    QgsPalLayerSettings, QgsPrintLayout, QgsProject, QgsProperty, QgsRasterLayer,
    QgsRectangle, QgsRendererCategory, QgsRuleBasedLabeling, QgsSingleBandGrayRenderer,
    QgsSingleSymbolRenderer, QgsTextBufferSettings, QgsTextFormat, QgsUnitTypes,
    QgsVectorLayer, QgsVectorLayerSimpleLabeling,
)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor, QFont, QPainter

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
BASE = os.path.join(HERE, "..", "dongjiang_basin_study_area", "data")
OUT = os.path.join(HERE, "output")
GPKG = os.path.join(DATA, "stream_network.gpkg")
BGPKG = os.path.join(BASE, "dongjiang.gpkg")
NAME = "dongjiang_stream_network"
FONT = "Noto Sans CJK SC"
# Strahler 等级：ColorBrewer Blues 6 级（由浅到深）+ 线宽递增
ORDERS = [(1, "#9ecae1", 0.18), (2, "#6baed6", 0.3), (3, "#4292c6", 0.45),
          (4, "#2171b5", 0.65), (5, "#08519c", 0.9), (6, "#08306b", 1.25)]
BASIN_C = "#c51b7d"

QgsApplication.setPrefixPath("/usr", True)
app = QgsApplication([], False)
app.initQgis()
CRS = QgsCoordinateReferenceSystem("EPSG:4547")
assert CRS.isValid() and CRS.mapUnits() == QgsUnitTypes.DistanceMeters
project = QgsProject.instance()
project.setCrs(CRS)
project.setTitle("东江流域河网提取（GRASS GIS）")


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
streams = vlayer(GPKG, "streams", "河网（Strahler 分级）")
basin = vlayer(GPKG, "basin", "流域边界（GRASS 提取）")
outlet = vlayer(GPKG, "outlet", "流域出口")
sea = vlayer(BGPKG, "sea_mask", "海域")
lakes = vlayer(BGPKG, "lakes", "水库")
seats = vlayer(BGPKG, "seats", "驻地")
provinces = vlayer(BGPKG, "provinces", "省界")
river_names = vlayer(BGPKG, "river_names", "河流名称")
hs = QgsRasterLayer(os.path.join(BASE, "hillshade_4547.tif"), "晕渲")
assert hs.isValid()

hr = QgsSingleBandGrayRenderer(hs.dataProvider(), 1)
ce = QgsContrastEnhancement(hs.dataProvider().dataType(1))
ce.setContrastEnhancementAlgorithm(QgsContrastEnhancement.StretchToMinimumMaximum)
ce.setMinimumValue(40)
ce.setMaximumValue(255)
hr.setContrastEnhancement(ce)
hs.setRenderer(hr)
hs.setOpacity(0.55)

single(sea, QgsFillSymbol.createSimple({"color": "#e3eef6", "outline_style": "no"}))
single(provinces, QgsFillSymbol.createSimple(
    {"color": "0,0,0,0", "outline_color": "#4d4d4d", "outline_width": "0.45",
     "outline_style": "dash dot"}))
# 流域外淡化：流域边界的外侧用半透明白色压暗（反向多边形）
from qgis.core import QgsInvertedPolygonRenderer  # noqa: E402
mask_sym = QgsFillSymbol.createSimple({"color": "255,255,255,150", "outline_style": "no"})
basin_mask = vlayer(GPKG, "basin", "流域外遮罩")
basin_mask.setRenderer(QgsInvertedPolygonRenderer(QgsSingleSymbolRenderer(mask_sym)))
single(basin, QgsFillSymbol.createSimple(
    {"color": "0,0,0,0", "outline_color": BASIN_C, "outline_width": "0.7"}))
single(lakes, QgsFillSymbol.createSimple(
    {"color": "#c6dbef", "outline_color": "#4292c6", "outline_width": "0.15"}))

cats = [QgsRendererCategory(o, QgsLineSymbol.createSimple(
    {"color": c, "width": str(w), "capstyle": "round", "joinstyle": "round"}), f"{o} 级")
    for o, c, w in ORDERS]
streams.setRenderer(QgsCategorizedSymbolRenderer("strahler", cats))

single(outlet, QgsMarkerSymbol.createSimple(
    {"name": "triangle", "color": "#e31a1c", "outline_color": "#ffffff",
     "outline_width": "0.3", "size": "3.4"}))
seats.setSubsetString("\"level\" = 2")  # 只标地级市驻地，图面以河网为主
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

ol = QgsPalLayerSettings()
ol.fieldName = "'石龙（出口）'"
ol.isExpression = True
ol.setFormat(text_format(7, "#b30000", bold=True, buffer=True))
ol.placement = QgsPalLayerSettings.OverPoint
ol.quadOffset = QgsPalLayerSettings.QuadrantAboveRight
ol.yOffset = -1.2
ol.displayAll = True
outlet.setLabeling(QgsVectorLayerSimpleLabeling(ol))
outlet.setLabelsEnabled(True)

rl = QgsPalLayerSettings()
rl.fieldName = "name"
rl.setFormat(text_format(8, "#08306b", italic=True, buffer=True, buf_size=0.8))
rl.placement = QgsPalLayerSettings.Curved
rl.placementFlags = QgsPalLayerSettings.AboveLine | QgsPalLayerSettings.BelowLine
rl.repeatDistance = 0
rl.displayAll = True
river_names.setLabeling(QgsVectorLayerSimpleLabeling(rl))
river_names.setLabelsEnabled(True)

ll = QgsPalLayerSettings()
ll.fieldName = "name"
ll.setFormat(text_format(7, "#2171b5", buffer=True))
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

LAYERS = [outlet, seats, river_names, basin, streams, lakes, basin_mask, provinces, sea, hs]
for lyr in reversed(LAYERS):
    project.addMapLayer(lyr)

# ---------- 版面 ----------
layout = QgsPrintLayout(project)
layout.initializeDefaults()
layout.setName("A4横向_东江流域河网")
layout.pageCollection().page(0).setPageSize("A4", QgsLayoutItemPage.Landscape)
W, H, M = 297, 210, 10

title = QgsLayoutItemLabel(layout)
title.setText("东江流域河网提取图（基于 GRASS GIS）")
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
for lyr, label in ((streams, "河网（Strahler 等级）"), (basin, None), (outlet, None), (lakes, None),
                   (seats, None), (provinces, None)):
    root.addLayer(lyr)
    node = root.findLayer(lyr.id())
    if label:
        node.setCustomProperty("legend/title-label", label)
        QgsLegendRenderer.setNodeLegendStyle(node, QgsLegendStyle.Subgroup)
    else:
        QgsLegendRenderer.setNodeLegendStyle(node, QgsLegendStyle.Hidden)
        node.setName({seats: "地级市驻地"}.get(lyr, lyr.name()))
        node.setUseLayerName(True)
legend.setTitle("图  例")
legend.rstyle(QgsLegendStyle.Title).setTextFormat(text_format(9, bold=True))
legend.rstyle(QgsLegendStyle.Subgroup).setTextFormat(text_format(7.5, bold=True))
legend.rstyle(QgsLegendStyle.SymbolLabel).setTextFormat(text_format(7))
legend.rstyle(QgsLegendStyle.Symbol).setMargin(QgsLegendStyle.Top, 0.9)
legend.setSymbolWidth(7)
legend.setSymbolHeight(3.0)
legend.setBackgroundEnabled(False)
legend.setFrameEnabled(False)
legend.refresh()
legend.attemptMove(QgsLayoutPoint(RX, MY))
layout.addLayoutItem(legend)

# ---------- 右栏：分级统计表 ----------
rows = list(csv.reader(open(os.path.join(DATA, "stream_stats.csv"), encoding="utf-8-sig")))[1:]
area = next(f["area_km2"] for f in basin.getFeatures())
total_len = float(rows[-1][2])
td = 'style="padding:0.5px 3px; text-align:right"'
html = ('<div style="font-family:\'Noto Sans CJK SC\'; font-size:7pt">'
        '<b style="font-size:7.5pt">各级河流统计</b>'
        '<table style="border-collapse:collapse; margin-top:2px; font-size:6.8pt">'
        '<tr style="border-bottom:0.5px solid #555"><th style="text-align:left">等级</th>'
        f'<th {td}>河段数</th><th {td}>长度（km）</th></tr>')
for o, n, L in rows:
    lab = f"{o} 级" if o != "合计" else "<b>合计</b>"
    html += f'<tr><td>{lab}</td><td {td}>{int(n):,}</td><td {td}>{float(L):,.0f}</td></tr>'
html += ('</table>'
         f'<p style="margin-top:3px">流域面积 {area:,.0f} km²<br/>'
         f'河网密度 {total_len / area:.2f} km/km²</p></div>')
tab = QgsLayoutItemLabel(layout)
tab.setMode(QgsLayoutItemLabel.ModeHtml)
tab.setText(html)
tab.attemptMove(QgsLayoutPoint(RX, MY + 72))
tab.attemptResize(QgsLayoutSize(RW, 44))
layout.addLayoutItem(tab)

# ---------- 右栏：方法与说明 ----------
note = QgsLayoutItemLabel(layout)
note.setText(
    "提取方法（GRASS GIS 8.3）：\n"
    "① r.watershed 计算汇流累积量\n"
    "② r.stream.extract 提取河网（集水面积阈值 10 km²）\n"
    "③ r.water.outlet 以石龙为出口划定流域\n"
    "④ 按 Strahler 法对河网分级\n\n"
    "数据来源：高程 Copernicus GLO-90 DEM（90 m）；水库 HydroLAKES；"
    "河流名称 HydroRIVERS；行政区划 阿里云 DataV.GeoAtlas\n"
    "投影：CGCS2000 / 3度带高斯-克吕格投影（中央经线 114°E，EPSG:4547）")
note.setTextFormat(text_format(6, "#404040"))
note.setMode(QgsLayoutItemLabel.ModeFont)
note.attemptResize(QgsLayoutSize(RW, 50))
note.attemptMove(QgsLayoutPoint(RX, MY + MH - 50))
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
svg = QgsLayoutExporter.SvgExportSettings()
svg.dpi = 300
r3 = exp.exportToSvg(os.path.join(OUT, f"{NAME}_A4.svg"), svg)
project.write(os.path.join(HERE, f"{NAME}.qgz"))
print("map scale 1:%d; legend bottom %.1f mm" % (mp.scale(), legend.pos().y() + legend.rect().height()))
print("export results (0 = ok):", r1, r2, r3)
