"""东江流域研究区概况图 —— PyQGIS 无界面出图脚本（A4 横向）。

先运行 prepare_data.py 生成 data/ 下的数据，再运行：
    QT_QPA_PLATFORM=offscreen /usr/bin/python3.12 make_map.py
"""
import os

from qgis.core import (
    Qgis, QgsApplication, QgsCategorizedSymbolRenderer, QgsColorRampShader,
    QgsCoordinateReferenceSystem, QgsFeature, QgsFillSymbol, QgsGeometry,
    QgsLayoutExporter, QgsLayoutItemLabel, QgsLayoutItemLegend, QgsLayoutItemMap,
    QgsLayoutItemMapGrid, QgsLayoutItemPage, QgsLayoutItemPicture,
    QgsLayoutItemScaleBar, QgsLayoutMeasurement, QgsLayoutPoint, QgsLayoutSize,
    QgsLegendRenderer, QgsLegendStyle, QgsLineSymbol, QgsMarkerSymbol,
    QgsPalLayerSettings, QgsPrintLayout, QgsProject, QgsRasterLayer, QgsRasterShader,
    QgsRectangle, QgsRendererCategory, QgsRuleBasedLabeling, QgsSingleBandGrayRenderer,
    QgsSingleBandPseudoColorRenderer, QgsSingleSymbolRenderer, QgsTextBufferSettings,
    QgsTextFormat, QgsUnitTypes, QgsVectorLayer, QgsVectorLayerSimpleLabeling,
    QgsContrastEnhancement, QgsProperty, QgsVectorFileWriter, QgsMapLayerLegendUtils,
)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor, QFont, QPainter

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "output")
GPKG = os.path.join(DATA, "dongjiang.gpkg")
NAME = "dongjiang_basin_study_area"
FONT = "Noto Sans CJK SC"

# 高程分级（m）：人工取整断点；配色 ColorBrewer YlOrBr（去掉最浅一级）
ELEV_CLASSES = [
    (50, "< 50", "#fff7bc"), (100, "50 – 100", "#fee391"), (200, "100 – 200", "#fec44f"),
    (400, "200 – 400", "#fe9929"), (600, "400 – 600", "#ec7014"), (800, "600 – 800", "#cc4c02"),
    (1000, "800 – 1 000", "#993404"), (2000, "≥ 1 000", "#662506"),
]
WATER = "#1f78b4"
LAKE_FILL = "#a6cee3"
SEA = "#e3eef6"

QgsApplication.setPrefixPath("/usr", True)
app = QgsApplication([], False)
app.initQgis()
CRS = QgsCoordinateReferenceSystem("EPSG:4547")  # CGCS2000 / 3-degree GK CM 114E
assert CRS.isValid() and CRS.mapUnits() == QgsUnitTypes.DistanceMeters
project = QgsProject.instance()
project.setCrs(CRS)
project.setTitle("东江流域研究区概况")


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


def vlayer(name, title):
    lyr = QgsVectorLayer(f"{GPKG}|layername={name}", title, "ogr")
    assert lyr.isValid(), name
    return lyr


def persist(mem, name):
    """把内存图层写进 GeoPackage 再读回，保证 .qgz 重新打开时图层还在。"""
    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName = "GPKG"
    opts.layerName = name
    opts.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
    err = QgsVectorFileWriter.writeAsVectorFormatV3(mem, GPKG, project.transformContext(), opts)
    assert err[0] == QgsVectorFileWriter.NoError, err
    return vlayer(name, mem.name())


def single(lyr, sym):
    lyr.setRenderer(QgsSingleSymbolRenderer(sym))


# ---------- 图层 ----------
basin = vlayer("basin", "流域边界")
rivers = vlayer("rivers", "河流")
river_names = vlayer("river_names", "河流名称")
lakes = vlayer("lakes", "水库")
counties = vlayer("counties", "县级行政区界")
seats = vlayer("seats", "驻地")
provinces = vlayer("provinces", "省界")
dem = QgsRasterLayer(os.path.join(DATA, "dem_4547.tif"), "高程（m）")
hs = QgsRasterLayer(os.path.join(DATA, "hillshade_4547.tif"), "晕渲")
assert dem.isValid() and hs.isValid()

# 海域遮罩：图幅范围减去陆地（省级面）
land = QgsGeometry.unaryUnion([f.geometry() for f in provinces.getFeatures()])
bb = hs.extent()
sea_geom = QgsGeometry.fromRect(bb).difference(land)
sea = QgsVectorLayer(f"MultiPolygon?crs={CRS.authid()}", "海域", "memory")
sf = QgsFeature()
sf.setGeometry(sea_geom)
sea.dataProvider().addFeatures([sf])
sea = persist(sea, "sea_mask")
single(sea, QgsFillSymbol.createSimple({"color": SEA, "outline_style": "no"}))

