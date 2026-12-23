# 黄山：立体地形

把黄山一带 44 km × 44 km 的地形渲染成立体模型，从南往北看。横版 6000×4500 像素。

## 文件
| 文件 | 说明 |
|---|---|
| `output/huangshan_3d_relief_300dpi.png` / `.pdf` | 成品图（PDF 内为位图；效果是栅格绘制的，没有 SVG） |
| `output/huangshan_3d_relief_preview.jpg` | 缩小的预览图 |
| `data/huangshan_dem_25m.tif` | 高程，25 m 格网，EPSG:32650 |
| `data/taiping_lake.tif` | 太平湖水面（1 为水），由高程中的平坦水面识别 |
| `prepare_data.py`、`render_3d.py`、`make_map.py` | 裁剪数据、渲染、加标注 |
| `huangshan_3d_relief.qgz` | QGIS 工程，只含数据图层，不含成品图的艺术效果 |

## 说明与局限
- 垂直方向放大 1.8 倍。颜色按海拔上色，不是真实地表颜色。
- 透视图，各处比例尺不同，不能量距离。
- 莲花峰位置与公开坐标（30°07′30″N，118°10′00″E）相符，高度 1864 m 取公开资料值；光明顶、天都峰的位置按高程图判读，**没有用坐标资料核对**。
- SRTM 会削低尖峰，数据里的最高点约 1820 m，低于实际高度。

## 数据来源
- 高程：SRTM GL1 30 m（NASA/USGS），经 [south-china-4prov-dem-30m](https://github.com/A-A-RON01/south-china-4prov-dem-30m) 转存。
- 山峰高度和坐标：[Wikipedia: Huangshan](https://en.wikipedia.org/wiki/Huangshan)。

## 重新运行
依赖 `numpy scipy opencv-python numba rasterio pyproj shapely geopandas pyogrio pillow` 和 Noto CJK 字体，约需 8 GB 内存。
```bash
export MAP_WORK=/tmp/map_work; mkdir -p $MAP_WORK/data $MAP_WORK/k; cd $MAP_WORK
curl -fL -o data/dem.tif https://github.com/A-A-RON01/south-china-4prov-dem-30m/releases/download/v1.0/gd_gx_fj_zj_plus200km_srtm_30m.tif   # 1 GB
cd -
python3 prepare_data.py && python3 render_3d.py && python3 make_map.py
```
