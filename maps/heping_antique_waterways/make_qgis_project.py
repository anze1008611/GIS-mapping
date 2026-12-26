"""生成 QGIS 工程。用 QT_QPA_PLATFORM=offscreen /usr/bin/python3.12 运行。"""
import os
from qgis.core import *
from qgis.PyQt.QtGui import QColor, QFont
R=os.path.dirname(os.path.abspath(__file__)); G=R+'/data/heping_waterways_30m.gpkg'
QgsApplication.setPrefixPath("/usr",True); a=QgsApplication([],False); a.initQgis()
p=QgsProject.instance(); p.setCrs(QgsCoordinateReferenceSystem("EPSG:4547")); p.setTitle("和平县旧时水运图（仿古版）")
def V(l,n):
    v=QgsVectorLayer(f'{G}|layername={l}',n,'ogr'); assert v.isValid(),l; return v
def lab(v,size,color,bold=False):
    s=QgsPalLayerSettings(); s.fieldName='name'; f=QgsTextFormat(); q=QFont('Noto Sans CJK SC'); q.setBold(bold); f.setFont(q); f.setSize(size); f.setColor(QColor(color)); b=QgsTextBufferSettings(); b.setEnabled(True); b.setSize(.8); b.setColor(QColor('#faf6ec')); f.setBuffer(b); s.setFormat(f); v.setLabeling(QgsVectorLayerSimpleLabeling(s)); v.setLabelsEnabled(True)
S=QgsSingleSymbolRenderer
dem=QgsRasterLayer(R+'/data/dem_30m_4547.tif','地形晕渲（SRTM 30 m）'); assert dem.isValid()
dem.setRenderer(QgsHillshadeRenderer(dem.dataProvider(),1,315,45)); dem.renderer().setZFactor(1.5); dem.renderer().setMultiDirectional(True); dem.setOpacity(.45)
riv=V('rivers','河网'); y=QgsLineSymbol.createSimple({'color':'#6fa9c4'}); y.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.PropertyStrokeWidth,QgsProperty.fromExpression('0.2+min(sqrt("up_km2")/60,1)')); riv.setRenderer(S(y))
wat=V('water','东江水面和水库（30 m）'); wat.setRenderer(S(QgsFillSymbol.createSimple({'color':'#0d4f7c','outline_color':'#0d4f7c','outline_width':'0.6'})))
rt=V('old_routes','旧航道'); L=QgsLineSymbol.createSimple
rt.setRenderer(QgsCategorizedSymbolRenderer('name',[QgsRendererCategory(n,L(d),n) for n,d in [('浰江（合水以下）',{'color':'#0d4f7c','width':'1.5'}),('县城至合水水路',{'color':'#2f86b5','width':'1'}),('贝墩水（雨季通航）',{'color':'#2f86b5','width':'1','line_style':'dash'}),('东江（枫树坝大坝以下）',{'color':'#0d4f7c','width':'1.8'})]]))
c=V('county','县界'); c.setRenderer(S(QgsFillSymbol.createSimple({'style':'no','outline_color':'#5a3d28','outline_width':'0.5','outline_style':'dash dot'})))
t=V('towns','乡镇'); t.setRenderer(S(QgsMarkerSymbol.createSimple({'name':'circle','color':'#fffdf7','outline_color':'#22323a','size':'2'}))); lab(t,9,'#22323a')
o=V('old_ports','旧内河港'); o.setRenderer(S(QgsMarkerSymbol.createSimple({'name':'circle','color':'#b23a2a','outline_color':'#ffffff','size':'4.5'}))); lab(o,12,'#b23a2a',True)
for v in (dem,riv,wat,rt,c,t,o): p.addMapLayer(v)
p.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(c.extent().buffered(6000),c.crs()))
assert p.write(R+'/heping_antique_waterways.qgz')
from qgis.PyQt.QtCore import QSize
s=QgsMapSettings(); s.setLayers([p.mapLayer(i) for i in p.mapLayers()] and [o,t,c,rt,wat,riv,dem]); s.setDestinationCrs(p.crs()); s.setExtent(c.extent().buffered(6000)); s.setOutputSize(QSize(1100,1000)); s.setBackgroundColor(QColor('white'))
if os.environ.get('PREVIEW'): j=QgsMapRendererParallelJob(s); j.start(); j.waitForFinished(); j.renderedImage().save(os.environ['PREVIEW'])
print('ok'); a.exitQgis()