# 高程分层设色
shader = QgsColorRampShader()
shader.setColorRampType(QgsColorRampShader.Discrete)
shader.setColorRampItemList([QgsColorRampShader.ColorRampItem(v, QColor(c), lab)
                             for v, lab, c in ELEV_CLASSES])
rs = QgsRasterShader()
rs.setRasterShaderFunction(shader)
dem.setRenderer(QgsSingleBandPseudoColorRenderer(dem.dataProvider(), 1, rs))

# 晕渲：正片叠底
hr = QgsSingleBandGrayRenderer(hs.dataProvider(), 1)
ce = QgsContrastEnhancement(hs.dataProvider().dataType(1))
ce.setContrastEnhancementAlgorithm(QgsContrastEnhancement.StretchToMinimumMaximum)
ce.setMinimumValue(60)
ce.setMaximumValue(255)
hr.setContrastEnhancement(ce)
hs.setRenderer(hr)
hs.setOpacity(0.45)
hs.setBlendMode(QPainter.CompositionMode_Multiply)

single(counties, QgsFillSymbol.createSimple(
    {"color": "0,0,0,0", "outline_color": "#7f7f7f", "outline_width": "0.18", "outline_style": "dash"}))
single(provinces, QgsFillSymbol.createSimple(
    {"color": "0,0,0,0", "outline_color": "#4d4d4d", "outline_width": "0.5",
     "outline_style": "dash dot"}))
single(basin, QgsFillSymbol.createSimple(
    {"color": "0,0,0,0", "outline_color": "#c51b7d", "outline_width": "0.75"}))
single(lakes, QgsFillSymbol.createSimple(
    {"color": LAKE_FILL, "outline_color": WATER, "outline_width": "0.15"}))

cats = []
for cls, lab, w in ((1, "支流（集水面积 100 – 1 000 km²）", 0.2),
                    (2, "支流（集水面积 1 000 – 5 000 km²）", 0.45),
                    (3, "干流及大支流（集水面积 ≥ 5 000 km²）", 0.85)):
    sym = QgsLineSymbol.createSimple({"color": WATER, "width": str(w), "capstyle": "round",
                                      "joinstyle": "round"})
    cats.append(QgsRendererCategory(cls, sym, lab))
rivers.setRenderer(QgsCategorizedSymbolRenderer("cls", cats))

single(river_names, QgsLineSymbol.createSimple({"line_style": "no"}))

city_sym = QgsMarkerSymbol.createSimple(
    {"name": "circle", "color": "#ffffff", "outline_color": "#000000",
     "outline_width": "0.35", "size": "2.6"})
dot = QgsMarkerSymbol.createSimple({"name": "circle", "color": "#000000",
                                    "outline_style": "no", "size": "1.1"})
city_sym.appendSymbolLayer(dot.symbolLayer(0).clone())  # 地级市驻地用“圆圈套点”
seat_cats = [
    QgsRendererCategory(2, city_sym, "地级市驻地"),
    QgsRendererCategory(1, QgsMarkerSymbol.createSimple(
        {"name": "circle", "color": "#000000", "outline_color": "#ffffff",
         "outline_width": "0.2", "size": "1.5"}), "县（市、区）驻地"),
]
seats.setRenderer(QgsCategorizedSymbolRenderer("level", seat_cats))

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
rl.setFormat(text_format(8, "#08519c", italic=True, buffer=True, buf_size=0.8))
rl.placement = QgsPalLayerSettings.Curved
rl.placementFlags = QgsPalLayerSettings.AboveLine | QgsPalLayerSettings.BelowLine
rl.repeatDistance = 0
rl.displayAll = True
river_names.setLabeling(QgsVectorLayerSimpleLabeling(rl))
river_names.setLabelsEnabled(True)

ll = QgsPalLayerSettings()
ll.fieldName = "name"
ll.setFormat(text_format(7, "#08519c", buffer=True))
ll.placement = QgsPalLayerSettings.AroundPoint
ll.dist = 1.0
ll.displayAll = True
ll.priority = 10
# 手工指定注记方位，避开河流名称：白盆珠水库放下方，枫树坝水库放右侧，新丰江水库放左侧
quad = {"白盆珠水库": QgsPalLayerSettings.QuadrantBelow, "枫树坝水库": QgsPalLayerSettings.QuadrantRight,
        "新丰江水库": QgsPalLayerSettings.QuadrantLeft}
ll.quadOffset = QgsPalLayerSettings.QuadrantRight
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

