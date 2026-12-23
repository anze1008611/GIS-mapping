# 长江：发光河网

黑底亮线的长江流域河网图。八个支流水系各一种颜色，线越粗越亮，流量越大。横版 7200×4500 像素。

## 文件
| 文件 | 说明 |
|---|---|
| `output/yangtze_glowing_network_300dpi.png` / `.pdf` | 成品图（PDF 内为位图；效果是栅格绘制的，没有 SVG） |
| `output/yangtze_glowing_network_preview.jpg` | 缩小的预览图 |
| `data/yangtze_rivers.gpkg` | 图层 `rivers`：河道线，字段 `system`（水系）、`q_m3s`（流量）、`color`，EPSG:4326 |
| `make_map.py`、`basinbin.py`、`hydrorivers.py` | 出图脚本和数据读取 |
| `yangtze_glowing_network.qgz` | QGIS 工程，只含数据图层，不含成品图的艺术效果 |

## 支流河口流量
| 水系 | 年均流量（m³/s，约数） |
|---|---|
| 洞庭湖水系 | 6 370 |
| 鄱阳湖水系 | 5 980 |
| 嘉陵江 | 2 370 |
| 岷江（含大渡河） | 2 290 |
| 雅砻江 | 1 700 |
| 乌江 | 1 700 |
| 汉江 | 1 640 |
| 淮河 | 1 320 |

## 说明与局限
- 流量是模型算出的多年平均天然值，**不是水文站实测值**。只画流量不低于 1 m³/s 的河道。
- 水系按数据里的上下游关系逐段追溯归类。HydroRIVERS 把淮河接入长江（入江水道），图中照此画出。
- 数据中的干流终点在江苏境内，没有画到入海口。
- 线宽按流量的 0.36 次方缩放，不是河宽。成品图用阿尔伯斯等积圆锥投影（中央经线 105.5°E）。

## 数据来源
- [HydroRIVERS v1.0](https://www.hydrosheds.org/products/hydrorivers)，Lehner & Grill (2013)，经 [hydrorivers_v2](https://github.com/Kirman442/hydrorivers_v2) 和 [EARTH-EYES](https://github.com/arnavkotnala/EARTH-EYES) 转存。

> ⚠️ **地图审核**：本图不是带审图号的标准地图。公开发表前须改用自然资源部标准地图服务（http://bzdt.ch.mnr.gov.cn）的底图并核对审图要求。

## 重新运行
依赖 `numpy scipy opencv-python numba rasterio pyproj shapely geopandas pyogrio pillow` 和 Noto CJK 字体，约需 8 GB 内存。
```bash
export MAP_WORK=/tmp/map_work; mkdir -p $MAP_WORK/data $MAP_WORK/k; cd $MAP_WORK
K=https://raw.githubusercontent.com/Kirman442/hydrorivers_v2/HEAD/site/data/as
E=https://raw.githubusercontent.com/arnavkotnala/EARTH-EYES/HEAD/backend/data
curl -fL -o k/y.bin $K/jangtsekiang.bin; curl -fL -o k/yd.bin $K/jangtsekiang.detail.bin
curl -fL -o data/hr.bin $E/hydrorivers.bin; curl -fL -o data/hrg.bin $E/hydrorivers_geom.bin
cd -
python3 make_map.py
```
