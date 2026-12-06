"""美军在东亚及西太平洋地区的军事基地分布图 —— PyQGIS 无界面出图脚本（A4 横向）。

先运行 prepare_data.py 生成 data/us_bases_east_asia.gpkg，再运行：
    QT_QPA_PLATFORM=offscreen /usr/bin/python3.12 make_map.py
"""
import os

from qgis.core import (
    Qgis, QgsApplication, QgsCategorizedSymbolRenderer, QgsCoordinateReferenceSystem,
    QgsCoordinateTransform, QgsFeature, QgsFillSymbol, QgsGeometry, QgsLayoutExporter,
    QgsLayoutFrame, QgsLayoutItemAttributeTable, QgsLayoutItemLabel, QgsLayoutItemLegend,
    QgsLayoutItemMap, QgsLayoutItemMapGrid, QgsLayoutItemPage, QgsLayoutItemPicture,
    QgsLayoutItemScaleBar, QgsLayoutMeasurement, QgsLayoutPoint, QgsLayoutSize,
    QgsLayoutTableColumn, QgsLegendRenderer, QgsLegendStyle, QgsLineSymbol, QgsMarkerSymbol,
    QgsPalLayerSettings, QgsPointXY, QgsPrintLayout, QgsProject, QgsProperty, QgsRectangle,
    QgsRendererCategory, QgsRuleBasedRenderer, QgsSimpleLineCallout, QgsSingleSymbolRenderer,
    QgsTextBufferSettings, QgsTextFormat, QgsUnitTypes, QgsVectorFileWriter, QgsVectorLayer,
    QgsVectorLayerSimpleLabeling, QgsLayoutTable,
)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor, QFont

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "output")
GPKG = os.path.join(DATA, "us_bases_east_asia.gpkg")
NAME = "us_military_bases_east_asia"
FONT = "Noto Sans CJK SC"

# 投影：CGCS2000 椭球 + 阿尔伯斯等积圆锥投影（适合东亚—西太平洋这种中低纬、东西向展开的区域）
PROJ = ("+proj=aea +lat_0=0 +lon_0=123.5 +lat_1=10 +lat_2=40 +x_0=0 +y_0=0 "
        "+ellps=GRS80 +towgs84=0,0,0,0,0,0,0 +units=m +no_defs")
PROJ_TEXT = ("坐标系：2000 国家大地坐标系（CGCS2000）；投影：阿尔伯斯等积圆锥投影"
             "（中央经线 123.5°E，标准纬线 10°N、40°N）")

# 军种配色：ColorBrewer Dark2（对色盲读者友好的定性配色）+ 形状区分
SERVICES = [
    ("空军", "#1b9e77", "triangle", 3.2),
    ("海军", "#7570b3", "square", 2.6),
    ("陆军", "#d95f02", "circle", 2.8),
    ("海军陆战队", "#e7298a", "diamond", 3.2),
]
SEA = "#dce9f5"
BASELINE = "#e31a1c"

QgsApplication.setPrefixPath("/usr", True)
app = QgsApplication([], False)
app.initQgis()
CRS = QgsCoordinateReferenceSystem.fromProj(PROJ)
assert CRS.isValid() and CRS.mapUnits() == QgsUnitTypes.DistanceMeters, CRS.toProj()
CRS.saveAsUserCrs("CGCS2000 / Albers East Asia (CM 123.5E)")
WGS = QgsCoordinateReferenceSystem("EPSG:4490")
project = QgsProject.instance()
project.setCrs(CRS)
project.setTitle("美军在东亚及西太平洋地区的军事基地分布图")
project.setEllipsoid("GRS80")


def text_format(size, color="#000000", bold=False, italic=False, buffer=False, buf_size=0.6,
                spacing=0.0):
    f = QFont(FONT)
    f.setBold(bold)
    f.setItalic(italic)
    f.setLetterSpacing(QFont.AbsoluteSpacing, spacing)
    tf = QgsTextFormat()
    tf.setFont(f)
    tf.setSize(size)
    tf.setColor(QColor(color))
    if buffer:
        b = QgsTextBufferSettings()
        b.setEnabled(True)
        b.setSize(buf_size)
        b.setColor(QColor(255, 255, 255, 220))
        tf.setBuffer(b)
    return tf


def vlayer(name, title):
    lyr = QgsVectorLayer(f"{GPKG}|layername={name}", title, "ogr")
    assert lyr.isValid(), name
    return lyr


