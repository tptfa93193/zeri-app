"""
zeri.py — 弧角天星七政四餘擇日核心評分引擎（含通書神煞、太歲衝破）
"""

from datetime import datetime, timedelta
from ephemeris import (
    get_planet_positions, get_all_aspects, get_twelve_houses,
    PLANET_NATURE, calc_aspect
)
from bazi import calc_bazi, get_day_ganzhi, get_month_ganzhi, get_hour_ganzhi, get_shichen_name, TIAN_GAN, DI_ZHI
from rules import get_event_rule, get_prayer, DIRECTION_RULES
from nayin import evaluate_shenshe, get_nayin, get_jiazi_index

# ── 評分權重 ──────────────────────────────────────────────────
SCORE_WEIGHTS = {
    "吉星入關鍵宮":    30,
    "吉星三合相位":    20,
    "吉星六合相位":    15,
    "凶星對沖命宮":   -30,
    "凶星刑剋用事宮": -25,
    "太陰光明":         8,
    "吉星合相命宮":    20,
    "凶星合相命宮":   -25,
    "羅計沖命宮":     -35,
}

BENEFIC_STARS = {"太陽", "木星", "金星", "太陰", "紫氣"}
MALEFIC_STARS = {"火星", "土星", "羅睺", "計都", "月孛"}

HOUSE_NAMES = {
    1: "命宮", 2: "財帛宮", 3: "兄弟宮", 4: "田宅宮",
    5: "子女宮", 6: "奴僕宮", 7: "夫妻宮", 8: "疾厄宮",
    9: "遷移宮", 10: "官祿宮", 11: "福德宮", 12: "玄秘宮",
}


def _house_name(n: int) -> str:
    return HOUSE_NAMES.get(n, f"第{n}宮")


def _in_house(star_lon: float, house_start: float, house_end: float) -> bool:
    if house_end > house_start:
        return house_start <= star_lon < house_end
    else:
        return star_lon >= house_start or star_lon < house_end


def get_moon_phase(dt: datetime) -> dict:
    import swisseph as swe
    from ephemeris import datetime_to_jd
    jd = datetime_to_jd(dt)
    sun_pos, _ = swe.calc_ut(jd, swe.SUN)
    moon_pos, _ = swe.calc_ut(jd, swe.MOON)
    elongation = (moon_pos[0] - sun_pos[0]) % 360
    if elongation < 45:      phase = "晦月"
    elif elongation < 90:    phase = "蛾眉月"
    elif elongation < 135:   phase = "上弦月"
    elif elongation < 180:   phase = "盈凸月"
    elif elongation < 225:   phase = "望月"
    elif elongation < 270:   phase = "虧凸月"
    elif elongation < 315:   phase = "下弦月"
    else:                    phase = "殘月"
    return {
        "elongation": round(elongation, 1),
        "phase": phase,
        "is_bright": elongation < 195,
    }


