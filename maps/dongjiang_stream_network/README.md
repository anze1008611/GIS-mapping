# 东江流域河网提取图（基于 GRASS GIS）

用 GRASS GIS 从 90 m DEM 自动提取东江流域（石龙以上）的河网和流域边界，并按 Strahler 法分级。A4 横向，300 dpi。

## 文件
| 文件 | 说明 |
|---|---|
| `output/dongjiang_stream_network_A4_300dpi.png` / `_A4.pdf` / `_A4.svg` | 专题图 |
| `shp/dongjiang_streams.shp` | 提取的河网（线），字段见下表 |
| `shp/dongjiang_basin_grass.shp` | GRASS 划出的流域边界（面），字段 `area_km2` 为面积 |
| `data/stream_network.gpkg` | 同上数据的 GeoPackage 版，另有出口点图层 `outlet` |
| `data/stream_stats.csv` | 各级河流的河段数和长度 |
| `extract_streams.py` | GRASS 处理脚本 |
| `make_map.py`、`dongjiang_stream_network.qgz` | 出图脚本和 QGIS 工程 |

shp 要连同同名的 `.dbf .shx .prj .cpg` 一起使用。坐标系都是 CGCS2000 / 3 度带高斯-克吕格 114°E（EPSG:4547）。

### `dongjiang_streams.shp` 字段
| 字段 | 含义 |
|---|---|
| `seg_id` | 河段编号（两个汇流点之间为一段） |
| `strahler` | Strahler 河流等级（1–6） |
| `down_id` | 下游河段编号（0 表示流出流域） |
| `length_km` | 河段长度（km） |

## 处理步骤（GRASS GIS 8.3）
| 步骤 | 模块 | 说明 |
|---|---|---|
| 1 | `r.in.gdal` | 导入 DEM |
| 2 | `r.watershed` | 计算汇流累积量。内部用 A* 最小代价搜索穿过洼地，不需要先填洼 |
| 3 | `r.stream.extract` | 集水面积 ≥ 10 km²（1 235 个 90 m 栅格）的栅格定为河道，输出河网和 D8 流向 |
| 4 | `r.water.outlet` | 以石龙为出口，沿 D8 流向反查，划出流域范围 |
| 5 | Python（numpy） | 按 Strahler 法分级：源头河段为 1 级；两条同级河流汇合后升一级，不同级汇合取较高一级 |
| 6 | `r.to.vect`、`v.out.ogr` | 栅格转矢量，用流域边界裁剪河网，导出 |

出口位置取 HydroRIVERS 东江干流最下游一段的终点（石龙附近），在 3 km 范围内找汇流累积量最大的河道栅格作为出口。

Strahler 分级本可用 GRASS 扩展模块 `r.stream.order` 完成，但扩展模块需要联网安装，这里改用脚本根据河段的上下游关系计算，结果相同。

## 结果
| 等级 | 河段数 | 长度（km） |
|---|---|---|
| 1 级 | 876 | 3 413 |
| 2 级 | 402 | 1 634 |
| 3 级 | 220 | 920 |
| 4 级 | 105 | 403 |
| 5 级 | 91 | 273 |
| 6 级 | 51 | 200 |
| 合计 | 1 745 | 6 844 |

- 流域面积 26 882 km²，河网密度 0.25 km/km²。河网密度取决于提取阈值，阈值越小数值越大，比较时要用同一阈值。
- 和 HydroBASINS 的流域范围（28 534 km²，见 `../dongjiang_basin_study_area`）相比，少了约 1 440 km²，主要是西侧增江流域。增江在石龙下游才汇入东江北干流，不属于石龙以上；HydroBASINS 的流域单元较粗，把它算了进去。所以本图的流域范围更接近石龙站的实际集水范围。
- 6 级干流从新丰江汇入后开始，经河源、惠州到石龙。

## 局限
- 下游东莞、惠州一带是平原，地势平坦，又有堤防、运河，DEM 推算的流向在这些地方不一定和实际河道一致。
- 河网是按地形推算的"潜在河道"，集水面积够大但实际没有常年水流的沟谷也会被当成河流，阈值的选择会影响 1、2 级河流的数量。
- 新丰江、枫树坝等水库的库面在 DEM 中是平的，库区内河道线是推算出来的。
- 90 m DEM 对小沟谷的刻画有限，需要更细的河网时应使用 30 m 或更高分辨率的 DEM。

## 数据来源
- 高程：Copernicus GLO-90 DEM（90 m），重投影到 EPSG:4547，见 `../dongjiang_basin_study_area/data/dem_4547.tif`。
- 水库：HydroLAKES v1.0；河流名称：HydroRIVERS v1.0；行政区划：阿里云 DataV.GeoAtlas；晕渲由 DEM 生成。这些底图图层直接读取 `../dongjiang_basin_study_area/data/`，不另存一份。

> ⚠️ **地图审核**：行政区划边界来自阿里云 DataV.GeoAtlas，不是带审图号的标准地图。作业使用一般没有问题；若要公开发表，须改用自然资源部标准地图服务（http://bzdt.ch.mnr.gov.cn）的底图并送审。

## 重新运行
```bash
grass -c EPSG:4547 /tmp/grassdb/dongjiang -e
grass /tmp/grassdb/dongjiang/PERMANENT --exec /usr/bin/python3.12 extract_streams.py
QT_QPA_PLATFORM=offscreen /usr/bin/python3.12 make_map.py
```
修改 `extract_streams.py` 中的 `THRESHOLD_KM2` 可以换提取阈值。