def single(lyr, sym):
    lyr.setRenderer(QgsSingleSymbolRenderer(sym))


def persist(mem, name):
    """内存图层写入 GeoPackage 再读回，保证 .qgz 重新打开时图层还在。"""
    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName = "GPKG"
    opts.layerName = name
    opts.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
    err = QgsVectorFileWriter.writeAsVectorFormatV3(mem, GPKG, project.transformContext(), opts)
    assert err[0] == QgsVectorFileWriter.NoError, err
    return vlayer(name, mem.name())


def label_points(name, title, items):
    """手工注记点图层：items = [(文字, 经度, 纬度, 类别)]。"""
    mem = QgsVectorLayer("Point?crs=EPSG:4490&field=name:string&field=kind:string", title, "memory")
    feats = []
    for txt, x, y, kind in items:
        f = QgsFeature(mem.fields())
        f.setGeometry(QgsGeometry.fromPointXY(QgsPointXY(x, y)))
        f.setAttributes([txt, kind])
        feats.append(f)
    mem.dataProvider().addFeatures(feats)
    return persist(mem, name)


# ---------- 图层 ----------
countries = vlayer("countries", "国家")
nine_dash = vlayer("nine_dash_line", "九段线")
baselines = vlayer("baselines", "我国领海基线")
lines = vlayer("shortest_lines", "基地至领海基线最短距离连线")
bases = vlayer("bases", "美军基地")

countries.setRenderer(QgsRuleBasedRenderer(QgsRuleBasedRenderer.Rule(None)))
root_rule = countries.renderer().rootRule()
for expr, fill, label in (("\"adm0_a3\" = 'CHN'", "#fbe8c8", "中国"), ("ELSE", "#f2f2f2", "其他国家和地区")):
    r = QgsRuleBasedRenderer.Rule(QgsFillSymbol.createSimple(
        {"color": fill, "outline_color": "#8c8c8c", "outline_width": "0.15"}), label=label)
    if expr == "ELSE":
        r.setIsElse(True)
    else:
        r.setFilterExpression(expr)
    root_rule.appendChild(r)

single(nine_dash, QgsLineSymbol.createSimple({"color": "#7f7f7f", "width": "0.45"}))
single(baselines, QgsLineSymbol.createSimple({"color": BASELINE, "width": "0.55"}))
single(lines, QgsLineSymbol.createSimple(
    {"color": "#404040", "width": "0.22", "line_style": "dash", "customdash": "1.2;0.8",
     "use_custom_dash": "1"}))

cats = []
for svc, color, shape, size in SERVICES:
    sym = QgsMarkerSymbol.createSimple({"name": shape, "color": color, "outline_color": "#ffffff",
                                        "outline_width": "0.25", "size": str(size)})
    # 所在国基地·美军轮驻使用：空心符号
    sym.symbolLayer(0).setDataDefinedProperty(
        sym.symbolLayer(0).PropertyFillColor,
        QgsProperty.fromExpression(f"CASE WHEN \"category\" LIKE '所在国%' THEN '#ffffff' ELSE '{color}' END"))
    sym.symbolLayer(0).setDataDefinedProperty(
        sym.symbolLayer(0).PropertyStrokeColor,
        QgsProperty.fromExpression(f"CASE WHEN \"category\" LIKE '所在国%' THEN '{color}' ELSE '#ffffff' END"))
    sym.symbolLayer(0).setDataDefinedProperty(
        sym.symbolLayer(0).PropertyStrokeWidth,
        QgsProperty.fromExpression("CASE WHEN \"category\" LIKE '所在国%' THEN 0.5 ELSE 0.25 END"))
    cats.append(QgsRendererCategory(svc, sym, svc))
bases.setRenderer(QgsCategorizedSymbolRenderer("service", cats))

# 基地注记：编号 + 名称 + 距离；相距很近的基地合并成一个编号注记，名称和距离见右侧列表
CLUSTER = {2: "②–⑤ 东京周边", 9: "⑨–⑪ 冲绳岛", 12: "⑫⑭ 乌山、汉弗莱斯营", 16: "⑮⑯ 关岛"}
HIDE = (3, 4, 5, 10, 11, 14, 15)
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳㉑㉒㉓㉔㉕㉖"
lab_expr = ("CASE " + " ".join(f"WHEN \"id\" = {k} THEN '{v}'" for k, v in CLUSTER.items())
            + " WHEN \"id\" IN (" + ",".join(map(str, HIDE)) + ") THEN NULL"
            + f" ELSE substr('{CIRCLED}', \"id\", 1) END")
