# 和平县旧时水运图

表现和平县从前的水运：县城沿和平河到合水，顺浰江经林寨到东水，进东江后往老隆、河源、惠州、广州。地形晕渲底图，A3 横向。

![预览](output/heping_old_waterways_preview.jpg)

## 文件
| 文件 | 说明 |
|---|---|
| `output/heping_old_waterways_A3_240dpi.png` / `.pdf` | 成品图（地形底图是位图，没有 SVG） |
| `output/heping_old_waterways_preview.jpg` | 缩小的预览图 |
| `data/heping_waterways.gpkg` | 图层：`old_routes` 旧航道、`old_ports` 旧港口、`rivers` 河网、`water` 水面、`county` 县界、`towns` 乡镇、`guangdong_cities` 与 `dongjiang_overview`（区位小图用），EPSG:4547 |
| `data/dem_smooth_4547.tif` | 高程，由约 560 m 的数据平滑重采样到 40 m 网格，**实际精度仍是约 560 m** |
| `prepare_data.py` / `make_map.py` / `make_qgis_project.py` | 整理数据、出图、生成 QGIS 工程 |
| `heping_old_waterways.qgz` | QGIS 工程，只含数据图层，不含成品图的卡片和排版 |

## 说明与局限
- **浰江等县内河流的弯道是概略的。** 河网精度约 500 m，并做了平滑；东江东水附近及下游用的是 30 m 水体数据。
- **港口是估定的位置。** 合水港取和平河与浰江汇合处，林寨港取离镇区最近的河段，东水港取浰江河口，没有找到老码头的坐标。
- **贝墩水通航终点为约略位置。** 资料只说雨季可通到南坝（属贝墩镇），图上画到贝墩镇附近。
- **停航时间有出入。** 同一篇报道既说 1970 年后浰江全程不能通航，又说 1974 年前后仍有东水到林寨的客运，图上写作"陆续停航"。
- 投影：CGCS2000 3 度带高斯-克吕格，中央经线 114°E（EPSG:4547）。

## 数据来源
- 水运史实（港口、吞吐量、通航与停航年代）：南方+《林寨古村为何能闻名全国？原来跟这条航运发达的河流密不可分》，2019，<https://pc.nfnews.com/89/2696795.html>
- 枫树坝 1973 年蓄水：<https://www.sohu.com/a/360399011_120206241>
- 河网：HydroRIVERS v1.0（HydroSHEDS），经 [hillsafe](https://github.com/SayuruRehan/hillsafe) 转存。
- 水面：ASTER 全球水体数据 ASTWBD V001，30 m（NASA/METI），经 [is-on-water](https://github.com/NiciusB/is-on-water) 转存。
- 高程：[Asukana/Elevation](https://github.com/Asukana/Elevation) 第 8 级瓦片。原仓库没有写明来源，按同一作者的坡度数据推断为 GMTED2010。
- 县界、乡镇点：高德地图（2016），经 [Vonng/adcode](https://github.com/Vonng/adcode) 整理，已由 GCJ-02 转为 WGS84。
- 区位小图：市界来自 [geojson-map-china](https://github.com/longwosion/geojson-map-china)，东江来自 Natural Earth 1:1000 万。

> ⚠️ **地图审核**：本图不是带审图号的标准地图。公开发表前须改用自然资源部标准地图服务（http://bzdt.ch.mnr.gov.cn）的底图并核对审图要求。

## 重新运行
依赖 `numpy scipy matplotlib geopandas rasterio shapely fonttools` 和 Noto CJK 字体。`data/` 已备好，直接出图：
```bash
python3 make_map.py
QT_QPA_PLATFORM=offscreen /usr/bin/python3.12 make_qgis_project.py
```
要从原始数据重做 `data/`：
```bash
export MAP_WORK=/tmp/map_work; mkdir -p $MAP_WORK/ast; cd $MAP_WORK; G=https://raw.githubusercontent.com; L=https://media.githubusercontent.com/media
for e in shp shx dbf prj; do curl -fL -o HydroRIVERS_v10_as.$e $L/SayuruRehan/hillsafe/HEAD/data_processing/HydroRIVERS_v10_as.$e || curl -fL -o HydroRIVERS_v10_as.$e $G/SayuruRehan/hillsafe/HEAD/data_processing/HydroRIVERS_v10_as.$e; done
for t in N23E114 N23E115 N24E114 N24E115; do curl -fL -o ast/$t.zip $L/NiciusB/is-on-water/main/dataset/ASTWBDV001_$t.zip || curl -fL -o ast/$t.zip $L/NiciusB/is-on-water/master/dataset/ASTWBDV001_$t.zip; unzip -oq ast/$t.zip -d ast; done
for x in 209 210; do for y in 109 110; do curl -fL -o elev_${x}_$y.tsv $G/Asukana/Elevation/HEAD/2010/8/elevation_8_${x}_$y.tsv; done; done
curl -fL -o v.csv $G/Vonng/adcode/HEAD/data/adcode/441624.csv; curl -fL -o v.json $G/Vonng/adcode/HEAD/data/fences/441624.json
curl -fL -o gd.json $G/longwosion/geojson-map-china/master/geometryProvince/44.json
curl -fL -O $G/nvkelso/natural-earth-vector/master/geojson/ne_10m_rivers_lake_centerlines.geojson
cd -; python3 prepare_data.py
```
