# GIS-mapping 仓库说明

用于制作论文、报告级别的 GIS 专题图。每张图放在 `maps/<主题>/` 下，包含：
`output/`（PNG 300 dpi / PDF / SVG）、`.qgz` 工程文件（数据用相对路径）、`make_map.py` 出图脚本、
`data/`（源数据和原始统计表）、`README.md`（数据来源与制图说明）。

## 与用户协作
- 用中文交流。
- 需要用户做选择时（指标、配色、语言、图面要素、数据来源等），用 AskUserQuestion 弹出 2–4 个选项让用户点选，推荐项放第一个，不要让用户打字回答。
- 做好的图直接用 SendUserFile 发给用户；整套文件打成 zip 发送（用户不方便从 GitHub 下载单个文件夹）。

## 云端出图环境（无界面 PyQGIS）
云端环境"GIS"的启动脚本会安装 `qgis`、`python3-qgis`、`fonts-noto-cjk`。如果 QGIS 没装好，先运行：
```bash
apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq qgis python3-qgis fonts-noto-cjk
```

已知的坑：
- 必须用 `/usr/bin/python3.12` 运行 PyQGIS。默认的 `python3` 是 3.13，加载不了 Ubuntu 的 PyQt5/sip。
- 运行时要设置 `QT_QPA_PLATFORM=offscreen`。
- 在 `QgsApplication(...)` 之前调用 `QgsApplication.setPrefixPath("/usr", True)`，否则找不到坐标系数据库，比例尺会出错（地图比例变成 1:6）。
- 中文字体用 "Noto Sans CJK SC"。
- 比例尺只调用 `setUnits(QgsUnitTypes.DistanceKilometers)`，不要再手动设置 `setMapUnitsPerScaleBarUnit`，否则刻度数字会多除 1000。

## 制图规范
- 分级设色图用比率或密度，不用原始总数；总量用比例符号表示。
- 分级断点优先用人工取整断点，在 README 中说明分级方法。
- 配色用 ColorBrewer，默认要对色盲读者友好。
- 中国区域用 CGCS2000 投影坐标系（例如 3 度带高斯-克吕格），在图注中写明投影。
- 图面要素：标题、带单位的图例、比例尺、指北针、数据来源和投影说明。
- 中国地图的边界数据如果不是有审图号的标准地图，要提醒用户正式发表前核对审图要求。

参考示例：`maps/guangzhou_pop_density_2024/`