bl = QgsPalLayerSettings()
bl.fieldName = lab_expr
bl.isExpression = True
bl.setFormat(text_format(6.5, "#1a1a1a", buffer=True, buf_size=0.7))
bl.placement = QgsPalLayerSettings.OrderedPositionsAroundPoint
bl.dist = 0.8
bl.displayAll = True
bl.priority = 10
bases.setLabeling(QgsVectorLayerSimpleLabeling(bl))
bases.setLabelsEnabled(True)

# 距离注记：沿最短距离连线标注（关东、冲绳、韩国、关岛只标一条）
ll = QgsPalLayerSettings()
ll.fieldName = ("CASE WHEN \"id\" IN (" + ",".join(map(str, HIDE)) + ") THEN NULL "
                "ELSE format_number(\"dist_km\", 0) || ' km' END")
ll.isExpression = True
ll.setFormat(text_format(5.5, "#b2182b", buffer=True, buf_size=0.6))
ll.placement = QgsPalLayerSettings.Line
ll.placementFlags = QgsPalLayerSettings.AboveLine | QgsPalLayerSettings.OnLine
ll.priority = 3
lines.setLabeling(QgsVectorLayerSimpleLabeling(ll))
# 相距很近的基地只画一条代表性的最短距离连线，避免连线挤在一起（shp 中保留全部连线）
lines.setSubsetString("\"id\" NOT IN (" + ",".join(map(str, HIDE)) + ")")
lines.setLabelsEnabled(True)

# 地理名称注记
geo = label_points("geo_labels", "地理名称", [
    ("中　国", 109.0, 31.5, "country"), ("日　本", 138.2, 37.0, "country"),
    ("韩国", 128.6, 35.9, "country"), ("朝鲜", 126.8, 40.2, "country"),
    ("菲律宾", 125.0, 12.0, "country"), ("越南", 106.0, 21.3, "country"),
    ("老挝", 102.6, 19.6, "country"), ("泰国", 101.3, 15.6, "country"),
    ("柬埔寨", 104.9, 12.8, "country"), ("马来西亚", 102.2, 4.4, "country"),
    ("马来西亚", 117.3, 5.7, "country"), ("印度尼西亚", 114.2, 0.2, "country"),
    ("新加坡", 103.85, 1.05, "small"), ("文莱", 114.7, 4.75, "small"),
    ("黄　海", 123.6, 35.6, "sea"), ("东　海", 125.5, 29.6, "sea"),
    ("南　海", 114.0, 13.8, "sea"), ("日本海", 134.5, 40.2, "sea"),
    ("菲律宾海", 132.5, 20.5, "sea"), ("太　平　洋", 141.0, 25.0, "ocean"),
    ("苏禄海", 120.4, 8.6, "sea_s"), ("泰国湾", 101.5, 10.0, "sea_s"),
    ("渤海", 120.0, 38.7, "sea_s"),
    ("台湾海峡", 119.3, 23.9, "strait"), ("巴士海峡", 120.7, 21.15, "strait"),
    ("对马海峡", 129.3, 34.5, "strait"), ("马六甲海峡", 100.6, 2.9, "strait"),
    ("台湾岛", 121.0, 23.6, "island"), ("海南岛", 109.7, 19.15, "island"),
    ("钓鱼岛", 123.45, 26.1, "island"), ("西沙群岛", 112.0, 16.9, "island"),
    ("东沙群岛", 116.75, 20.35, "island"), ("黄岩岛", 117.8, 14.75, "island"),
    ("南沙群岛", 114.3, 9.8, "island"), ("冲绳岛", 128.0, 27.0, "island"),
    ("吕宋岛", 120.6, 16.6, "island"), ("棉兰老岛", 125.0, 7.4, "island"),
    ("加里曼丹岛", 114.0, 2.0, "island"), ("九州", 130.8, 32.4, "island"),
    ("本州", 137.0, 35.6, "island"), ("北海道", 142.8, 43.4, "island"),
])
gl = QgsPalLayerSettings()
gl.fieldName = "name"
gl.placement = QgsPalLayerSettings.OverPoint
gl.displayAll = True
gl.setFormat(text_format(9, "#333333", bold=True, buffer=True))
gp = gl.dataDefinedProperties()
gp.setProperty(QgsPalLayerSettings.Size, QgsProperty.fromExpression(
    "CASE \"kind\" WHEN 'country' THEN 8.5 WHEN 'small' THEN 5.5 WHEN 'ocean' THEN 11 "
    "WHEN 'sea' THEN 8 WHEN 'sea_s' THEN 6.5 WHEN 'strait' THEN 5.5 ELSE 5.5 END"))