# 省名注记（手工放置的点）
pnames = QgsVectorLayer("Point?crs=EPSG:4326&field=name:string", "省名", "memory")
for nm, x, y in (("江 西 省", 115.05, 25.05), ("广 东 省", 114.20, 24.45)):
    pf = QgsFeature(pnames.fields())
    pf.setGeometry(QgsGeometry.fromWkt(f"POINT({x} {y})"))
    pf.setAttributes([nm])
    pnames.dataProvider().addFeatures([pf])
pnames = persist(pnames, "province_labels")
single(pnames, QgsMarkerSymbol.createSimple({"size": "0", "outline_style": "no"}))
pl = QgsPalLayerSettings()
pl.fieldName = "name"
pl.setFormat(text_format(10, "#4d4d4d", bold=True, buffer=True))
pl.placement = QgsPalLayerSettings.OverPoint
pnames.setLabeling(QgsVectorLayerSimpleLabeling(pl))
pnames.setLabelsEnabled(True)

for lyr in (hs, dem, sea, counties, provinces, lakes, rivers, basin, river_names, seats, pnames):
    project.addMapLayer(lyr)

# 区位插图专用图层
in_prov = vlayer("provinces", "省级行政区")
single(in_prov, QgsFillSymbol.createSimple(
    {"color": "#f0f0f0", "outline_color": "#8c8c8c", "outline_width": "0.15"}))
ipl = QgsPalLayerSettings()
ipl.fieldName = "CASE WHEN \"adcode\" IN (440000, 360000) THEN \"name\" END"
ipl.isExpression = True
ipl.setFormat(text_format(6.5, "#333333", buffer=True))
ipl.placement = QgsPalLayerSettings.OverPoint
ipl.centroidInside = True
in_prov.setLabeling(QgsVectorLayerSimpleLabeling(ipl))
in_prov.setLabelsEnabled(True)
in_basin = vlayer("basin", "研究区")
single(in_basin, QgsFillSymbol.createSimple(
    {"color": "#c51b7d", "outline_color": "#7a0177", "outline_width": "0.2"}))
for lyr in (in_prov, in_basin):
    project.addMapLayer(lyr)

# ---------- 版面 A4 横向 ----------
layout = QgsPrintLayout(project)
layout.initializeDefaults()
layout.setName("A4横向_东江流域概况")
layout.pageCollection().page(0).setPageSize("A4", QgsLayoutItemPage.Landscape)
W, H, M = 297, 210, 10

title = QgsLayoutItemLabel(layout)
title.setText("东江流域研究区概况图")
title.setTextFormat(text_format(16, bold=True))
title.attemptMove(QgsLayoutPoint(M, 7))
title.attemptResize(QgsLayoutSize(W - 2 * M, 10))
title.setHAlign(Qt.AlignHCenter)
layout.addLayoutItem(title)

