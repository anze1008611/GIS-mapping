# 美军在东亚及西太平洋地区的军事基地分布图

课程作业（题目一）：以世界行政区划图为底图，表示美军在亚洲（东亚—西太平洋）的主要军事基地，并注明各基地到我国领海基线的最短距离。A4 横向，300 dpi。

## 提交文件
| 文件 | 说明 |
|---|---|
| `output/us_military_bases_east_asia_A4_300dpi.jpg` | 专题图 JPG（3507×2480 像素） |
| `output/us_military_bases_east_asia_A4.pdf` | 专题图 PDF（矢量，嵌入字体） |
| `shp/us_bases_east_asia.shp` | **军事基地矢量数据**（点，26 个，CGCS2000 地理坐标 EPSG:4490，UTF-8 编码） |
| `shp/china_baselines.shp` | 我国领海基线（线） |
| `shp/shortest_lines.shp` | 各基地到领海基线的最短距离连线 |

提交时 shp 要连同同名的 `.dbf .shx .prj .cpg` 一起提交，缺一不可。

其他文件：`us_military_bases_east_asia.qgz`（QGIS 工程，可直接打开修改）、`prepare_data.py`（距离计算和数据整理）、`make_map.py`（出图）、`parse_baselines.py`（整理领海基点）、`data/`（源数据和中间数据）。

### `us_bases_east_asia.shp` 属性字段
| 字段 | 含义 |
|---|---|
| `id` | 编号（与图上 ①–㉖ 对应） |
| `name_cn` / `name_en` | 基地中文名 / 英文名 |
| `country` | 所在国家或地区 |
| `service` | 军种（空军、海军、陆军、海军陆战队） |
| `category` | 美军驻扎 / 所在国基地·美军轮驻使用 |
| `role` | 简要说明 |
| `lon` / `lat` | 经纬度 |
| `dist_km` / `dist_nmi` | 到我国领海基线的最短距离（千米 / 海里） |
| `near_bl` | 最近的领海基线段 |
| `dist_prc` | 只计我国政府已声明基线时的最短距离（不含台湾地区公布的基线） |
| `coord_src` | 坐标来源 |

## 数据来源
- **基地名录与坐标**：选取美军在日本、韩国、关岛的主要驻扎基地，以及菲律宾《加强防务合作协议》（EDCA）的 9 个场所和新加坡樟宜海军基地。坐标取自英文维基百科条目（API 查询，2026-12-06），维基百科没有坐标的取自 Wikidata。每个点的来源记在 `coord_src` 字段，查询结果存于 `data/wikipedia_snapshots/`。
  基地坐标是基地的代表点（通常是机场或营区中心），不是边界，距离按点计算。
- **我国领海基线**：
  - 《中华人民共和国政府关于中华人民共和国领海基线的声明》（1996-05-15）：大陆沿岸山东高角至峻壁角 49 个基点，以及西沙群岛 28 个基点。
  - 钓鱼岛及其附属岛屿领海基线声明（2012-09-10）。
  - 北部湾北部领海基线声明（2024-03-01）。
  - 黄岩岛领海基线声明（2024-11-10）。
  - 我国政府尚未公布台湾岛的领海基线。台湾岛、东沙群岛部分采用台湾地区 1999 年公布、2009 年修正的基点；`dist_prc` 字段给出不计这部分时的距离。
  - 南沙群岛、辽东半岛沿岸的领海基线尚未公布，图中没有。因此离南沙较近的巴拉望基地（⑲㉕），实际到南沙岛礁的距离比表中数值小。
  - 基点坐标转录自中文维基百科“中国领海基点”“中华民国领海基线”条目（网页快照存于 `data/wikipedia_snapshots/`），由 `parse_baselines.py` 整理成 `data/china_baseline_points.csv`。
- **国界**：Natural Earth 1:10m Admin 0 Countries，中国视角版（`ne_10m_admin_0_countries_chn`，https://www.naturalearthdata.com）。
- **九段线**：阿里云 DataV.GeoAtlas（`data/boundaries_datav/100000_full.json`）。

## 距离计算方法
领海基线是相邻基点之间的直线段。程序沿每段基线每 500 m 取一个点，在 CGCS2000（GRS80）椭球面上逐点计算测地线距离，取最小值，结果精度约 0.1 km。闭合的基线（西沙、钓鱼岛、黄岩岛、台湾岛等）首尾相连。计算用 Python `pyproj.Geod`，见 `prepare_data.py`。

部分结果（km）：普天间 321，嘉手纳 324（最近的是赤尾屿基线）；巴萨空军基地 284（黄岩岛基线）；群山 381，乌山 385（山东半岛沿岸基线）；佐世保 676；横须贺 1 539；关岛安德森 2 528。完整结果见 `data/us_bases_distance.csv`。

## 制图说明
- **坐标系**：2000 国家大地坐标系（CGCS2000）。
- **投影**：阿尔伯斯等积圆锥投影，中央经线 123.5°E，标准纬线 10°N、40°N。图幅南北跨度约 0°–42°N，适合用双标准纬线圆锥投影。
- **比例尺**：主图约 1:3 000 万。圆锥投影的比例尺随纬度略有变化，图上比例尺在标准纬线附近最准确。
- **符号**：形状和颜色表示军种（配色为 ColorBrewer Dark2，对色盲读者友好）；实心表示美军驻扎基地，空心表示所在国基地、美军轮驻使用。
- **注记**：东京周边（②–⑤）、冲绳岛（⑨–⑪）、韩国乌山和汉弗莱斯营（⑫⑭）、关岛（⑮⑯）的基地离得太近，图上合并标一个编号、只画一条距离连线。每个基地的名称和距离见右侧列表。

> ⚠️ **地图审核**：底图国界来自 Natural Earth（中国视角版），**不是带审图号的标准地图**。作业使用一般没有问题；若要公开发表，须改用自然资源部标准地图服务（http://bzdt.ch.mnr.gov.cn）的底图并送审。

## 重新出图
```bash
# Natural Earth 国界：https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries_chn.zip，解压到 NE 目录
/usr/bin/python3.12 prepare_data.py NE
QT_QPA_PLATFORM=offscreen /usr/bin/python3.12 make_map.py
```
在 QGIS 里打开 `.qgz`，进入“布局”就能修改，比如填上绘图人姓名后重新导出。
