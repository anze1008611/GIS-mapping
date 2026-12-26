#!/bin/bash
# 用 GRASS 從 30 米高程提取河道。先跑 prepare_data.py dem，再跑本腳本：
#   grass -c EPSG:4547 $MAP_WORK/gdb -e && grass $MAP_WORK/gdb/PERMANENT --exec bash extract_streams.sh
set -e; cd "$MAP_WORK"
r.in.gdal input=dem30.tif output=dem -o --o --q
g.region raster=dem
r.watershed elevation=dem accumulation=acc -a memory=4000 --o --q
r.stream.extract elevation=dem accumulation=acc threshold=4400 stream_raster=st direction=fd memory=4000 --o --q   # 約 4 km²
r.out.gdal input=fd output=fd.tif type=Int16 nodata=0 -f --o --q
r.out.gdal input=acc output=acc.tif type=Float32 -f --o --q
