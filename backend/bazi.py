"""
bazi.py — 八字四柱排盤
將出生年月日時轉換為干支四柱、命宮、納音等
"""

from datetime import datetime

# ── 天干地支 ──────────────────────────────────────────────────
TIAN_GAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
DI_ZHI = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]

# 天干五行
GAN_WUXING = {
    "甲": "木", "乙": "木",
    "丙": "火", "丁": "火",
    "戊": "土", "己": "土",
    "庚": "金", "辛": "金",
    "壬": "水", "癸": "水",
}

# 地支五行
ZHI_WUXING = {
    "子": "水", "丑": "土", "寅": "木", "卯": "木",
    "辰": "土", "巳": "火", "午": "火", "未": "土",
    "申": "金", "酉": "金", "戌": "土", "亥": "水",
}

# 地支藏干（主氣）
ZHI_ZANGGAN = {
    "子": ["癸"], "丑": ["己", "癸", "辛"], "寅": ["甲", "丙", "戊"],
    "卯": ["乙"], "辰": ["戊", "乙", "癸"], "巳": ["丙", "庚", "戊"],
    "午": ["丁", "己"], "未": ["己", "丁", "乙"], "申": ["庚", "壬", "戊"],
    "酉": ["辛"], "戌": ["戊", "辛", "丁"], "亥": ["壬", "甲"],
}

# 節氣（每年節氣月份對應，以節為月令起始）
# 格式: (月份, 日期) — 近似值，實際需精算
SOLAR_TERMS = [
    (1, 6),   # 小寒 -> 丑月起
    (2, 4),   # 立春 -> 寅月起
    (3, 6),   # 驚蟄 -> 卯月起
    (4, 5),   # 清明 -> 辰月起
    (5, 6),   # 立夏 -> 巳月起
    (6, 6),   # 芒種 -> 午月起
    (7, 7),   # 小暑 -> 未月起
    (8, 7),   # 立秋 -> 申月起
    (9, 8),   # 白露 -> 酉月起
    (10, 8),  # 寒露 -> 戌月起
    (11, 7),  # 立冬 -> 亥月起
    (12, 7),  # 大雪 -> 子月起
]


def get_year_ganzhi(year: int) -> tuple[str, str]:
    """年柱干支"""
    # 甲子年 = 1984年（或 4年）
    offset = (year - 4) % 60
    gan = TIAN_GAN[offset % 10]
    zhi = DI_ZHI[offset % 12]
    return gan, zhi


def get_month_ganzhi(year: int, month: int, day: int) -> tuple[str, str]:
    """
    月柱干支（以節氣為界）
    月支固定: 寅(1月立春後)=0, 卯=1... 子=10, 丑=11
    """
    # 判斷月令（哪個節氣之後）
    # 月支序: 寅卯辰巳午未申酉戌亥子丑
    month_zhi_seq = ["寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥", "子", "丑"]

    # 找當前節氣月份
    solar_month = month - 1  # 0-indexed
    # 若未過當月節氣，退一個月
    term_month, term_day = SOLAR_TERMS[solar_month % 12]
    if day < term_day:
        solar_month -= 1
    if solar_month < 0:
        solar_month = 11
        year -= 1

    month_zhi = month_zhi_seq[solar_month % 12]
    zhi_idx = DI_ZHI.index(month_zhi)

    # 月干由年干決定 (五虎遁年起月法)
    year_gan_idx = (year - 4) % 10
    # 甲己年起丙寅，乙庚年起戊寅，丙辛年起庚寅，丁壬年起壬寅，戊癸年起甲寅
    month_gan_starts = [2, 4, 6, 8, 0, 2, 4, 6, 8, 0]  # 對應甲乙丙丁戊己庚辛壬癸
    start_gan = month_gan_starts[year_gan_idx]
    gan_idx = (start_gan + solar_month % 12) % 10
    gan = TIAN_GAN[gan_idx]
    zhi = DI_ZHI[zhi_idx]
    return gan, zhi


def get_day_ganzhi(year: int, month: int, day: int) -> tuple[str, str]:
    """
    日柱干支
    使用公式: 以 1900-01-01 為甲戌日(offset=10)推算
    """
    from datetime import date
    base = date(1900, 1, 1)
    target = date(year, month, day)
    delta = (target - base).days
    # 1900-01-01 是甲戌日 甲=0, 戌=10
    gan_idx = (0 + delta) % 10
    zhi_idx = (10 + delta) % 12
    return TIAN_GAN[gan_idx], DI_ZHI[zhi_idx]


