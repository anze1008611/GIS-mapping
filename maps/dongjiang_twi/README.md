# 东江流域地形湿度指数（TWI）分布图

用 WhiteboxTools 从 90 m DEM 计算东江流域（石龙以上）的地形湿度指数（Topographic Wetness Index，TWI）。A4 横向，300 dpi。

## 文件
| 文件 | 说明 |
|---|---|
| `output/dongjiang_twi_A4_300dpi.png` / `_A4.pdf` | 专题图 |
| `data/twi.tif` | 地形湿度指数 TWI（无量纲），水库库面为无数据 |
| `data/sca.tif` | 单位汇水面积 a（m²/m，D∞ 流向） |
| `data/slope.tif` | 坡度 β（度） |
| `data/twi_stats.csv` | TWI 统计（均值、标准差、分位数） |
| `compute_twi.py` | WhiteboxTools 计算脚本 |
| `make_map.py`、`dongjiang_twi.qgz` | 出图脚本和 QGIS 工程 |

栅格都是 GeoTIFF（DEFLATE 压缩），90 m 分辨率，已裁到流域范围，无数据值 −9999，坐标系 CGCS2000 / 3 度带高斯-克吕格 114°E（EPSG:4547）。

没有导出 SVG：图面主体是栅格，SVG 只会把整幅图片嵌进去，体积大又不能编辑，用 PDF 即可。

## 什么是 TWI
TWI = ln(a / tanβ)

- a：单位汇水面积，即流经某处单位等高线长度的上游汇水面积（m²/m）。
- β：坡度。

上游汇水多、坡度缓的地方 TWI 大，水容易聚集，土壤偏湿；山脊、陡坡 TWI 小，偏干。TWI 常用于土壤湿度、产流（TOPMODEL）、湿地分布、滑坡易发性等研究。

## 计算步骤（WhiteboxTools 2.4）
| 步骤 | 工具 | 说明 |
|---|---|---|
| 1 | `BreachDepressionsLeastCost` | 用最小代价开挖消除 DEM 中的洼地（搜索距离 100 个栅格，开挖不了的再填平）。比单纯填洼对地形改动小 |
| 2 | `DInfFlowAccumulation` | D∞ 流向（Tarboton, 1997），输出单位汇水面积 a。D∞ 允许水流分到两个相邻栅格，坡面上的结果比 D8 平滑 |
| 3 | `Slope` | 坡度（度） |
| 4 | `WetnessIndex` | TWI = ln(a / tanβ) |
| 5 | GDAL | 用 GRASS 提取的流域边界（`../dongjiang_stream_network`）裁剪；HydroLAKES 水库范围设为无数据 |

整个 DEM 先算汇流再裁剪，保证流域边缘的汇水面积完整。

## 结果
- 流域内有效栅格 3 266 140 个（约 26 455 km²，不含水库库面）。
- TWI 范围 2.9–33.7，均值 7.9，中位数 7.1，标准差 2.3；5%、95% 分位数分别为 5.7、12.7。

| TWI | 面积（km²） | 占比 |
|---|---|---|
| < 6 | 3 467 | 13.1% |
| 6 – 7 | 8 935 | 33.8% |
| 7 – 8 | 5 324 | 20.1% |
| 8 – 10 | 5 092 | 19.2% |
| 10 – 12 | 1 946 | 7.4% |
| 12 – 15 | 1 166 | 4.4% |
| ≥ 15 | 526 | 2.0% |

分级方法：参考分位数（p5≈5.7、中位数≈7.1、p95≈12.7）人工取整断点。配色 ColorBrewer YlGnBu 7 级（黄＝干，深蓝＝湿），对色盲读者友好。

TWI 高值集中在东江干流河谷（河源—惠州）、西枝江下游和惠州—东莞一带平原；山区以 6–8 为主，河谷呈细长的高值带。

## 局限
- TWI 只反映地形对水分分布的影响，没有考虑降水、土壤、植被和地下水，是"潜在"湿度，不是实测土壤含水量。
- 结果依赖 DEM 分辨率：分辨率越高，a 越小、坡度越大，TWI 整体会变化。不同研究的 TWI 数值只能在相同分辨率和算法下比较。
- 平原区坡度接近 0 时 tanβ 很小，TWI 会偏大；下游平原的堤防、渠道在 90 m DEM 里也体现不出来。
- Copernicus DEM 是数字表面模型（DSM），城市建筑和森林冠层会抬高地表，对坡度有一定影响。

## 数据来源
- 高程：Copernicus GLO-90 DEM（90 m），见 `../dongjiang_basin_study_area/data/dem_4547.tif`。
- 流域边界：GRASS GIS 提取，见 `../dongjiang_stream_network`。
- 水库：HydroLAKES v1.0；河流名称：HydroRIVERS v1.0；行政区划：阿里云 DataV.GeoAtlas。底图图层直接读取 `../dongjiang_basin_study_area/data/`。

> ⚠️ **地图审核**：行政区划边界来自阿里云 DataV.GeoAtlas，不是带审图号的标准地图。作业使用一般没有问题；若要公开发表，须改用自然资源部标准地图服务（http://bzdt.ch.mnr.gov.cn）的底图并送审。

## 重新运行
```bash
pip install whitebox
# 从 https://www.whiteboxgeo.com/download-whiteboxtools/ 下载 Linux 版并解压
WBT_DIR=<解压目录>/WhiteboxTools_linux_amd64/WBT /usr/bin/python3.12 compute_twi.py
QT_QPA_PLATFORM=offscreen /usr/bin/python3.12 make_map.py
```
