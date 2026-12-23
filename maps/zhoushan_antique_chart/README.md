# 舟山群岛：仿古海图

仿古风格海图：晕滃线表现山势，岸边画水纹线，配罗盘和经纬度边框，注记用繁体。竖版 4800×6200 像素。

## 文件
| 文件 | 说明 |
|---|---|
| `output/zhoushan_antique_chart_300dpi.png` / `.pdf` | 成品图（PDF 内为位图；效果是栅格绘制的，没有 SVG） |
| `output/zhoushan_antique_chart_preview.jpg` | 缩小的预览图 |
| `data/zhoushan_land.gpkg` | 图层 `land`：陆地范围，EPSG:4326 |
| `data/zhoushan_dem.tif` | 陆地高程 |
| `make_map.py` | 出图脚本 |
| `zhoushan_antique_chart.qgz` | QGIS 工程，只含数据图层，不含成品图的艺术效果 |

## 说明与局限
- **不能用于航海。** 图上没有水深，水纹线只是装饰。
- 岸线取自行政区划数据，填海区和港区不一定准确。洋山港西北侧有一段是港区行政范围，不是陆地，已去掉。
- 岛名和位置由人工标注，**没有逐个核对**。
- 投影为等距圆柱，在 30.2°N 处比例真实。

## 数据来源
- 高程：SRTM GL1 30 m（NASA/USGS），经 [south-china-4prov-dem-30m](https://github.com/A-A-RON01/south-china-4prov-dem-30m) 转存。
- 岸线：阿里云 DataV.GeoAtlas（WGS84 转换版），转存来源同上。

> ⚠️ **地图审核**：本图不是带审图号的标准地图。公开发表前须改用自然资源部标准地图服务（http://bzdt.ch.mnr.gov.cn）的底图并核对审图要求。

## 重新运行
依赖 `numpy scipy opencv-python numba rasterio pyproj shapely geopandas pyogrio pillow` 和 Noto CJK 字体，约需 8 GB 内存。
```bash
export MAP_WORK=/tmp/map_work; mkdir -p $MAP_WORK/data $MAP_WORK/k; cd $MAP_WORK
curl -fL -o data/dem.tif https://github.com/A-A-RON01/south-china-4prov-dem-30m/releases/download/v1.0/gd_gx_fj_zj_plus200km_srtm_30m.tif   # 1 GB
curl -fL -o data/counties.geojson https://raw.githubusercontent.com/A-A-RON01/south-china-4prov-dem-30m/HEAD/boundaries/geojson_wgs84/counties/all_counties.geojson
cd -
python3 make_map.py
```