gp.setProperty(QgsPalLayerSettings.Color, QgsProperty.fromExpression(
    "CASE WHEN \"kind\" IN ('sea','sea_s','ocean','strait') THEN '#2b6a9e' ELSE '#333333' END"))
gp.setProperty(QgsPalLayerSettings.Bold, QgsProperty.fromExpression(
    "\"kind\" IN ('country','ocean')"))
gp.setProperty(QgsPalLayerSettings.Italic, QgsProperty.fromExpression(
    "\"kind\" IN ('sea','sea_s','ocean','strait')"))
gl.setDataDefinedProperties(gp)
geo.setLabeling(QgsVectorLayerSimpleLabeling(gl))
geo.setLabelsEnabled(True)
single(geo, QgsMarkerSymbol.createSimple({"size": "0", "outline_style": "no"}))

for lyr in (countries, nine_dash, baselines, lines, geo, bases):
    project.addMapLayer(lyr)

# ---------- 版面 A4 横向 ----------
layout = QgsPrintLayout(project)
layout.initializeDefaults()
layout.setName("A4横向_美军基地分布")
layout.pageCollection().page(0).setPageSize("A4", QgsLayoutItemPage.Landscape)
W, H = 297, 210

title = QgsLayoutItemLabel(layout)
title.setText("美军在东亚及西太平洋地区的军事基地分布图")
title.setTextFormat(text_format(15, bold=True))
title.attemptMove(QgsLayoutPoint(10, 6))
title.attemptResize(QgsLayoutSize(W - 20, 10))
title.setHAlign(Qt.AlignHCenter)
layout.addLayoutItem(title)

