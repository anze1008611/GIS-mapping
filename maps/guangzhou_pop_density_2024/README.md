# 广州市各区常住人口密度分级图（2024 年）

论文插图，A4 纵向，300 dpi。

## 成果
| 文件 | 说明 |
|---|---|
| `output/guangzhou_pop_density_2024_A4_300dpi.png` | 300 dpi 位图（2480×3507 像素） |
| `output/guangzhou_pop_density_2024_A4.pdf` | 矢量 PDF，已嵌入字体 |
| `output/guangzhou_pop_density_2024_A4.svg` | SVG，可在 Illustrator / Inkscape 中修改 |
| `guangzhou_pop_density_2024.qgz` | QGIS 工程文件（QGIS 3.34+），数据用相对路径引用 `data/*.gpkg` |
| `make_map.py` | 一键重新出图的 PyQGIS 脚本 |

## 数据
- **常住人口密度和行政区域面积**：《广州统计年鉴2025》表 1-2《行政区域面积和人口密度（2024年）》，面积数据由广州市民政局提供（原表见 `data/`）。
  同书表 2-2 的分区常住人口加总为 1897.80 万人，和全市总数一致。
- **行政区划边界**：阿里云 DataV.GeoAtlas（`440100_full.json`、`440000_full.json`，2026-12-05 下载）。
  这份边界不是带审图号的标准地图，正式发表前请核对期刊对地图审核的要求。

## 制图说明
- 指标：常住人口密度（人/km²）。不用人口总数上色，是为了避免面积大的区看起来人口更多。
- 分级：人工设定 5 级取整断点，< 1 000、1 000–3 000、3 000–10 000、10 000–20 000、≥ 20 000。
- 配色：ColorBrewer YlOrRd，对色盲读者友好。
- 投影：CGCS2000 / 3 度带高斯-克吕格投影，中央经线 114°E（EPSG:4547）。

## 重新出图
```bash
QT_QPA_PLATFORM=offscreen python3 make_map.py data/boundaries_datav
```
