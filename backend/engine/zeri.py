"""
zeri.py — 擇日主引擎

流程:
  1. 由命主出生資料算八字(bazi)。
  2. 取事由規則(almanac.EVENT_RULES)。
  3. 掃描 [起始,結束] 每一天的「喜用時辰」,於時辰內逐步(預設每 12 分鐘)
     計算上升點(命宮)隨時間變化,挑出該日天星評分最高的「精準時刻」。
  4. 綜合天星(星曜入宮 + 相位)+ 通書(建除/黃黑道)+ 太歲 + 納音 + 月相 + 時辰
     得總分,逐日取最佳,再跨日排序取前 N。

評分權重集中於 WEIGHTS,便於老師審閱與調整。
"""
from __future__ import annotations
from datetime import datetime, timedelta
from . import astro, ganzhi, almanac, bazi

# ── 星曜分類 ──
BENEFIC = ["太陽", "太陰", "木星", "金星", "紫氣"]   # 吉星
MALEFIC = ["火星", "土星", "羅睺", "計都", "月孛"]   # 凶星
# 水星為中性,於需口才之事(談判)視為助力

# ── 相位定義:名稱、目標角、容許度、顯示符號 ──
ASPECTS = [
    ("合",   0,   8, "☌"),
    ("六合", 60,  6, "⚹"),
    ("三合", 120, 8, "△"),
    ("刑",   90,  6, "□"),
    ("對沖", 180, 8, "⊗"),
]

# ── 評分權重(可調)──
WEIGHTS = {
    "benefic_in_命宮": 30,        # 吉星入命宮
    "benefic_in_event_house": 30, # 吉星入該事由喜用之宮
    "benefic_in_good_house": 12,  # 吉星入泛吉宮(田宅/官祿/遷移/財帛)
    "malefic_in_命宮": -18,
    "malefic_in_田宅": -12,
    "aspect_benefic_命宮": {"合": 20, "六合": 15, "三合": 20, "刑": -10, "對沖": -10},
    "aspect_malefic_命宮": {"合": -15, "六合": 0, "三合": 0, "刑": -10, "對沖": -12},
    "pair_benefic": {"合": 12, "六合": 10, "三合": 12, "刑": -6, "對沖": -8},
    "malefic_chong_benefic": -12,
    "moon_bright": 8,
    "moon_dark": -5,
    "jianchu": {"吉": 8, "平": 0, "凶": -8},
    "huangdao": 10,
    "heidao": -10,
    "prefer_hour": 8,
}
GOOD_HOUSES = {4, 9, 10, 2}   # 泛吉宮


def _classify_aspect(sep: float):
    """回傳 (相位名, 符號, |偏差|) 或 None。"""
    best = None
    for name, target, orb, sym in ASPECTS:
        diff = abs(sep - target)
        if diff <= orb:
            if best is None or diff < best[2]:
                best = (name, sym, round(diff, 2))
    return best


def _hour_windows(prefer_hours):
    """時支 → (起始小時, 結束小時) 鐘面範圍。"""
    table = {
        "子": (23, 25), "丑": (1, 3), "寅": (3, 5), "卯": (5, 7), "辰": (7, 9),
        "巳": (9, 11), "午": (11, 13), "未": (13, 15), "申": (15, 17),
        "酉": (17, 19), "戌": (19, 21), "亥": (21, 23),
    }
    return [(h, table[h]) for h in prefer_hours if h in table]