def score_moment(
    dt: datetime,
    birth_dt: datetime,
    birth_lat: float,
    birth_lon: float,
    event_key: str,
    event_location_lat: float = None,
    event_location_lon: float = None,
) -> dict:
    """
    評估某一時刻的綜合擇日分數
    = 天星弧角分 + 通書神煞分 + 太歲衝破分
    """
    rule = get_event_rule(event_key)
    if not rule:
        return {"score": 0, "details": ["無此事由規則"]}

    calc_lat = event_location_lat or birth_lat
    calc_lon = event_location_lon or birth_lon

    positions = get_planet_positions(dt)
    aspects   = get_all_aspects(positions)
    moon_phase = get_moon_phase(dt)

    try:
        houses = get_twelve_houses(dt, calc_lat, calc_lon)
    except Exception:
        houses = None

    score   = 0
    details = []

    # ══ A. 天星弧角評分 ══════════════════════════════════════════

    # A1. 吉星入關鍵宮
    if houses:
        for house_num, good_stars in rule.get("ideal_house_planets", {}).items():
            h_start = houses[house_num - 1]["lon"]
            h_end   = houses[house_num % 12]["lon"]
            for star in good_stars:
                if star in positions and _in_house(positions[star]["lon"], h_start, h_end):
                    pts = SCORE_WEIGHTS["吉星入關鍵宮"]
                    score += pts
                    details.append(f"+{pts} {star}入{_house_name(house_num)}（天星吉）")

        # A2. 凶星入忌宮
        for house_num, bad_stars in rule.get("avoid_house_planets", {}).items():
            h_start = houses[house_num - 1]["lon"]
            h_end   = houses[house_num % 12]["lon"]
            for star in bad_stars:
                if star in positions and _in_house(positions[star]["lon"], h_start, h_end):
                    pts = SCORE_WEIGHTS["凶星刑剋用事宮"]
                    score += pts
                    details.append(f"{pts} {star}入{_house_name(house_num)}（天星凶，大忌）")

        # A3. 命宮（ASC）相位
        asc_lon = houses[0]["lon"]
        for star, pos_data in positions.items():
            asp = calc_aspect(asc_lon, pos_data["lon"])
            if asp:
                if asp["aspect"] in ["合", "三合", "六合"] and star in BENEFIC_STARS:
                    pts = SCORE_WEIGHTS["吉星合相命宮"]
                    score += pts
                    details.append(f"+{pts} {star}與命宮{asp['aspect']}({asp['angle']}°)")
                elif asp["aspect"] in ["合", "對沖", "刑"] and star in MALEFIC_STARS:
                    pts = SCORE_WEIGHTS["凶星合相命宮"]
                    score += pts
                    details.append(f"{pts} {star}與命宮{asp['aspect']}({asp['angle']}°，忌)")
                if star in {"羅睺", "計都"} and asp["aspect"] == "對沖":
                    pts = SCORE_WEIGHTS["羅計沖命宮"]
                    score += pts
                    details.append(f"{pts} {star}對沖命宮（最忌）")

    # A4. 吉星互相吉角
    for asp in aspects:
        s1, s2 = asp["star1"], asp["star2"]
        if s1 in BENEFIC_STARS and s2 in BENEFIC_STARS:
            if asp["aspect"] == "三合":
                pts = SCORE_WEIGHTS["吉星三合相位"]
                score += pts
                details.append(f"+{pts} {s1}△{s2}三合({asp['angle']}°)")
            elif asp["aspect"] == "六合":
                pts = SCORE_WEIGHTS["吉星六合相位"]
                score += pts
                details.append(f"+{pts} {s1}⚹{s2}六合({asp['angle']}°)")
        elif (s1 in MALEFIC_STARS) != (s2 in MALEFIC_STARS):
            if asp["aspect"] in ["對沖", "刑"]:
                score -= 15
                details.append(f"-15 {s1}⊗{s2}{asp['aspect']}（凶傷吉）")

    # A5. 月相
    if moon_phase["phase"] in ["蛾眉月", "上弦月", "盈凸月", "望月"]:
        pts = SCORE_WEIGHTS["太陰光明"]
        score += pts
        details.append(f"+{pts} 月相光明（{moon_phase['phase']}）")
    elif moon_phase["phase"] in ["殘月", "晦月"]:
        score -= 5
        details.append(f"-5 月相晦暗（{moon_phase['phase']}）")

    # ══ B. 通書神煞 + 太歲衝破評分 ══════════════════════════════

    day_gan, day_zhi     = get_day_ganzhi(dt.year, dt.month, dt.day)
    month_gan, month_zhi = get_month_ganzhi(dt.year, dt.month, dt.day)
    hour_gan, hour_zhi   = get_hour_ganzhi(day_gan, dt.hour)
    birth_year_zhi       = DI_ZHI[(birth_dt.year - 4) % 12]

    shenshe = evaluate_shenshe(
        year=dt.year,
        month_zhi=month_zhi,
        day_gan=day_gan,
        day_zhi=day_zhi,
        hour_zhi=hour_zhi,
        birth_year_zhi=birth_year_zhi,
    )

    score += shenshe["通書總分"]
    for d in shenshe["通書明細"]:
        details.append(d)

    # ══ C. 納音五行相生相剋 ══════════════════════════════════════

    day_nayin  = get_nayin(day_gan, day_zhi)
    hour_nayin = get_nayin(hour_gan, hour_zhi)
    nayin_score, nayin_detail = _nayin_compatibility(day_nayin, hour_nayin, event_key)
    score += nayin_score
    if nayin_detail:
        details.append(nayin_detail)

    return {
        "score":      score,
        "details":    details,
        "positions":  positions,
        "aspects":    aspects,
        "houses":     houses,
        "moon_phase": moon_phase,
        "shenshe":    shenshe,
        "day_ganzhi": f"{day_gan}{day_zhi}",
        "day_nayin":  day_nayin,
        "hour_nayin": hour_nayin,
    }


