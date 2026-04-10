"""
ephemeris.py — 七政四餘實際天文位置計算
使用 Swiss Ephemeris (pyswisseph) 計算真實黃道位置
"""

import swisseph as swe
from datetime import datetime, timezone
import math

# 設定星曆檔案路徑（若無本地檔案，使用內建 Moshier 演算法）
swe.set_ephe_path(None)

# ── 七政 planet IDs ──────────────────────────────────────────
PLANETS = {
    "太陽": swe.SUN,
    "太陰": swe.MOON,
    "木星": swe.JUPITER,
    "火星": swe.MARS,
    "土星": swe.SATURN,
    "金星": swe.VENUS,
    "水星": swe.MERCURY,
}

# 四餘: 羅睺=升交點, 計都=降交點, 月孛=月亮遠地點, 紫氣=月亮近地點
# Swiss Ephemeris 提供: MEAN_NODE(羅睺平均), TRUE_NODE(真交點), MEAN_APOG(月孛)
FOUR_EXTRA = {
    "羅睺": swe.MEAN_NODE,       # 升交點 (北交點)
    "計都": None,                 # 降交點 = 羅睺 + 180°
    "月孛": swe.MEAN_APOG,        # 月亮遠地點
    "紫氣": None,                 # 月亮近地點 = 月孛 + 180°
}

# 星曜屬性
PLANET_NATURE = {
    "太陽": "吉",
    "太陰": "吉",
    "木星": "吉",
    "金星": "吉",
    "水星": "中",  # 與吉星合則吉，與凶星合則凶
    "火星": "凶",
    "土星": "凶",
    "羅睺": "凶",
    "計都": "凶",
    "月孛": "凶",
    "紫氣": "吉",
}


def datetime_to_jd(dt: datetime) -> float:
    """將 datetime 轉換為儒略日 (Julian Day)"""
    if dt.tzinfo is None:
        # 假設為 UTC+8 台灣時間
        from datetime import timedelta
        dt = dt.replace(tzinfo=timezone.utc) - timedelta(hours=8)
        # 轉為 UTC
        dt_utc = dt + timedelta(hours=8)
        dt_utc = dt_utc.replace(tzinfo=None)
    else:
        from datetime import timedelta
        dt_utc = dt.astimezone(timezone.utc).replace(tzinfo=None)
        dt = dt_utc

    jd = swe.julday(
        dt.year, dt.month, dt.day,
        dt.hour + dt.minute / 60.0 + dt.second / 3600.0
    )
    return jd


def get_planet_positions(dt: datetime) -> dict:
    """
    計算指定時刻七政四餘的黃道位置（度數 0-360）
    回傳: { 星名: { 'lon': 黃道度數, 'sign': 宮位名, 'sign_num': 0-11, 'deg_in_sign': 宮內度數 } }
    """
    jd = datetime_to_jd(dt)
    results = {}

    # 計算七政
    for name, pid in PLANETS.items():
        pos, _ = swe.calc_ut(jd, pid, swe.FLG_SWIEPH | swe.FLG_SPEED)
        lon = pos[0] % 360
        results[name] = _build_position(lon)

    # 計算羅睺
    pos, _ = swe.calc_ut(jd, swe.MEAN_NODE, swe.FLG_SWIEPH)
    rahu_lon = pos[0] % 360
    results["羅睺"] = _build_position(rahu_lon)

    # 計都 = 羅睺 + 180°
    ketu_lon = (rahu_lon + 180) % 360
    results["計都"] = _build_position(ketu_lon)

    # 月孛 (遠地點)
    pos, _ = swe.calc_ut(jd, swe.MEAN_APOG, swe.FLG_SWIEPH)
    apog_lon = pos[0] % 360
    results["月孛"] = _build_position(apog_lon)

    # 紫氣 = 月孛 + 180°
    perig_lon = (apog_lon + 180) % 360
    results["紫氣"] = _build_position(perig_lon)

    return results