def _score_moment(dt_local, ev_lat, ev_lon, rule, pos, moon, planet_pairs_cache):
    """
    對某一鐘面時刻計分。pos/moon 為該時辰共用之星曆(變動極小),
    上升點(命宮)隨時刻重算。回傳 (分數, details[], 結構化明細)。
    """
    dt_utc = dt_local - timedelta(hours=8)
    asc = astro.ascendant(dt_utc, ev_lat, ev_lon)
    details = []
    score = 0
    star_houses = {}

    # ── 星曜入宮 ──
    event_houses = set(rule["benefic_houses"])
    for star in BENEFIC + ["水星"]:
        h = astro.house_of(pos[star], asc)
        star_houses[star] = h
        if star in MALEFIC:
            continue
        if star in BENEFIC:
            if h == 1:
                score += WEIGHTS["benefic_in_命宮"]
                details.append(f"+{WEIGHTS['benefic_in_命宮']} {star}入命宮（天星吉）")
            elif h in event_houses:
                score += WEIGHTS["benefic_in_event_house"]
                details.append(f"+{WEIGHTS['benefic_in_event_house']} {star}入{astro.house_name(h)}（合事由）")
            elif h in GOOD_HOUSES:
                score += WEIGHTS["benefic_in_good_house"]
                details.append(f"+{WEIGHTS['benefic_in_good_house']} {star}入{astro.house_name(h)}")
    for star in MALEFIC:
        h = astro.house_of(pos[star], asc)
        star_houses[star] = h
        if h == 1:
            score += WEIGHTS["malefic_in_命宮"]
            details.append(f"{WEIGHTS['malefic_in_命宮']} {star}入命宮（凶星犯命）")
        elif h == 4:
            score += WEIGHTS["malefic_in_田宅"]
            details.append(f"{WEIGHTS['malefic_in_田宅']} {star}入田宅宮（凶）")

    # ── 星曜對命宮之相位 ──
    for star in BENEFIC:
        asp = _classify_aspect(astro.ang_sep(pos[star], asc))
        if asp:
            name, sym, diff = asp
            w = WEIGHTS["aspect_benefic_命宮"].get(name, 0)
            if w:
                score += w
                sign = "+" if w > 0 else ""
                details.append(f"{sign}{w} {star}{sym}命宮{name}({diff}°)")
    for star in MALEFIC:
        asp = _classify_aspect(astro.ang_sep(pos[star], asc))
        if asp:
            name, sym, diff = asp
            w = WEIGHTS["aspect_malefic_命宮"].get(name, 0)
            if w:
                score += w
                details.append(f"{w} {star}{sym}命宮{name}({diff}°，凶傷吉)")

    # ── 吉星之間互拱(僅在共用快取算一次,這裡引用)──
    for line, w in planet_pairs_cache:
        score += w
        sign = "+" if w > 0 else ""
        details.append(f"{sign}{w} {line}")

    # ── 月相 ──
    if rule.get("need_bright_moon"):
        if moon["is_bright"]:
            score += WEIGHTS["moon_bright"]
            details.append(f"+{WEIGHTS['moon_bright']} 月相光明（{moon['phase']}）")
        else:
            score += WEIGHTS["moon_dark"]
            details.append(f"{WEIGHTS['moon_dark']} 月相晦暗（{moon['phase']}）")

    return score, details, asc, star_houses


def _planet_pairs(pos):
    """吉星之間 / 凶星沖吉星 的相位(日內近似不變,快取)。"""
    out = []
    for i in range(len(BENEFIC)):
        for j in range(i + 1, len(BENEFIC)):
            a, b = BENEFIC[i], BENEFIC[j]
            asp = _classify_aspect(astro.ang_sep(pos[a], pos[b]))
            if asp:
                name, sym, diff = asp
                w = WEIGHTS["pair_benefic"].get(name, 0)
                if w:
                    out.append((f"{a}{sym}{b}{name}({diff}°)", w))
    for m in MALEFIC:
        for b in BENEFIC:
            sep = astro.ang_sep(pos[m], pos[b])
            asp = _classify_aspect(sep)
            if asp and asp[0] == "對沖":
                out.append((f"{m}⊗{b}對沖（凶傷吉）", WEIGHTS["malefic_chong_benefic"]))
    return out


