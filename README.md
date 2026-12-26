# GIS制图

论文、报告级别的 GIS 专题图。每张图在 `maps/<主题>/` 下，有导出的图片（PNG / PDF / SVG）、QGIS 工程文件、源数据、出图脚本和 README（数据来源与制图说明）。

| 图 | 类型 | 版式 | 文件夹 |
|---|---|---|---|
| 广州市各区常住人口密度（2024 年） | 分级设色图 | A4 纵向 | [`maps/guangzhou_pop_density_2024`](maps/guangzhou_pop_density_2024) |
| 东江流域研究区概况图 | 研究区概况图（高程分层设色 + 晕渲、水系、行政区、区位插图） | A4 横向 | [`maps/dongjiang_basin_study_area`](maps/dongjiang_basin_study_area) |
| 东江流域河网提取图（基于 GRASS GIS） | 水文分析图（DEM 提取河网、流域，Strahler 分级，附 shp） | A4 横向 | [`maps/dongjiang_stream_network`](maps/dongjiang_stream_network) |
| 东江流域地形湿度指数（TWI）分布图 | 地形分析图（WhiteboxTools 计算 TWI，附 GeoTIFF） | A4 横向 | [`maps/dongjiang_twi`](maps/dongjiang_twi) |
| 一水一色：东江支流水量图 | 水彩风格流域海报（支流各一色，色带宽度表示流量） | 竖版 3:4 | [`maps/dongjiang_one_river_one_color`](maps/dongjiang_one_river_one_color) |
| 和平县旧时水运图 | 历史水运专题图（旧航道、内河港，地形晕渲底图） | A3 横向 | [`maps/heping_old_waterways`](maps/heping_old_waterways) |
| 和平县旧时水运图（仿古版） | 仿古风格水运图（晕滃线、手工设色，30 m 地形与河道） | 横向 | [`maps/heping_antique_waterways`](maps/heping_antique_waterways) |
| 长江：发光河网 | 河网艺术图（支流分色，线宽表示流量） | 横版 8:5 | [`maps/yangtze_glowing_network`](maps/yangtze_glowing_network) |
| 黄山：立体地形 | 三维地形渲染图 | 横版 4:3 | [`maps/huangshan_3d_relief`](maps/huangshan_3d_relief) |
| 舟山群岛：仿古海图 | 仿古风格海图（晕滃线、水纹线） | 竖版 | [`maps/zhoushan_antique_chart`](maps/zhoushan_antique_chart) |
| 美军在东亚及西太平洋地区的军事基地分布图 | 点分布专题图（含到我国领海基线的最短距离，附 shp） | A4 横向 | [`maps/us_military_bases_east_asia`](maps/us_military_bases_east_asia) |

## 预览

### 广州市各区常住人口密度（2024 年）
<img src="maps/guangzhou_pop_density_2024/output/guangzhou_pop_density_2024_A4_300dpi.png" width="420">

### 东江流域研究区概况图
<img src="maps/dongjiang_basin_study_area/output/dongjiang_basin_study_area_A4_300dpi.png" width="720">

### 东江流域河网提取图（基于 GRASS GIS）
<img src="maps/dongjiang_stream_network/output/dongjiang_stream_network_A4_300dpi.png" width="720">

### 东江流域地形湿度指数（TWI）分布图
<img src="maps/dongjiang_twi/output/dongjiang_twi_A4_300dpi.png" width="720">

### 一水一色：东江支流水量图
<img src="maps/dongjiang_one_river_one_color/output/dongjiang_one_river_one_color_300dpi.png" width="480">

### 和平县旧时水运图
<img src="maps/heping_old_waterways/output/heping_old_waterways_preview.jpg" width="720">

### 和平县旧时水运图（仿古版）
<img src="maps/heping_antique_waterways/output/heping_antique_waterways_preview.jpg" width="720">

### 长江：发光河网
<img src="maps/yangtze_glowing_network/output/yangtze_glowing_network_preview.jpg" width="720">

### 黄山：立体地形
<img src="maps/huangshan_3d_relief/output/huangshan_3d_relief_preview.jpg" width="720">

### 舟山群岛：仿古海图
<img src="maps/zhoushan_antique_chart/output/zhoushan_antique_chart_preview.jpg" width="480">

### 美军在东亚及西太平洋地区的军事基地分布图
<img src="maps/us_military_bases_east_asia/output/us_military_bases_east_asia_A4_300dpi.jpg" width="720">

## 注意
各图使用的行政区划边界来自阿里云 DataV.GeoAtlas、高德地图或 Natural Earth，**不是带审图号的标准地图**。正式发表前请核对审图要求，详见各图文件夹的 README。