SIGN_NAMES_ZH = [
    "白羊", "金牛", "雙子", "巨蟹",
    "獅子", "室女", "天秤", "天蠍",
    "人馬", "摩羯", "寶瓶", "雙魚"
]


def _build_position(lon: float) -> dict:
    sign_num = int(lon // 30)
    deg_in_sign = lon % 30
    return {
        "lon": round(lon, 4),
        "sign": SIGN_NAMES_ZH[sign_num],
        "sign_num": sign_num,
        "deg_in_sign": round(deg_in_sign, 4),
    }


# ── 弧角（相位）計算 ─────────────────────────────────────────
ASPECTS = {
    "合":   (0,   8),   # 合相，容許度 8°
    "六合": (60,  6),   # 六十度吉角
    "三合": (120, 8),   # 一百二十度大吉
    "對沖": (180, 8),   # 對沖凶
    "刑":   (90,  6),   # 方刑凶
    "半六合": (30, 3),  # 三十度，弱吉/中性
    "補刑": (150, 3),   # 一百五十度，輕凶
}

ASPECT_NATURE = {
    "合":     "中",   # 視合入星性而定
    "六合":   "吉",
    "三合":   "吉",
    "對沖":   "凶",
    "刑":     "凶",
    "半六合": "弱吉",
    "補刑":   "弱凶",
}


def calc_aspect(lon1: float, lon2: float) -> dict | None:
    """
    計算兩個黃道位置之間的弧角相位
    回傳相位名稱與實際角距，或 None（無明顯相位）
    """
    diff = abs(lon1 - lon2)
    if diff > 180:
        diff = 360 - diff

    for asp_name, (target, orb) in ASPECTS.items():
        if abs(diff - target) <= orb:
            return {
                "aspect": asp_name,
                "angle": round(diff, 2),
                "orb": round(abs(diff - target), 2),
                "nature": ASPECT_NATURE[asp_name],
            }
    return None


def get_all_aspects(positions: dict) -> list:
    """計算所有星曜之間的相位"""
    stars = list(positions.keys())
    aspects = []
    for i in range(len(stars)):
        for j in range(i + 1, len(stars)):
            s1, s2 = stars[i], stars[j]
            asp = calc_aspect(positions[s1]["lon"], positions[s2]["lon"])
            if asp:
                aspects.append({
                    "star1": s1,
                    "star2": s2,
                    **asp
                })
    return aspects


# ── 上升點（命宮）計算 ──────────────────────────────────────
def get_ascendant(dt: datetime, lat: float, lon: float) -> dict:
    """
    計算指定時刻、地點的上升星座（Ascendant）
    lat, lon: 地理緯度、經度（度數，北正南負，東正西負）
    """
    jd = datetime_to_jd(dt)
    houses, ascmc = swe.houses(jd, lat, lon, b'P')  # Placidus 宮位制
    asc_lon = ascmc[0] % 360
    return _build_position(asc_lon)


def get_twelve_houses(dt: datetime, lat: float, lon: float) -> list:
    """計算十二宮宮頭黃道位置"""
    jd = datetime_to_jd(dt)
    houses, ascmc = swe.houses(jd, lat, lon, b'P')
    return [_build_position(h % 360) for h in houses]


if __name__ == "__main__":
    # 測試
    now = datetime(2026, 4, 10, 12, 0, 0)
    pos = get_planet_positions(now)
    print("=== 七政四餘黃道位置 ===")
    for name, p in pos.items():
        print(f"{name:4s}: {p['sign']}座 {p['deg_in_sign']:.2f}° (黃經 {p['lon']:.2f}°) [{PLANET_NATURE[name]}]")

    print("\n=== 相位 ===")
    aspects = get_all_aspects(pos)
    for a in aspects:
        print(f"{a['star1']} {a['aspect']} {a['star2']}: {a['angle']}° (差{a['orb']}°) [{a['nature']}]")