def run(payload: dict) -> dict:
    # ── 命主八字 ──
    birth_local = datetime.strptime(payload["birth_datetime"], "%Y-%m-%d %H:%M")
    bl = payload["birth_location"]
    user_bazi = bazi.analyze(birth_local, float(bl["lat"]), float(bl["lon"]))

    # ── 事由 ──
    event_key = payload.get("event_key", "祭祖")
    rule = almanac.event_rule(event_key)

    ev = payload["event_location"]
    ev_lat, ev_lon = float(ev["lat"]), float(ev["lon"])
    direction = ev.get("direction", "")
    user_name = payload.get("user_name") or "弟子"
    top_n = int(payload.get("top_n", 5))

    start = datetime.strptime(payload["search_start"], "%Y-%m-%d").date()
    end = datetime.strptime(payload["search_end"], "%Y-%m-%d").date()
    if end < start:
        start, end = end, start
    # 安全上限:最多掃 92 天
    if (end - start).days > 92:
        end = start + timedelta(days=92)

    windows = _hour_windows(rule["prefer_hours"]) or _hour_windows(["午"])
    birth_year_zhi = user_bazi["生年支"]

    daily_best = []
    cur = start
    while cur <= end:
        best_for_day = None
        for hour_zhi, (h0, h1) in windows:
            # 該時辰中心時刻計算星曆(日內近似不變)
            center_local = datetime(cur.year, cur.month, cur.day, h0 % 24, 0) + timedelta(hours=1)
            if h0 >= 23:  # 子時跨日,簡化以 23:30 為中心
                center_local = datetime(cur.year, cur.month, cur.day, 23, 30)
            center_utc = center_local - timedelta(hours=8)
            pos = astro.planet_positions(center_utc)
            moon = astro.moon_phase(center_utc)
            pairs = _planet_pairs(pos)

            # 時辰內逐步掃描(每 12 分鐘),挑命宮最佳之刻
            step = 12
            t = h0 * 60
            t_end = h1 * 60
            while t < t_end:
                hh, mm = divmod(t, 60)
                dt_local = datetime(cur.year, cur.month, cur.day) + timedelta(hours=hh, minutes=mm)
                s, details, asc, star_houses = _score_moment(
                    dt_local, ev_lat, ev_lon, rule, pos, moon, pairs)
                if best_for_day is None or s > best_for_day["_score_star"]:
                    best_for_day = {
                        "dt_local": dt_local, "hour_zhi": hour_zhi,
                        "_score_star": s, "_details": list(details),
                        "asc": asc, "pos": pos, "moon": moon,
                        "star_houses": star_houses,
                    }
                t += step
        if best_for_day:
            entry = _finalize(best_for_day, user_bazi, rule, event_key,
                              direction, user_name, birth_year_zhi)
            daily_best.append(entry)
        cur += timedelta(days=1)

    daily_best.sort(key=lambda e: e["天星評分"], reverse=True)
    results = daily_best[:top_n]

    return {
        "ok": True,
        "event": rule["title"],
        "event_rule": {"notes": rule["notes"], "ritual_notes": rule["ritual_notes"]},
        "search_range": f"{start.isoformat()} ~ {end.isoformat()}",
        "user_bazi": user_bazi,
        "results": results,
    }