def get_hour_ganzhi(day_gan: str, hour: int) -> tuple[str, str]:
    """
    時柱干支
    時支: 子時=23-1, 丑時=1-3, ... 每2小時一個時辰
    五鼠遁日起時法
    """
    # 時支
    hour_zhi_idx = ((hour + 1) // 2) % 12
    hour_zhi = DI_ZHI[hour_zhi_idx]

    # 時干由日干決定
    day_gan_idx = TIAN_GAN.index(day_gan)
    # 甲己日起甲子，乙庚日起丙子，丙辛日起戊子，丁壬日起庚子，戊癸日起壬子
    hour_gan_starts = [0, 2, 4, 6, 8, 0, 2, 4, 6, 8]
    start = hour_gan_starts[day_gan_idx]
    gan_idx = (start + hour_zhi_idx) % 10
    return TIAN_GAN[gan_idx], hour_zhi


def get_shichen_name(hour: int) -> str:
    """時辰名稱"""
    shichen = [
        "子時(23-1)", "丑時(1-3)", "寅時(3-5)", "卯時(5-7)",
        "辰時(7-9)", "巳時(9-11)", "午時(11-13)", "未時(13-15)",
        "申時(15-17)", "酉時(17-19)", "戌時(19-21)", "亥時(21-23)",
    ]
    idx = ((hour + 1) // 2) % 12
    return shichen[idx]


def calc_bazi(birth_dt: datetime) -> dict:
    """
    排四柱八字
    birth_dt: 出生日期時間（台灣時間 UTC+8）
    """
    y, m, d, h = birth_dt.year, birth_dt.month, birth_dt.day, birth_dt.hour

    year_gan, year_zhi = get_year_ganzhi(y)
    month_gan, month_zhi = get_month_ganzhi(y, m, d)
    day_gan, day_zhi = get_day_ganzhi(y, m, d)
    hour_gan, hour_zhi = get_hour_ganzhi(day_gan, h)

    bazi = {
        "年柱": {"干": year_gan, "支": year_zhi, "柱": year_gan + year_zhi},
        "月柱": {"干": month_gan, "支": month_zhi, "柱": month_gan + month_zhi},
        "日柱": {"干": day_gan, "支": day_zhi, "柱": day_gan + day_zhi},
        "時柱": {"干": hour_gan, "支": hour_zhi, "柱": hour_gan + hour_zhi},
        "時辰": get_shichen_name(h),
        "八字": f"{year_gan}{year_zhi} {month_gan}{month_zhi} {day_gan}{day_zhi} {hour_gan}{hour_zhi}",
        "日主": day_gan,
        "日主五行": GAN_WUXING[day_gan],
    }

    # 計算喜用神方向（簡化版：依五行旺衰判斷）
    bazi["五行分析"] = analyze_wuxing(bazi)
    return bazi


def analyze_wuxing(bazi: dict) -> dict:
    """簡析八字五行（用於配合用事方位）"""
    count = {"木": 0, "火": 0, "土": 0, "金": 0, "水": 0}
    for pillar in ["年柱", "月柱", "日柱", "時柱"]:
        gan = bazi[pillar]["干"]
        zhi = bazi[pillar]["支"]
        count[GAN_WUXING[gan]] += 1
        count[ZHI_WUXING[zhi]] += 1

    # 最多五行 = 旺，最少 = 欠缺（喜）
    sorted_wx = sorted(count.items(), key=lambda x: x[1])
    weakest = sorted_wx[0][0]
    strongest = sorted_wx[-1][0]

    # 五行方位對應
    wx_direction = {"木": "東", "火": "南", "土": "中", "金": "西", "水": "北"}
    # 五行顏色
    wx_color = {"木": "青/綠", "火": "紅/紫", "土": "黃/棕", "金": "白/金", "水": "黑/藍"}

    return {
        "各五行數量": count,
        "最旺五行": strongest,
        "最弱五行（喜）": weakest,
        "喜用方位": wx_direction[weakest],
        "喜用顏色": wx_color[weakest],
    }


# ── 命宮（天星）計算 ──────────────────────────────────────────
def get_ming_palace_sign(birth_dt: datetime, lat: float, lon_geo: float) -> dict:
    """
    計算命宮（上升星座）對應的天星宮位
    需要出生地點座標
    """
    from ephemeris import get_ascendant
    asc = get_ascendant(birth_dt, lat, lon_geo)
    return {
        "命宮星座": asc["sign"],
        "命宮黃經": asc["lon"],
        "命宮宮號": asc["sign_num"],
    }


def calc_bazi_full(birth_dt: datetime) -> dict:
    """
    完整八字排盤，含納音五行
    """
    from nayin import get_nayin
    result = calc_bazi(birth_dt)
    # 為每柱加上納音
    for pillar in ["年柱", "月柱", "日柱", "時柱"]:
        gan = result[pillar]["干"]
        zhi = result[pillar]["支"]
        result[pillar]["納音"] = get_nayin(gan, zhi)
    result["納音八字"] = (
        f"{result['年柱']['柱']}({result['年柱']['納音']}) "
        f"{result['月柱']['柱']}({result['月柱']['納音']}) "
        f"{result['日柱']['柱']}({result['日柱']['納音']}) "
        f"{result['時柱']['柱']}({result['時柱']['納音']})"
    )
    return result


if __name__ == "__main__":
    dt = datetime(1990, 5, 15, 14, 30)
    result = calc_bazi_full(dt)
    print("=== 八字排盤（含納音）===")
    print(result["八字"])
    for p in ["年柱", "月柱", "日柱", "時柱"]:
        print(f"{p}: {result[p]['柱']}  納音：{result[p]['納音']}")
    print(f"日主: {result['日主']} ({result['日主五行']})")
    print(f"五行分析: {result['五行分析']}")