# 納音五行相生相剋速查
_NAYIN_WUXING = {
    "金": ["海中金","爐中火","劍鋒金","白蠟金","沙中金","金箔金","釵釧金"],
    "木": ["大林木","楊柳木","松柏木","平地木","桑柘木","石榴木"],
    "水": ["澗下水","泉中水","長流水","天河水","大溪水","大海水"],
    "火": ["山頭火","山下火","霹靂火","覆燈火","天上火"],
    "土": ["路旁土","城頭土","屋上土","壁上土","大驛土","沙中土"],
}
_SHENG = {"金":"水","水":"木","木":"火","火":"土","土":"金"}
_KE   = {"金":"木","木":"土","土":"水","水":"火","火":"金"}


def _get_nayin_element(nayin: str) -> str:
    for el, lst in _NAYIN_WUXING.items():
        if nayin in lst:
            return el
    # fallback: 從名稱猜
    for el in ["金","木","水","火","土"]:
        if el in nayin:
            return el
    return "土"


def _nayin_compatibility(day_nayin: str, hour_nayin: str, event_key: str) -> tuple:
    day_el  = _get_nayin_element(day_nayin)
    hour_el = _get_nayin_element(hour_nayin)
    if _SHENG.get(day_el) == hour_el:
        return +8, f"+8 納音：日{day_nayin}({day_el})生時{hour_nayin}({hour_el})，相生吉"
    elif _SHENG.get(hour_el) == day_el:
        return +5, f"+5 納音：時{hour_nayin}({hour_el})生日{day_nayin}({day_el})，有情吉"
    elif _KE.get(day_el) == hour_el:
        return -8, f"-8 納音：日{day_nayin}({day_el})剋時{hour_nayin}({hour_el})，稍凶"
    elif _KE.get(hour_el) == day_el:
        return -5, f"-5 納音：時{hour_nayin}({hour_el})剋日{day_nayin}({day_el})，稍凶"
    else:
        return  0, ""


# ── 掃描最佳時機 ─────────────────────────────────────────────