def _finalize(b, user_bazi, rule, event_key, direction, user_name, birth_year_zhi):
    """把單日最佳時刻組裝成完整結果(含通書/太歲/納音/祈禱文)。"""
    dt_local = b["dt_local"]
    dt_utc = dt_local - timedelta(hours=8)
    score = b["_score_star"]
    details = b["_details"]

    # 四柱(時辰已由掃描窗 hour_zhi 決定)
    day_gz = ganzhi.day_pillar(dt_local)
    month_gz = ganzhi.month_pillar(dt_utc, ganzhi.year_pillar(dt_utc)[0])
    year_gz = ganzhi.year_pillar(dt_utc)
    hour_zhi = b["hour_zhi"]
    hour_gz = ganzhi.hour_pillar(day_gz[0], hour_zhi)

    day_zhi = day_gz[1]
    month_zhi = month_gz[1]

    # 通書神煞
    jc = almanac.jianchu_god(month_zhi, day_zhi)
    hh = almanac.huanghei_god(month_zhi, day_zhi)
    score += WEIGHTS["jianchu"][jc["性質"]]
    sgn = "+" if WEIGHTS["jianchu"][jc["性質"]] >= 0 else ""
    details.append(f"{sgn}{WEIGHTS['jianchu'][jc['性質']]} 建除：{jc['建除神']}日（{jc['性質']}）— {jc['說明']}")
    if hh["黃道"]:
        score += WEIGHTS["huangdao"]
        details.append(f"+{WEIGHTS['huangdao']} 黃道吉日【{hh['神煞']}】")
    else:
        score += WEIGHTS["heidao"]
        details.append(f"{WEIGHTS['heidao']} 黑道凶日【{hh['神煞']}】")

    # 太歲
    liunian_zhi = year_gz[1]
    ts = almanac.taisui_judge(liunian_zhi, birth_year_zhi, day_zhi)
    score += ts["太歲扣分"]
    for j in ts["判斷"]:
        if j["type"] != "無礙":
            details.append(f"{ts['太歲扣分']} 太歲：{j['desc']}")
            break

    # 納音生剋
    day_nayin = ganzhi.nayin_of(day_gz)
    hour_nayin = ganzhi.nayin_of(hour_gz)
    nyr = almanac.nayin_relation(day_nayin, hour_nayin)
    score += nyr["分數"]
    if nyr["分數"]:
        sgn = "+" if nyr["分數"] > 0 else ""
        details.append(f"{sgn}{nyr['分數']} 納音：{nyr['說明']}")

    # 時辰喜用
    if hour_zhi in rule["prefer_hours"]:
        score += WEIGHTS["prefer_hour"]
        details.append(f"+{WEIGHTS['prefer_hour']} 時辰合用（{ganzhi.hour_label(hour_zhi)}）")

    # 方位
    dir_hint = almanac.direction_hint(direction)

    # 祈禱文
    date_str = dt_local.strftime("%Y-%m-%d")
    hour_label = ganzhi.hour_label(hour_zhi)
    prayer = almanac.make_prayer(event_key, user_name, date_str, hour_label)

    # 命宮顯示
    asc_palace = astro.deg_to_palace(b["asc"])

    # 精準時間說明
    precise = (
        f"建議在 {dt_local.strftime('%Y-%m-%d %H:%M')} 前後 6 分鐘內開始行事。\n"
        f"命宮（上升）：{asc_palace}\n"
        f"時辰：{hour_label}（{hour_gz}時）\n"
        f"日柱：{day_gz}　納音：{day_nayin}\n"
        f"月柱：{month_gz}　納音：{ganzhi.nayin_of(month_gz)}\n"
        f"時柱：{hour_gz}　納音：{hour_nayin}\n"
        f"建除：{jc['建除神']}日（{jc['性質']}）\n"
        f"黃道：{hh['性質']}【{hh['神煞']}】\n"
        f"太歲：{liunian_zhi}年　{ts['判斷'][0]['desc']}"
    )

    return {
        "推薦時間": dt_local.strftime("%Y-%m-%d %H:%M"),
        "天星評分": score,
        "日柱干支": day_gz, "月柱干支": month_gz, "時柱干支": hour_gz,
        "時辰": hour_label,
        "命宮": asc_palace,
        "建除神": jc["建除神"], "建除性質": jc["性質"], "建除說明": jc["說明"],
        "黃道神煞": hh["神煞"], "黃道性質": hh["性質"], "黃道說明": hh["說明"],
        "月相": b["moon"]["phase"], "月相光明": b["moon"]["is_bright"],
        "太歲判斷": [j["desc"] for j in ts["判斷"]],
        "日納音": day_nayin, "時納音": hour_nayin, "納音關係": nyr["關係"],
        "評分明細": details,
        "七政四餘位置": astro.positions_as_palace(b["pos"]),
        "星曜入宮": {k: astro.house_name(v) for k, v in b["star_houses"].items()},
        "天星擇日要點": rule["notes"],
        "祭祀注意事項": rule["ritual_notes"],
        "方位提示": dir_hint,
        "祈禱文": prayer,
        "精準時間說明": precise,
    }