MX, MY, MW, MH = M + 6, 22, 178, 176  # 主图（左侧留出纬度注记）
mp = QgsLayoutItemMap(layout)
mp.attemptMove(QgsLayoutPoint(MX, MY))
mp.attemptResize(QgsLayoutSize(MW, MH))
mp.setCrs(CRS)
mp.setLayers([pnames, seats, river_names, basin, rivers, lakes, provinces, counties, sea, hs, dem])
ext = basin.extent()
cx, cy = ext.center().x(), ext.center().y()
h = ext.height() * 1.06
w = h * MW / MH
mp.setExtent(QgsRectangle(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
mp.setScale(round(mp.scale() / 50000) * 50000)  # 取整比例尺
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
mp.updateBoundingRect()  # 让图框外的经纬度注记不被裁掉

# 指北针（左上，流域西北侧空白处）
na = QgsLayoutItemPicture(layout)
na.setPicturePath(os.path.join(QgsApplication.pkgDataPath(), "svg", "arrows", "NorthArrow_02.svg"))
na.attemptMove(QgsLayoutPoint(MX + 5, MY + 5))
na.attemptResize(QgsLayoutSize(10, 14))
na.setLinkedMap(mp)
na.setNorthMode(QgsLayoutItemPicture.TrueNorth)
layout.addLayoutItem(na)

# 比例尺（右下，海域一侧）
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

# ---------- 右栏：区位插图 ----------
RX = MX + MW + 6
RW = W - M - RX
IH = 66
inset = QgsLayoutItemMap(layout)
inset.attemptMove(QgsLayoutPoint(RX, MY))
inset.attemptResize(QgsLayoutSize(RW, IH))
inset.setCrs(CRS)
inset.setLayers([in_basin, in_prov])
iext = QgsRectangle(20000, 2320000, 1020000, 3300000)  # 约 109–119°E，21–29.5°N（东伪偏移 500 km）
ih = iext.height()
iw = ih * RW / IH
icx = iext.center().x()
inset.setExtent(QgsRectangle(icx - iw / 2, iext.yMinimum(), icx + iw / 2, iext.yMaximum()))
inset.setBackgroundColor(QColor(SEA))
inset.setFrameEnabled(True)
inset.setFrameStrokeWidth(QgsLayoutMeasurement(0.3))
layout.addLayoutItem(inset)
it = QgsLayoutItemLabel(layout)
it.setText("研究区位置")
it.setTextFormat(text_format(7.5, bold=True))
it.attemptMove(QgsLayoutPoint(RX + 1.5, MY + 1))
it.attemptResize(QgsLayoutSize(20, 5))
it.setBackgroundEnabled(True)
it.setBackgroundColor(QColor(255, 255, 255, 220))
layout.addLayoutItem(it)

# ---------- 右栏：图例 ----------
legend = QgsLayoutItemLegend(layout)
legend.setLinkedMap(mp)
legend.setAutoUpdateModel(False)
root = legend.model().rootGroup()
root.clear()
for lyr, label in ((seats, None), (rivers, None), (lakes, None), (basin, None),
                   (provinces, None), (counties, None), (dem, "高程（m）")):
    root.addLayer(lyr)
    node = root.findLayer(lyr.id())
    if label:
        node.setCustomProperty("legend/title-label", label)
        QgsLegendRenderer.setNodeLegendStyle(node, QgsLegendStyle.Subgroup)
    else:
        QgsLegendRenderer.setNodeLegendStyle(node, QgsLegendStyle.Hidden)
        if lyr.renderer().type() == "singleSymbol":
            node.setCustomProperty("legend/label-0", lyr.name())
            node.setName(lyr.name())
            node.setUseLayerName(True)
dem_node = root.findLayer(dem.id())
QgsMapLayerLegendUtils.setLegendNodeOrder(dem_node, list(range(1, len(ELEV_CLASSES) + 1)))
for lyr in (basin, dem):
    legend.model().refreshLayerLegend(root.findLayer(lyr.id()))
legend.setTitle("图  例")
legend.rstyle(QgsLegendStyle.Title).setTextFormat(text_format(9, bold=True))
legend.rstyle(QgsLegendStyle.Subgroup).setTextFormat(text_format(7.5, bold=True))
legend.rstyle(QgsLegendStyle.SymbolLabel).setTextFormat(text_format(7))
legend.rstyle(QgsLegendStyle.Subgroup).setMargin(QgsLegendStyle.Top, 1.5)
legend.rstyle(QgsLegendStyle.Symbol).setMargin(QgsLegendStyle.Top, 0.9)
legend.setSymbolWidth(7)
legend.setSymbolHeight(3.2)
legend.setBackgroundEnabled(False)
legend.setFrameEnabled(False)
legend.refresh()
legend.attemptMove(QgsLayoutPoint(RX, MY + IH + 3))
layout.addLayoutItem(legend)

# ---------- 右栏：说明 ----------
note = QgsLayoutItemLabel(layout)
note.setText(
    "流域范围：石龙以上，面积约 28 500 km²（HydroBASINS 计算）\n"
    "数据来源：流域边界 HydroBASINS v1c；河网 HydroRIVERS v1.0；"
    "水库 HydroLAKES v1.0；高程 Copernicus GLO-90 DEM；行政区划 阿里云 DataV.GeoAtlas\n"
    "投影：CGCS2000 / 3度带高斯-克吕格投影（中央经线 114°E，EPSG:4547）")
note.setTextFormat(text_format(6, "#404040"))
note.setMode(QgsLayoutItemLabel.ModeFont)
note.attemptResize(QgsLayoutSize(RW, 26))
note.attemptMove(QgsLayoutPoint(RX, MY + MH - 26))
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
pdf.textRenderFormat = Qgis.TextRenderFormat.AlwaysText if hasattr(Qgis, "TextRenderFormat") else 1
r2 = exp.exportToPdf(os.path.join(OUT, f"{NAME}_A4.pdf"), pdf)
svg = QgsLayoutExporter.SvgExportSettings()
svg.dpi = 300
r3 = exp.exportToSvg(os.path.join(OUT, f"{NAME}_A4.svg"), svg)
project.write(os.path.join(HERE, f"{NAME}.qgz"))
print("map scale 1:%d, scale bar %.1f mm; legend bottom %.1f mm" % (
    mp.scale(), sb.rect().width(), legend.pos().y() + legend.rect().height()))
print("export results (0 = ok):", r1, r2, r3)
