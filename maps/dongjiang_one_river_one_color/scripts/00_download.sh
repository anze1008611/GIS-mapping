#!/bin/bash
# 下载源数据到工作目录（约 1.2 GB，不进仓库）。用法：DJ_WORK=/path/to/work bash 00_download.sh
set -euo pipefail
W="${DJ_WORK:-$PWD/_work}"; mkdir -p "$W/data"; cd "$W/data"
A=https://raw.githubusercontent.com/arnavkotnala/EARTH-EYES/HEAD/backend/data
B=https://github.com/A-A-RON01/south-china-4prov-dem-30m
curl -fL -o hr.bin  $A/hydrorivers.bin
curl -fL -o hrg.bin $A/hydrorivers_geom.bin
curl -fL -o provinces.geojson https://raw.githubusercontent.com/A-A-RON01/south-china-4prov-dem-30m/HEAD/boundaries/geojson_wgs84/provinces/all_provinces.geojson
curl -fL -o dem.tif $B/releases/download/v1.0/gd_gx_fj_zj_plus200km_srtm_30m.tif
