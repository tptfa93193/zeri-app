"""
bazi.py — 命主八字(四柱)與五行喜用分析

八字以 ganzhi.four_pillars 取得;五行統計採『天干五行 + 地支本氣五行』
(與原系統計數法一致),取最弱五行為喜用,推喜用方位與顏色。
"""
from __future__ import annotations
from datetime import datetime
from . import ganzhi
from .ganzhi import GAN_WUXING, ZHI_WUXING

WUXING_DIR = {"木": "東", "火": "南", "土": "中(本位)", "金": "西", "水": "北"}
WUXING_COLOR = {"木": "青/綠", "火": "紅/紫", "土": "黃/咖啡", "金": "白/金", "水": "黑/藍"}


def analyze(birth_local: datetime, lat: float, lon: float) -> dict:
    fp = ganzhi.four_pillars(birth_local, lat, lon, use_true_solar=True)
    pillars = {"年柱": fp["年柱"], "月柱": fp["月柱"], "日柱": fp["日柱"], "時柱": fp["時柱"]}

    # 五行統計(天干 + 地支本氣)
    counts = {"木": 0, "火": 0, "土": 0, "金": 0, "水": 0}
    for key in ["年柱", "月柱", "日柱", "時柱"]:
        gz = pillars[key]
        counts[GAN_WUXING[gz[0]]] += 1
        counts[ZHI_WUXING[gz[1]]] += 1

    weakest = min(counts, key=lambda k: counts[k])
    strongest = max(counts, key=lambda k: counts[k])
    day_gan = pillars["日柱"][0]

    bazi_str = " ".join(pillars[k] for k in ["年柱", "月柱", "日柱", "時柱"])
    nayin_str = " ".join(
        f"{pillars[k]}({ganzhi.nayin_of(pillars[k])})"
        for k in ["年柱", "月柱", "日柱", "時柱"]
    )

    def pillar_obj(key):
        gz = pillars[key]
        return {"干": gz[0], "支": gz[1], "柱": gz, "納音": ganzhi.nayin_of(gz)}

    return {
        "八字": bazi_str,
        "納音八字": nayin_str,
        "年柱": pillar_obj("年柱"),
        "月柱": pillar_obj("月柱"),
        "日柱": pillar_obj("日柱"),
        "時柱": pillar_obj("時柱"),
        "時辰": fp["時辰"],
        "日主": day_gan,
        "日主五行": GAN_WUXING[day_gan],
        "生年支": pillars["年柱"][1],
        "五行分析": {
            "各五行數量": counts,
            "最弱五行(喜)": weakest,
            "最旺五行": strongest,
            "喜用方位": WUXING_DIR[weakest],
            "喜用顏色": WUXING_COLOR[weakest],
        },
    }