MX, MY, MW, MH = 17, 20, 172, 176
mp = QgsLayoutItemMap(layout)
mp.attemptMove(QgsLayoutPoint(MX, MY))
mp.attemptResize(QgsLayoutSize(MW, MH))
mp.setCrs(CRS)
mp.setLayers([bases, geo, lines, baselines, nine_dash, countries])
xf = QgsCoordinateTransform(WGS, CRS, project)
# 需要完整显示的范围：西到新加坡，东到关岛，北到三泽，南到赤道附近
need = QgsRectangle(102.6, -0.5, 146.6, 41.6)
ext = xf.transformBoundingBox(need)
cx, cy = ext.center().x(), ext.center().y()
k = max(ext.width() / MW, ext.height() / MH) * 1.02  # 同时容下东西和南北范围
w, h = MW * k, MH * k
mp.setExtent(QgsRectangle(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
mp.setBackgroundColor(QColor(SEA))
mp.setFrameEnabled(True)
mp.setFrameStrokeWidth(QgsLayoutMeasurement(0.3))
layout.addLayoutItem(mp)

grid = QgsLayoutItemMapGrid("经纬网", mp)
grid.setCrs(WGS)
grid.setIntervalX(10)
grid.setIntervalY(10)
grid.setStyle(QgsLayoutItemMapGrid.Solid)
grid.setLineSymbol(QgsLineSymbol.createSimple({"color": "#9fb6cc", "width": "0.12"}))
grid.setFrameStyle(QgsLayoutItemMapGrid.InteriorTicks)
grid.setFrameWidth(1.2)
grid.setAnnotationEnabled(True)
grid.setAnnotationFormat(QgsLayoutItemMapGrid.DecimalWithSuffix)
grid.setAnnotationPrecision(0)
grid.setAnnotationTextFormat(text_format(6, "#333333"))
grid.setAnnotationFrameDistance(0.8)
for side, show in ((QgsLayoutItemMapGrid.Left, QgsLayoutItemMapGrid.LatitudeOnly),
                   (QgsLayoutItemMapGrid.Right, QgsLayoutItemMapGrid.LatitudeOnly),
                   (QgsLayoutItemMapGrid.Bottom, QgsLayoutItemMapGrid.LongitudeOnly),
                   (QgsLayoutItemMapGrid.Top, QgsLayoutItemMapGrid.LongitudeOnly)):
    grid.setAnnotationDisplay(show, side)
    grid.setAnnotationPosition(QgsLayoutItemMapGrid.OutsideMapFrame, side)
for side in (QgsLayoutItemMapGrid.Left, QgsLayoutItemMapGrid.Right):
    grid.setAnnotationDirection(QgsLayoutItemMapGrid.Vertical, side)
mp.grids().addGrid(grid)
mp.updateBoundingRect()

na = QgsLayoutItemPicture(layout)
na.setPicturePath(os.path.join(QgsApplication.pkgDataPath(), "svg", "arrows", "NorthArrow_02.svg"))
na.attemptMove(QgsLayoutPoint(MX + MW - 15, MY + 4))
na.attemptResize(QgsLayoutSize(10, 14))
na.setLinkedMap(mp)
na.setNorthMode(QgsLayoutItemPicture.TrueNorth)
layout.addLayoutItem(na)

sb = QgsLayoutItemScaleBar(layout)
sb.setStyle("Single Box")
sb.setLinkedMap(mp)
sb.setUnits(QgsUnitTypes.DistanceKilometers)
sb.setUnitLabel("km")
sb.setUnitsPerSegment(250)
sb.setNumberOfSegments(4)
sb.setNumberOfSegmentsLeft(0)
sb.setHeight(1.5)
sb.setTextFormat(text_format(6.5))
layout.addLayoutItem(sb)
sb.update()
sb.resizeToMinimumWidth()
sb.attemptMove(QgsLayoutPoint(MX + MW - sb.rect().width() - 5, MY + MH - 11))

# ---------- 右栏：图例 ----------
RX = MX + MW + 8
RW = W - 8 - RX
legend = QgsLayoutItemLegend(layout)
legend.setLinkedMap(mp)
legend.setAutoUpdateModel(False)
lroot = legend.model().rootGroup()
lroot.clear()
hollow = QgsVectorLayer("Point?crs=EPSG:4490", "空心符号：所在国基地，美军轮驻使用", "memory")
single(hollow, QgsMarkerSymbol.createSimple(
    {"name": "circle", "color": "#ffffff", "outline_color": "#555555", "outline_width": "0.5",
     "size": "2.6"}))
solid = QgsVectorLayer("Point?crs=EPSG:4490", "实心符号：美军驻扎基地", "memory")
single(solid, QgsMarkerSymbol.createSimple(
    {"name": "circle", "color": "#555555", "outline_color": "#ffffff", "size": "2.6"}))
for lyr in (hollow, solid):
    project.addMapLayer(lyr, False)
entries = [(bases, "美军基地（按军种）", QgsLegendStyle.Subgroup), (solid, None, QgsLegendStyle.Hidden),
           (hollow, None, QgsLegendStyle.Hidden), (baselines, None, QgsLegendStyle.Hidden),
           (lines, None, QgsLegendStyle.Hidden), (nine_dash, None, QgsLegendStyle.Hidden),
           (countries, None, QgsLegendStyle.Hidden)]
for lyr, label, style in entries:
    lroot.addLayer(lyr)
    node = lroot.findLayer(lyr.id())
    QgsLegendRenderer.setNodeLegendStyle(node, style)
    if label:
        node.setCustomProperty("legend/title-label", label)
    if lyr.renderer().type() == "singleSymbol":
        node.setCustomProperty("legend/label-0", lyr.name())
    legend.model().refreshLayerLegend(node)
legend.setTitle("图  例")
legend.rstyle(QgsLegendStyle.Title).setTextFormat(text_format(8.5, bold=True))
legend.rstyle(QgsLegendStyle.Subgroup).setTextFormat(text_format(6.5, bold=True))
legend.rstyle(QgsLegendStyle.SymbolLabel).setTextFormat(text_format(6.2))
legend.rstyle(QgsLegendStyle.Symbol).setMargin(QgsLegendStyle.Top, 0.6)
legend.rstyle(QgsLegendStyle.Subgroup).setMargin(QgsLegendStyle.Top, 0.5)
legend.setColumnCount(2)
legend.setSplitLayer(True)
legend.setEqualColumnWidth(False)
legend.setColumnSpace(3)
legend.setSymbolWidth(5)
legend.setSymbolHeight(2.8)
legend.setBackgroundEnabled(False)
legend.setFrameEnabled(False)
legend.attemptMove(QgsLayoutPoint(RX, MY - 1))
legend.attemptResize(QgsLayoutSize(RW, 40))
legend.setResizeToContents(True)
layout.addLayoutItem(legend)
legend.refresh()
legend.adjustBoxSize()
legend_bottom = MY - 1 + legend.rect().height()

# ---------- 右栏：基地列表（编号、名称、距离） ----------
tt = QgsLayoutItemLabel(layout)
tt.setText("美军基地及至我国领海基线最短距离")
tt.setTextFormat(text_format(7.5, bold=True))
tt.attemptMove(QgsLayoutPoint(RX, legend_bottom + 1.5))
tt.attemptResize(QgsLayoutSize(RW, 5))
layout.addLayoutItem(tt)

table = QgsLayoutItemAttributeTable.create(layout)
table.setVectorLayer(bases)
cols = []
for field, head, width in (("substr('" + CIRCLED + "', \"id\", 1)", "编号", 7),
                           ("\"name_cn\"", "基地名称", 34), ("\"country\"", "国家/地区", 15),
                           ("format_number(\"dist_km\", 0)", "距离/km", 0)):
    c = QgsLayoutTableColumn(head)
    c.setAttribute(field)
    c.setWidth(width)
    c.setHAlignment(Qt.AlignLeft if head in ("基地名称", "国家/地区") else Qt.AlignHCenter)
    cols.append(c)
table.setColumns(cols)
table.setSortColumns([])
table.setFeatureFilter("1=1")
table.setHeaderTextFormat(text_format(6, bold=True))
table.setContentTextFormat(text_format(5.6))
table.setCellMargin(0.45)
table.setGridStrokeWidth(0.1)
table.setGridColor(QColor("#9e9e9e"))
table.setHorizontalGrid(True)
table.setVerticalGrid(False)
table.setMaximumNumberOfFeatures(100)
table.setWrapBehavior(QgsLayoutTable.TruncateText)
layout.addMultiFrame(table)
TY = legend_bottom + 7
frame = QgsLayoutFrame(layout, table)
frame.attemptMove(QgsLayoutPoint(RX, TY))
frame.attemptResize(QgsLayoutSize(RW, MY + MH - 28 - TY))
table.addFrame(frame)
table.refresh()

# ---------- 右栏：说明 ----------
note = QgsLayoutItemLabel(layout)
note.setMode(QgsLayoutItemLabel.ModeHtml)  # HTML 模式下中文可以正常自动换行
note.setText(
    f"<div style='font-family:\"{FONT}\"; font-size:5.4pt; color:#333; line-height:135%'>"
    "注：距离为基地坐标点至我国领海基线的椭球面（测地线）最短距离，图中虚线为最短距离连线"
    "（东京周边、冲绳岛、韩国乌山和关岛各画一条）。领海基线采用我国政府 1996、2012、2024 年声明公布的基点；"
    "台湾岛、东沙群岛部分采用台湾地区公布的基点。<br>"
    "数据来源：基地坐标 维基百科、Wikidata；领海基点 中华人民共和国政府领海基线声明（维基百科转录）；"
    "国界 Natural Earth 1:10m（中国视角版）；九段线 阿里云 DataV.GeoAtlas。<br>"
    + PROJ_TEXT + "<br>"
    "绘图人：____________　　制图日期：2026 年 12 月</div>")
note.attemptMove(QgsLayoutPoint(RX, MY + MH - 27))
note.attemptResize(QgsLayoutSize(RW, 27))
layout.addLayoutItem(note)

project.layoutManager().addLayout(layout)

# ---------- 导出 ----------
os.makedirs(OUT, exist_ok=True)
exp = QgsLayoutExporter(layout)
img = QgsLayoutExporter.ImageExportSettings()
img.dpi = 300
r1 = exp.exportToImage(os.path.join(OUT, f"{NAME}_A4_300dpi.png"), img)
r1b = exp.exportToImage(os.path.join(OUT, f"{NAME}_A4_300dpi.jpg"), img)
pdf = QgsLayoutExporter.PdfExportSettings()
pdf.dpi = 300
pdf.textRenderFormat = Qgis.TextRenderFormat.AlwaysText if hasattr(Qgis, "TextRenderFormat") else 1
r2 = exp.exportToPdf(os.path.join(OUT, f"{NAME}_A4.pdf"), pdf)
project.write(os.path.join(HERE, f"{NAME}.qgz"))
print("map scale 1:%d, legend bottom %.1f mm, table frame %.1f mm tall" % (
    mp.scale(), legend_bottom, frame.rect().height()))
print("export results (0 = ok):", r1, r1b, r2)
