"""
astro.py — 天文計算層(以 ephem 真實星曆為基礎)

提供:
  - 七政(日月水金火木土)+ 四餘(紫氣月孛羅睺計都)的真實黃道經度
  - 命宮(上升點 Ascendant)與十二宮宮位
  - 月相(日月距角 → 朔上弦望下弦)
  - 真太陽時(時柱精準化的關鍵)
  - 黃道十二宮 / 角度工具

所有對外時間一律使用「UTC datetime」。台灣時間(UTC+8)的轉換在 zeri 層處理。
"""
from __future__ import annotations
import math
from datetime import datetime, timedelta
import ephem

# ── 黃道十二宮(以春分點 0° 起算的回歸黃道,與原版一致)──
ZODIAC = ["白羊", "金牛", "雙子", "巨蟹", "獅子", "室女",
          "天秤", "天蠍", "人馬", "摩羯", "寶瓶", "雙魚"]

# ── 七政四餘的「星性」(吉/中/凶),用於顯示與計分傾向 ──
STAR_NATURE = {
    "太陽": "吉", "太陰": "吉", "木星": "吉", "金星": "吉", "紫氣": "吉",
    "水星": "中",
    "火星": "凶", "土星": "凶", "羅睺": "凶", "計都": "凶", "月孛": "凶",
}

NORM = 360.0


def norm360(x: float) -> float:
    return x % NORM


def ang_sep(a: float, b: float) -> float:
    """兩個黃道經度的最小夾角(0~180)。"""
    d = abs(a - b) % NORM
    return d if d <= 180 else NORM - d


