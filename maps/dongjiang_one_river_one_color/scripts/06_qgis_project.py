"""生成 QGIS 工程（流域按颜色分类，河网按集水面积变粗）。用 /usr/bin/python3.12 运行。"""
import os
from qgis.core import *
from qgis.PyQt.QtGui import QColor
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..');R=os.path.abspath(R)
QgsApplication.setPrefixPath("/usr",True);a=QgsApplication([],False);a.initQgis()
p=QgsProject.instance();p.setCrs(QgsCoordinateReferenceSystem("EPSG:4547"));p.setTitle("东江 一水一色")
g=R+'/data/one_river_one_color.gpkg'
b=QgsVectorLayer(g+'|layername=basins','支流流域','ogr');s=QgsVectorLayer(g+'|layername=streams','河网','ogr');assert b.isValid() and s.isValid()
b.setRenderer(QgsCategorizedSymbolRenderer('name',[QgsRendererCategory(f['name'],QgsFillSymbol.createSimple({'color':f['color'],'outline_style':'no'}),f['name']) for f in b.getFeatures()]));b.setOpacity(.75)
t=QgsPalLayerSettings();t.fieldName='name';b.setLabeling(QgsVectorLayerSimpleLabeling(t));b.setLabelsEnabled(True)
y=QgsLineSymbol.createSimple({'color':'#24405c'});y.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.PropertyStrokeWidth,QgsProperty.fromExpression('0.08+0.012*sqrt("up_km2")'));s.setRenderer(QgsSingleSymbolRenderer(y))
p.addMapLayer(b);p.addMapLayer(s);p.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(b.extent(),b.crs()))
assert p.write(R+'/dongjiang_one_river_one_color.qgz');print('ok',b.featureCount(),s.featureCount());a.exitQgis()
