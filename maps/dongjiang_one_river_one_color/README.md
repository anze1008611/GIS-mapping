# 一水一色：东江支流水量图

水彩风格的流域海报。博罗以上八条支流各用一种颜色，颜色沿干流一路带到博罗，水量越大，色带越宽。竖版 3:4，4800×6400 像素，300 dpi 约 40×54 cm。做法参考了科罗拉多河上游海报 *Every River a Pigment*。

## 文件
| 文件 | 说明 |
|---|---|
| `output/dongjiang_one_river_one_color_300dpi.png` / `.pdf` | 成品图（PDF 内为位图；水彩效果是栅格绘制的，没有 SVG） |
| `data/one_river_one_color.gpkg` | 图层 `basins`（支流流域面）、`streams`（集水面积 > 5 km² 的河网线），EPSG:4547 |
| `data/tributary_flow.csv` | 各支流面积、流量、占比 |
| `dongjiang_one_river_one_color.qgz` | QGIS 工程，含上面两个图层，可自行改色；不含水彩效果和色带 |
| `scripts/` | 处理和出图脚本 |

## 结果
| 支流 | 流域面积（km²） | 年均流量（m³/s） | 占博罗断面 |
|---|---|---|---|
| 新丰江 | 5 818 | 195.4 | 25% |
| 西枝江（不含淡水河） | 2 983 | 97.6 | 13% |
| 寻乌水 | 2 775 | 67.9 | 9% |
| 贝岭水 | 2 321 | 59.1 | 8% |
| 秋香江 | 1 675 | 55.2 | 7% |
| 浰江 | 1 715 | 49.9 | 6% |
| 公庄河 | 1 255 | 43.8 | 6% |
| 淡水河 | 1 128 | 38.3 | 5% |
| 其他小溪流（未上色） | 5 799 | 165.3 | 21% |

博罗以上流域面积 25 469 km²，HydroRIVERS 同一断面为 25 396 km²，相差 0.3%。

## 处理步骤
1. 30 m DEM 重采样到 90 m（取下四分位，保留峡谷河道）。
2. 高程 60 m 以下的平原按 HydroRIVERS 干流线降低高程，纠正流向；其余地区不改。
3. 优先队列法填洼，D8 流向，计算汇流累积，划分支流流域。
4. 色带宽度按 HydroRIVERS 支流河口流量线性换算；支流内部的宽度随集水面积变化。

## 局限
- 流量是模型算出的多年平均天然流量，**不是水文站实测值**，论文引用应换成水文年鉴数据。
- 干流线形做了平滑，支流汇入位置有几公里偏差（如新丰江在河源处）；色带宽度不代表河宽。
- SRTM 是地表模型，含植被和建筑影响。
- 成品图用 UTM 50N（EPSG:32650）投影，`data/` 中的图层用 EPSG:4547。

## 数据来源
- 高程：SRTM GL1 30 m（NASA/USGS），经 [south-china-4prov-dem-30m](https://github.com/A-A-RON01/south-china-4prov-dem-30m) 转存。
- 河网和流量：[HydroRIVERS v1.0](https://www.hydrosheds.org/products/hydrorivers)，Lehner & Grill (2013)，经 [EARTH-EYES](https://github.com/arnavkotnala/EARTH-EYES) 转存。
- 省界：阿里云 DataV.GeoAtlas。

> ⚠️ **地图审核**：省界不是带审图号的标准地图。公开发表前须改用自然资源部标准地图服务（http://bzdt.ch.mnr.gov.cn）的底图并核对审图要求。

## 重新运行
需要约 1.2 GB 下载和 8 GB 以上内存，依赖 `numpy scipy opencv-python numba rasterio pyproj geopandas pyogrio pillow`。
```bash
export DJ_WORK=/tmp/dongjiang_work
bash scripts/00_download.sh
for f in 01_flow 02_basins 03_paint 04_labels 05_export_layers; do python3 scripts/$f.py; done
QT_QPA_PLATFORM=offscreen /usr/bin/python3.12 scripts/06_qgis_project.py
```