def deg_to_palace(deg: float) -> str:
    """黃道經度 → 『白羊座24.9°』格式。"""
    deg = norm360(deg)
    sign = int(deg // 30)
    within = deg - sign * 30
    return f"{ZODIAC[sign]}座{within:.1f}°"


def palace_index(deg: float) -> int:
    """黃道經度 → 星座序號(0=白羊 … 11=雙魚)。"""
    return int(norm360(deg) // 30)


def _edate(dt_utc: datetime) -> ephem.Date:
    return ephem.Date(dt_utc)


def _ecl_lon(body, dt_utc: datetime) -> float:
    """天體的視黃道經度(當日春分點 / 回歸黃道 of date),度。

    中式七政四餘採『當日真黃道』(回歸黃道),故 ephem.Ecliptic 必須指定
    epoch=當日,否則會落在 J2000 固定座標而與真黃道差一個歲差量(約 0.3°/26 年)。
    """
    d = _edate(dt_utc)
    body.compute(d)
    ec = ephem.Ecliptic(body, epoch=d)
    return norm360(math.degrees(ec.lon))


def sun_lon(dt_utc: datetime) -> float:
    """太陽當日真黃道經度(度)。供干支曆定節氣年月柱使用。"""
    return _ecl_lon(ephem.Sun(), dt_utc)


def julian_centuries(dt_utc: datetime) -> float:
    jd = ephem.julian_date(_edate(dt_utc))
    return (jd - 2451545.0) / 36525.0


def mean_obliquity(dt_utc: datetime) -> float:
    """平均黃赤交角(度)。"""
    t = julian_centuries(dt_utc)
    return 23.439291 - 0.0130042 * t - 1.64e-7 * t * t + 5.04e-7 * t ** 3


# ── 七政(真實星曆)+ 四餘(交點 / 拱點 公式)──
def planet_positions(dt_utc: datetime) -> dict:
    """
    回傳 11 星黃道經度(度)。
    七政以 ephem 真實星曆;四餘以天文公式:
      羅睺 = 月之北交點(平交點)、計都 = 羅睺 + 180
      月孛 = 月之遠地點(= 近地點 + 180)、紫氣 = 月之近地點黃經
    （此四餘定義與原系統一致,皆為真實天文量。）
    """
    pos = {
        "太陽": _ecl_lon(ephem.Sun(), dt_utc),
        "太陰": _ecl_lon(ephem.Moon(), dt_utc),
        "水星": _ecl_lon(ephem.Mercury(), dt_utc),
        "金星": _ecl_lon(ephem.Venus(), dt_utc),
        "火星": _ecl_lon(ephem.Mars(), dt_utc),
        "木星": _ecl_lon(ephem.Jupiter(), dt_utc),
        "土星": _ecl_lon(ephem.Saturn(), dt_utc),
    }
    t = julian_centuries(dt_utc)
    node = norm360(125.0445 - 1934.1362 * t)          # 月北交點(羅睺)
    perigee = norm360(83.3532 + 4069.0137 * t)        # 月近地點黃經
    pos["紫氣"] = norm360(perigee)
    pos["月孛"] = norm360(perigee + 180.0)            # 月遠地點
    pos["羅睺"] = norm360(node)
    pos["計都"] = norm360(node + 180.0)
    return pos


def positions_as_palace(pos: dict) -> dict:
    return {name: deg_to_palace(deg) for name, deg in pos.items()}


# ── 命宮(上升點 Ascendant)──
def ascendant(dt_utc: datetime, lat: float, lon: float) -> float:
    """
    回傳命宮(上升點)黃道經度(度)。
    以當地恆星時(RAMC)、緯度、黃赤交角解上升點。
    """
    obs = ephem.Observer()
    obs.lat = math.radians(lat)
    obs.lon = math.radians(lon)
    obs.date = _edate(dt_utc)
    ramc = float(obs.sidereal_time())          # 視恆星時(= 中天赤經 RAMC),弧度
    eps = math.radians(mean_obliquity(dt_utc))
    phi = math.radians(lat)
    asc = math.atan2(
        math.cos(ramc),
        -(math.sin(ramc) * math.cos(eps) + math.tan(phi) * math.sin(eps)),
    )
    return norm360(math.degrees(asc))


# 十二宮名(以命宮起,自上升點所在星座整宮排列)
PALACE_NAMES = ["命宮", "財帛宮", "兄弟宮", "田宅宮", "男女宮", "奴僕宮",
                "夫妻宮", "疾厄宮", "遷移宮", "官祿宮", "福德宮", "相貌宮"]


def house_of(star_deg: float, asc_deg: float) -> int:
    """整宮制:星體落在第幾宮(1~12),以上升點所在星座為命宮。"""
    asc_sign = palace_index(asc_deg)
    star_sign = palace_index(star_deg)
    return (star_sign - asc_sign) % 12 + 1


def house_name(house_no: int) -> str:
    return PALACE_NAMES[(house_no - 1) % 12]


# ── 月相 ──
def moon_phase(dt_utc: datetime) -> dict:
    """以日月黃經距角判斷月相。elongation 0=朔,180=望。"""
    sun = _ecl_lon(ephem.Sun(), dt_utc)
    moon = _ecl_lon(ephem.Moon(), dt_utc)
    elong = norm360(moon - sun)        # 0~360,月領先太陽的角度
    if elong < 22.5 or elong >= 337.5:
        phase = "朔(新月)"
    elif elong < 67.5:
        phase = "蛾眉月"
    elif elong < 112.5:
        phase = "上弦月"
    elif elong < 157.5:
        phase = "盈凸月"
    elif elong < 202.5:
        phase = "望(滿月)"
    elif elong < 247.5:
        phase = "虧凸月"
    elif elong < 292.5:
        phase = "下弦月"
    else:
        phase = "殘月"
    # 祭祀/祈福取「光明」之月(初一至十五,月相漸盈至滿)
    is_bright = 22.5 <= elong < 202.5
    return {"elongation": round(elong, 1), "phase": phase, "is_bright": is_bright}


def lunar_day(dt_utc: datetime) -> int:
    """約略農曆日(1~30),由日月距角推估,用於『初一至十五』判斷。"""
    sun = _ecl_lon(ephem.Sun(), dt_utc)
    moon = _ecl_lon(ephem.Moon(), dt_utc)
    elong = norm360(moon - sun)
    return int(elong / 12.0) + 1     # 每日約 12°


# ── 真太陽時(時柱精準化)──
def true_solar_hours(dt_utc: datetime, lat: float, lon: float) -> float:
    """
    回傳當地『真太陽時』的小時數(0~24,含小數)。
    真太陽時 = 12 + 太陽時角/15°。時角 = 當地恆星時 − 太陽赤經。
    這是傳統擇日定時柱所用的時間(已含經度差與均時差)。
    """
    obs = ephem.Observer()
    obs.lat = math.radians(lat)
    obs.lon = math.radians(lon)
    obs.date = _edate(dt_utc)
    sun = ephem.Sun()
    sun.compute(obs)
    ha = float(obs.sidereal_time()) - float(sun.ra)   # 時角(弧度)
    ha_deg = math.degrees(ha)
    # 正規化到 -180~180
    ha_deg = (ha_deg + 180) % 360 - 180
    return (12.0 + ha_deg / 15.0) % 24.0


def equation_of_time_minutes(dt_utc: datetime, lon: float) -> float:
    """真太陽時相對於當地平太陽鐘面時的偏差(分鐘),僅供顯示參考。"""
    obs = ephem.Observer()
    obs.lat = 0
    obs.lon = math.radians(lon)
    obs.date = _edate(dt_utc)
    sun = ephem.Sun()
    sun.compute(obs)
    ha = float(obs.sidereal_time()) - float(sun.ra)
    ha_deg = (math.degrees(ha) + 180) % 360 - 180
    true_solar = (12.0 + ha_deg / 15.0) % 24.0
    # 鐘面當地平時
    mean_local = (dt_utc.hour + dt_utc.minute / 60 + dt_utc.second / 3600
                  + lon / 15.0) % 24.0
    diff = (true_solar - mean_local) * 60.0
    if diff > 720:
        diff -= 1440
    if diff < -720:
        diff += 1440
    return round(diff, 1)
