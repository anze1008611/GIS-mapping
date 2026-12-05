# 东江流域研究区概况图

论文插图，A4 横向，300 dpi。主图表示流域边界、高程分层设色和晕渲、河网、主要水库、省界、县级区界和县（市、区）驻地；右上角是区位插图。

## 成果
| 文件 | 说明 |
|---|---|
| `output/dongjiang_basin_study_area_A4_300dpi.png` | 300 dpi 位图（3507×2480 像素） |
| `output/dongjiang_basin_study_area_A4.pdf` | PDF，已嵌入字体。矢量要素保持矢量，DEM 和晕渲为栅格 |
| `output/dongjiang_basin_study_area_A4.svg` | SVG，可在 Illustrator 或 Inkscape 中修改 |
| `dongjiang_basin_study_area.qgz` | QGIS 工程文件（QGIS 3.34+），用相对路径引用 `data/` |
| `prepare_data.py` | 数据预处理脚本（GDAL/OGR）：追踪流域、裁剪河网和水库、重投影 DEM、计算晕渲 |
| `make_map.py` | PyQGIS 出图脚本 |

## 数据
| 内容 | 来源 | 处理 |
|---|---|---|
| 流域边界 | HydroBASINS v1c，亚洲 12 级子流域（Lehner & Grill, 2013），https://www.hydrosheds.org | 从石龙镇所在子流域（HYBAS_ID 4120979930）沿 `NEXT_DOWN` 向上游追踪，共 218 个子流域，合并后面积 **28 534 km²** |
| 河网 | HydroRIVERS v1.0（Lehner & Grill, 2013） | 只画集水面积 ≥ 100 km² 的河段，按集水面积分 3 级线宽 |
| 水库 | HydroLAKES v1.0（Messager et al., 2016） | 画出流域内面积 ≥ 0.5 km² 的水面。按位置标注新丰江水库（Hylak_id 1491）、枫树坝水库（15513）和白盆珠水库（15550） |
| 高程 | Copernicus DEM GLO-90（© DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018，ESA 提供），https://registry.opendata.aws/copernicus-dem/ | 重投影为 90 m 栅格。分层设色只画流域内，晕渲铺满全图幅 |
| 行政区划 | 阿里云 DataV.GeoAtlas（`data/boundaries_datav/`，2026-12-05 下载） | 省界、县级区界。驻地坐标取 DataV 的 `center` 字段 |

**关于流域范围**：本图的流域出口取在**石龙**（东江干流进入三角洲河网的分汊点）。
文献常引用的东江流域面积 **35 340 km²**，还包括石龙以下的东江三角洲（东莞、深圳一带）。
HydroBASINS 追踪出的面积（28 534 km²）比博罗站以上的集水面积（25 325 km²）多出博罗至石龙之间的区间。
如果你的研究用博罗站或全流域（含三角洲）的口径，需要换出口或补充三角洲范围后重新出图。

**河流名称**：按支流汇入干流的位置（`prepare_data.py` 中的 `TRIBS`）对应名称。干流在定南水汇口（龙川合河坝）以上称寻乌水。
各支流的 HydroRIVERS 集水面积：新丰江 5 820、西枝江 4 104、定南水 2 393、浰江 1 734、秋香江 1 689、公庄河 1 268 km²。

**流域涉及的县级行政区**：标出流域内面积占比 ≥ 10% 的县区驻地（共 21 个）：
源城区、和平县、惠城区、东源县（100%）；博罗县、龙华区（95%）；坪山区（94%）；连平县（86%）；寻乌县（83%）；惠阳区（77%）；紫金县（75%）；惠东县（74%）；龙川县、定南县（72%）；新丰县（61%）；东莞市（47%）；龙岗区（40%）；安远县（27%）；兴宁市（12%）；盐田区、龙门县（10%）。
占比由 DataV 边界与 HydroBASINS 流域面求交计算，只作参考。

> ⚠️ 行政区划边界来自 DataV，**不是带审图号的标准地图**。区位插图也包含省级边界和海岸线。正式发表前请核对期刊和《地图管理条例》的审图要求；必要时改用自然资源部标准地图服务（http://bzdt.ch.mnr.gov.cn）的底图。

## 制图说明
- **高程分级**：人工取整断点，8 级：< 50、50–100、100–200、200–400、400–600、600–800、800–1 000、≥ 1 000 m。流域内高程 −40 至 1 466 m，均值 272 m。< 50 m 一级包含 DEM 在河谷和水面的少量负值。
- **配色**：高程用 ColorBrewer YlOrBr（去掉最浅一级），明度单调变化，对色盲读者友好，黑白打印也能区分高低。水系用 ColorBrewer Paired 的蓝色（#1f78b4 / #a6cee3）。流域边界用品红色（#c51b7d），与黄褐色地形和蓝色水系都能区分。
- **晕渲**：GDAL 多方向晕渲，Z 因子 1.5，以 45% 不透明度正片叠底。
- **投影**：CGCS2000 / 3 度带高斯-克吕格投影，中央经线 114°E（EPSG:4547）。主图比例约 1:1 750 000，经纬网间隔 30′。

## 重新出图
```bash
# 1. 下载原始数据到某个目录 RAW（约 1 GB）：
#    HydroBASINS  https://data.hydrosheds.org/file/HydroBASINS/standard/hybas_as_lev12_v1c.zip
#    HydroRIVERS  https://data.hydrosheds.org/file/HydroRIVERS/HydroRIVERS_v10_as_shp.zip
#    HydroLAKES   https://data.hydrosheds.org/file/hydrolakes/HydroLAKES_polys_v10_shp.zip
#    Copernicus GLO-90 分幅 N22–N25 × E113–E116，放到 RAW/dem/：
#    https://copernicus-dem-90m.s3.amazonaws.com/Copernicus_DSM_COG_30_N23_00_E114_00_DEM/Copernicus_DSM_COG_30_N23_00_E114_00_DEM.tif
#    解压后删除 .sbn/.sbx 空间索引文件（GDAL 读取时会报 “Inconsistent shape count for bin”）
/usr/bin/python3.12 prepare_data.py RAW
# 2. 出图
QT_QPA_PLATFORM=offscreen /usr/bin/python3.12 make_map.py
```