def find_best_datetimes(
    birth_dt: datetime,
    birth_lat: float,
    birth_lon: float,
    event_key: str,
    search_start: datetime,
    search_end: datetime,
    event_lat: float = None,
    event_lon: float = None,
    top_n: int = 5,
    step_minutes: int = 60,
) -> list:
    results = []
    current = search_start
    while current <= search_end:
        result = score_moment(
            current, birth_dt, birth_lat, birth_lon,
            event_key, event_lat, event_lon
        )
        result["datetime"]     = current.strftime("%Y-%m-%d %H:%M")
        result["datetime_obj"] = current
        results.append(result)
        current += timedelta(minutes=step_minutes)

    results.sort(key=lambda x: x["score"], reverse=True)

    filtered, seen = [], set()
    for r in results:
        wk = r["datetime_obj"].strftime("%Y-%m-%d") + str(r["datetime_obj"].hour // 2)
        if wk not in seen:
            filtered.append(r)
            seen.add(wk)
        if len(filtered) >= top_n:
            break
    return filtered


# ── 完整報告 ─────────────────────────────────────────────────

def generate_report(
    best_result: dict,
    event_key: str,
    user_name: str,
    birth_dt: datetime,
    direction: str = None,
) -> dict:
    rule    = get_event_rule(event_key)
    dt_obj  = best_result["datetime_obj"]
    dt_str  = best_result["datetime"]

    day_gan, day_zhi     = get_day_ganzhi(dt_obj.year, dt_obj.month, dt_obj.day)
    month_gan, month_zhi = get_month_ganzhi(dt_obj.year, dt_obj.month, dt_obj.day)
    hour_gan, hour_zhi   = get_hour_ganzhi(day_gan, dt_obj.hour)
    shichen              = get_shichen_name(dt_obj.hour)

    day_nayin  = get_nayin(day_gan, day_zhi)
    month_nayin= get_nayin(month_gan, month_zhi)
    hour_nayin = get_nayin(hour_gan, hour_zhi)

    prayer = get_prayer(event_key, user_name, {
        "年月日": dt_str.split(" ")[0],
        "時辰":   shichen,
    })

    direction_tip = ""
    if direction and direction in DIRECTION_RULES:
        d_rule = DIRECTION_RULES[direction]
        direction_tip = f"用事方位【{direction}】，五行屬{d_rule['五行']}，宜{'/'.join(d_rule['吉星'][:2])}照臨。"

    shenshe = best_result.get("shenshe", {})
    jianshen_info = shenshe.get("建除神", {})
    huang_info    = shenshe.get("黃道判斷", {})
    taisui_info   = shenshe.get("太歲判斷", {})

    precise_note = (
        f"建議在 {dt_str} 前後5分鐘內開始行事。\n"
        f"時辰：{shichen}（{hour_gan}{hour_zhi}時）\n"
        f"日柱：{day_gan}{day_zhi}  納音：{day_nayin}\n"
        f"月柱：{month_gan}{month_zhi}  納音：{month_nayin}\n"
        f"時柱：{hour_gan}{hour_zhi}  納音：{hour_nayin}\n"
        f"建除：{jianshen_info.get('建除神','')}日（{jianshen_info.get('性質','')}）\n"
        f"黃道：{huang_info.get('性質','')}【{huang_info.get('神煞','')}】\n"
        f"太歲：{taisui_info.get('流年太歲','')}  {taisui_info.get('判斷',[{}])[0].get('desc','')}"
    )

    return {
        "推薦時間":     dt_str,
        "時辰":         shichen,
        "時柱干支":     f"{hour_gan}{hour_zhi}",
        "日柱干支":     f"{day_gan}{day_zhi}",
        "月柱干支":     f"{month_gan}{month_zhi}",
        "日納音":       day_nayin,
        "月納音":       month_nayin,
        "時納音":       hour_nayin,
        "建除神":       jianshen_info.get("建除神", ""),
        "建除性質":     jianshen_info.get("性質", ""),
        "建除說明":     jianshen_info.get("說明", ""),
        "黃道神煞":     huang_info.get("神煞", ""),
        "黃道性質":     huang_info.get("性質", ""),
        "流年太歲":     taisui_info.get("流年太歲", ""),
        "太歲判斷":     [i.get("desc","") for i in taisui_info.get("判斷", [])],
        "天星評分":     best_result["score"],
        "評分明細":     best_result["details"],
        "月相":         best_result.get("moon_phase", {}).get("phase", ""),
        "精準時間說明": precise_note,
        "方位提示":     direction_tip,
        "祭祀注意事項": rule.get("ritual_notes", []),
        "天星擇日要點": rule.get("notes", []),
        "祈禱文":       prayer,
        "七政四餘位置": {k: f"{v['sign']}座{v['deg_in_sign']:.1f}°"
                         for k, v in best_result.get("positions", {}).items()},
    }
