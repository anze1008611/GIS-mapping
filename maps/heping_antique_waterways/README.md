# 和平县旧时水运图（仿古版）

[`heping_old_waterways`](../heping_old_waterways) 的仿古重绘版：旧纸底，晕滃线描山，县界手工设色，罗盘和经纬度边框，注记用繁体。地形和县内河道换成了 30 m 数据。横向，5660×4740 像素。

![预览](output/heping_antique_waterways_preview.jpg)

## 文件
| 文件 | 说明 |
|---|---|
| `output/heping_antique_waterways_300dpi.png` / `.jpg` / `.pdf` | 成品图（效果是栅格绘制的，PDF 内为位图，没有 SVG） |
| `output/heping_antique_waterways_preview.jpg` | 缩小的预览图 |
| `data/heping_waterways_30m.gpkg` | 图层：`old_routes` 旧航道、`old_ports` 旧港口、`rivers` 河网（字段 `up_km2` 为集水面积）、`water` 水面、`county` 县界、`towns` 乡镇、`guangdong_cities` 与 `dongjiang_overview`（区位小图用），EPSG:4547 |
| `data/dem_30m_4547.tif` | 高程，30 m |
| `prepare_data.py` / `extract_streams.sh` / `make_map.py` / `make_qgis_project.py` | 整理数据、GRASS 提取河道、出图、生成 QGIS 工程 |
| `heping_antique_waterways.qgz` | QGIS 工程，只含数据图层，不含成品图的艺术效果 |

## 说明与局限
- **"仿古"只是画风。** 这是 2026 年用现代数据绘制的图，不是历史地图；纸张污渍、折痕、帆船都是装饰。
- **河道是按地形推算的。** 用 GRASS 从 30 m 高程提取，山区河谷较可靠，平坦处和实际河道可能有出入，也不代表几十年前的河道。
- **河宽不按比例。** 航道线为了醒目画粗了。
- **港口是估定的位置。** 合水港取和平河与浰江汇合处，林寨港取离镇区最近的河段，东水港取浰江河口，没有找到老码头的坐标。
- **贝墩水通航终点为约略位置。** 资料只说雨季可通到南坝（属贝墩镇）。
- **停航时间有出入。** 同一篇报道既说 1970 年后浰江全程不能通航，又说 1974 年前后仍有东水到林寨的客运，图上写作"陆续停航"。
- 乡镇点缺青州镇（原始数据没有坐标）。
- 投影：CGCS2000 3 度带高斯-克吕格，中央经线 114°E（EPSG:4547）。

## 数据来源
- 高程：SRTM GL1 30 m（NASA/USGS），经 [south-china-4prov-dem-30m](https://github.com/A-A-RON01/south-china-4prov-dem-30m) 转存。
- 河道：由上述高程用 GRASS GIS `r.watershed`、`r.stream.extract` 提取，阈值约 4 km²，图上只画集水面积 9 km² 以上的。
- 水运史实、东江水面、县界、乡镇点、区位小图：同 [`heping_old_waterways`](../heping_old_waterways/README.md#数据来源)。

> ⚠️ **地图审核**：本图不是带审图号的标准地图。公开发表前须改用自然资源部标准地图服务（http://bzdt.ch.mnr.gov.cn）的底图并核对审图要求。

## 重新运行
依赖 `numpy scipy opencv-python rasterio geopandas pyproj pillow` 和 Noto CJK 字体。`data/` 已备好，直接出图：
```bash
python3 make_map.py
QT_QPA_PLATFORM=offscreen /usr/bin/python3.12 make_qgis_project.py
```
要从原始数据重做 `data/`（另需 GRASS GIS）：
```bash
export MAP_WORK=/tmp/map_work; mkdir -p $MAP_WORK
curl -fL -o $MAP_WORK/dem.tif https://github.com/A-A-RON01/south-china-4prov-dem-30m/releases/download/v1.0/gd_gx_fj_zj_plus200km_srtm_30m.tif   # 1 GB
python3 prepare_data.py dem
grass -c EPSG:4547 $MAP_WORK/gdb -e && grass $MAP_WORK/gdb/PERMANENT --exec bash extract_streams.sh
python3 prepare_data.py
```
