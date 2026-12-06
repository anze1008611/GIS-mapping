"""从维基百科页面（领海基点表格）整理领海基线基点 CSV。
用法: python parse_baselines.py 中国领海基点.html 中华民国领海基线.html out.csv
"""
import csv
import html
import re
import sys


def text(p):
    t = open(p, encoding="utf-8").read()
    t = re.sub(r"<style.*?</style>|<script.*?</script>", "", t, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(t))


t = text(sys.argv[1])
t = t[t.index("中国领海基点 是"):]  # 跳过目录，从正文开始


def sect(a, b):
    i = t.index(a)
    return t[i:t.index(b, i + len(a))]


pat = re.compile(r"(\d+) (\S+(?: \d+)?)\s+北纬(\d+)°(\d+(?:\.\d+)?)[′´](?:(\d+(?:\.\d+)?)′′)?\s+"
                 r"东经(\d+)°(\d+(?:\.\d+)?)[′´](?:(\d+(?:\.\d+)?)′′)?")
groups = [
    ("大陆沿岸（1996年声明）", "1996年（山东高角1—峻壁角）", "2024年（峻壁角", False),
    ("北部湾北部（2024年声明）", "2024年（峻壁角—中越北部湾分界线第1界点）", "台湾部分", False),
    ("西沙群岛（1996年声明）", "西沙部分", "钓鱼岛部分", True),
    ("钓鱼岛及其附属岛屿（2012年声明）", "钓鱼岛、黄尾屿", "赤尾屿的领海基线", True),
    ("赤尾屿（2012年声明）", "赤尾屿的领海基线", "中华民国1999年", True),
    ("黄岩岛（2024年声明）", "中沙部分", "南沙部分", True),
]
rows = []
for g, a, b, closed in groups:
    pts = []
    for m in pat.finditer(sect(a, b)):
        n, name, la, lam, las, lo, lom, los = m.groups()
        lat = int(la) + float(lam) / 60 + (float(las) / 3600 if las else 0)
        lon = int(lo) + float(lom) / 60 + (float(los) / 3600 if los else 0)
        pts.append((name.replace(" ", ""), round(lat, 6), round(lon, 6)))
    if g.startswith("北部湾"):  # 第 7 点名称含空格、坐标为度分秒，单独补上
        assert "第1界点 北纬21°28′12.5′′ 东经108°06′04.3′′" in sect(a, b)
        pts.append(("中越北部湾分界线第1界点", round(21 + 28 / 60 + 12.5 / 3600, 6),
                    round(108 + 6 / 60 + 4.3 / 3600, 6)))
    if closed and len(pts) > 1 and pts[-1][1:] == pts[0][1:]:
        pts = pts[:-1]  # 表格末行重复第 1 点，闭合由 closed 标记处理
    print(g, len(pts), pts[0], pts[-1])
    for i, p in enumerate(pts, 1):
        rows.append([g, "中华人民共和国政府声明", int(closed), i, *p])

r = text(sys.argv[2])
tw = re.findall(r"([TD]\d+) (\S+(?: ?\d)?) \d+°\d+′[\d.]+″N \d+°\d+′[\d.]+″E \S* / \S* ([\d.]+)°N ([\d.]+)°E", r)
for g, pre in (("台湾岛及附属岛屿（台湾地区1999年公布、2009年修正）", "T"),
               ("东沙群岛（台湾地区1999年公布、2009年修正）", "D")):
    pts = [x for x in tw if x[0].startswith(pre)]
    print(g, len(pts), pts[0], pts[-1])
    for i, (code, name, la, lo) in enumerate(pts, 1):
        rows.append([g, "台湾地区公布", 1, i, name.replace(" ", ""), float(la), float(lo)])

with open(sys.argv[3], "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["group", "source", "closed", "seq", "name", "lat", "lon"])
    w.writerows(rows)
print(len(rows), "points")
