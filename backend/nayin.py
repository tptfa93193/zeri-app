"""
nayin.py — 納音五行、通書神煞、流年太歲衝破判斷
"""

from datetime import date

TIAN_GAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
DI_ZHI   = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]

# ── 納音五行（六十甲子對照表）────────────────────────────────
# 每兩個干支共用一納音，順序為甲子/乙丑→海中金，以此類推
NAYIN_60 = [
    "海中金", "海中金",   # 甲子 乙丑
    "爐中火", "爐中火",   # 丙寅 丁卯
    "大林木", "大林木",   # 戊辰 己巳
    "路旁土", "路旁土",   # 庚午 辛未
    "劍鋒金", "劍鋒金",   # 壬申 癸酉
    "山頭火", "山頭火",   # 甲戌 乙亥
    "澗下水", "澗下水",   # 丙子 丁丑
    "城頭土", "城頭土",   # 戊寅 己卯
    "白蠟金", "白蠟金",   # 庚辰 辛巳
    "楊柳木", "楊柳木",   # 壬午 癸未
    "泉中水", "泉中水",   # 甲申 乙酉
    "屋上土", "屋上土",   # 丙戌 丁亥
    "霹靂火", "霹靂火",   # 戊子 己丑
    "松柏木", "松柏木",   # 庚寅 辛卯
    "長流水", "長流水",   # 壬辰 癸巳
    "沙中金", "沙中金",   # 甲午 乙未
    "山下火", "山下火",   # 丙申 丁酉
    "平地木", "平地木",   # 戊戌 己亥
    "壁上土", "壁上土",   # 庚子 辛丑
    "金箔金", "金箔金",   # 壬寅 癸卯
    "覆燈火", "覆燈火",   # 甲辰 乙巳
    "天河水", "天河水",   # 丙午 丁未
    "大驛土", "大驛土",   # 戊申 己酉
    "釵釧金", "釵釧金",   # 庚戌 辛亥
    "桑柘木", "桑柘木",   # 壬子 癸丑
    "大溪水", "大溪水",   # 甲寅 乙卯
    "沙中土", "沙中土",   # 丙辰 丁巳
    "天上火", "天上火",   # 戊午 己未
    "石榴木", "石榴木",   # 庚申 辛酉
    "大海水", "大海水",   # 壬戌 癸亥
]


def get_nayin(gan: str, zhi: str) -> str:
    """取得干支對應的納音五行"""
    gan_idx = TIAN_GAN.index(gan)
    zhi_idx = DI_ZHI.index(zhi)
    # 60甲子序號
    jiazi_idx = (gan_idx * 6 + zhi_idx * 5) % 60
    # 每兩個一組
    nayin_idx = jiazi_idx // 2
    return NAYIN_60[jiazi_idx]


def get_jiazi_index(gan: str, zhi: str) -> int:
    """取得干支在六十甲子中的序號（0-59）"""
    gan_idx = TIAN_GAN.index(gan)
    zhi_idx = DI_ZHI.index(zhi)
    for i in range(60):
        if TIAN_GAN[i % 10] == gan and DI_ZHI[i % 12] == zhi:
            return i
    return 0


# ── 建除十二神 ────────────────────────────────────────────────
# 從月建地支起「建」，順數十二神
JIANSHEN_12 = ["建", "除", "滿", "平", "定", "執", "破", "危", "成", "收", "開", "閉"]

JIANSHEN_NATURE = {
    "建": "吉",  # 建日宜開基動土
    "除": "吉",  # 除日宜除舊布新
    "滿": "吉",  # 滿日宜求財置產
    "平": "吉",  # 平日宜平和諸事
    "定": "吉",  # 定日宜祭祀嫁娶
    "執": "凶",  # 執日宜收藏
    "破": "大凶", # 破日萬事不宜
    "危": "凶",  # 危日宜靜不宜動
    "成": "吉",  # 成日諸事皆成
    "收": "吉",  # 收日宜收斂
    "開": "吉",  # 開日宜開市開業
    "閉": "凶",  # 閉日宜閉藏
}

# 月支與建日地支對照（正月建寅，起建）
MONTH_ZHI_SEQ = ["寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥", "子", "丑"]


def get_jianshen(month_zhi: str, day_zhi: str) -> dict:
    """
    計算建除十二神
    month_zhi: 月柱地支（月令）
    day_zhi: 日柱地支
    """
    month_idx = DI_ZHI.index(month_zhi)
    day_idx = DI_ZHI.index(day_zhi)
    diff = (day_idx - month_idx) % 12
    shen = JIANSHEN_12[diff]
    return {
        "建除神": shen,
        "性質": JIANSHEN_NATURE[shen],
        "說明": _jianshen_desc(shen),
    }


def _jianshen_desc(shen: str) -> str:
    descs = {
        "建": "建日：宜祈福、出行、開基，忌嫁娶、入宅",
        "除": "除日：宜沐浴、掃舍、求醫，宜除舊迎新",
        "滿": "滿日：宜求財、置產、嫁娶，忌喪葬",
        "平": "平日：諸事平平，宜修造、出行",
        "定": "定日：宜祭祀、嫁娶、立契，諸事宜安定",
        "執": "執日：宜收藏、捕獵，忌嫁娶、開市",
        "破": "破日：大凶，萬事不宜，百事忌動",
        "危": "危日：宜安床，忌登高、出行、動土",
        "成": "成日：諸事皆成，宜嫁娶、開市、祈福",
        "收": "收日：宜收斂、斂財，忌出行、葬",
        "開": "開日：宜開市、出行、祈福、嫁娶",
        "閉": "閉日：宜閉藏、補垣，忌嫁娶、開市",
    }
    return descs.get(shen, "")


# ── 黃道黑道吉凶神 ────────────────────────────────────────────
# 以日支起，配合月支，判斷黃道/黑道日
# 通書以月支為基準，每月黃道神位置固定

# 子午卯酉月：青龍在子位起
# 黃道六神：青龍、明堂、金匱、天德、玉堂、司命
# 黑道六神：天刑、朱雀、白虎、天牢、玄武、勾陳

HUANGDAO_PATTERN = {
    # 月支 -> 黃道日支列表（6個黃道吉日）
    "寅": ["子", "丑", "卯", "巳", "未", "申"],  # 青龍子 明堂丑 ...
    "卯": ["丑", "寅", "辰", "午", "申", "酉"],
    "辰": ["寅", "卯", "巳", "未", "酉", "戌"],
    "巳": ["卯", "辰", "午", "申", "戌", "亥"],
    "午": ["辰", "巳", "未", "酉", "亥", "子"],
    "未": ["巳", "午", "申", "戌", "子", "丑"],
    "申": ["午", "未", "酉", "亥", "丑", "寅"],
    "酉": ["未", "申", "戌", "子", "寅", "卯"],
    "戌": ["申", "酉", "亥", "丑", "卯", "辰"],
    "亥": ["酉", "戌", "子", "寅", "辰", "巳"],
    "子": ["戌", "亥", "丑", "卯", "巳", "午"],
    "丑": ["亥", "子", "寅", "辰", "午", "未"],
}

HUANGDAO_GODS = ["青龍", "明堂", "金匱", "天德", "玉堂", "司命"]
HEIDAO_GODS   = ["天刑", "朱雀", "白虎", "天牢", "玄武", "勾陳"]


def get_huangdao(month_zhi: str, day_zhi: str) -> dict:
    """判斷當日是否黃道吉日或黑道凶日"""
    huang_days = HUANGDAO_PATTERN.get(month_zhi, [])
    month_idx = DI_ZHI.index(month_zhi)
    day_idx = DI_ZHI.index(day_zhi)
    pos = (day_idx - month_idx) % 12

    # 黃道神在固定位置（0,1,3,5,7,8 = 黃道；2,4,6,9,10,11 = 黑道）
    huangdao_positions = [0, 1, 3, 5, 7, 8]  # 寅月起青龍在寅
    heidao_positions   = [2, 4, 6, 9, 10, 11]

    all_gods = ["青龍", "天刑", "朱雀", "金匱", "天德", "白虎",
                "玉堂", "天牢", "玄武", "司命", "勾陳", "明堂"]
    god_name = all_gods[pos]

    is_huang = god_name in HUANGDAO_GODS
    return {
        "神煞": god_name,
        "黃道": is_huang,
        "黑道": not is_huang,
        "性質": "黃道吉日" if is_huang else "黑道凶日",
        "說明": f"{'黃道吉神' if is_huang else '黑道凶神'}【{god_name}】",
    }


# ── 流年太歲衝破判斷 ─────────────────────────────────────────
# 太歲 = 流年地支
# 六沖關係
LIUCHONG = {
    "子": "午", "午": "子",
    "丑": "未", "未": "丑",
    "寅": "申", "申": "寅",
    "卯": "酉", "酉": "卯",
    "辰": "戌", "戌": "辰",
    "巳": "亥", "亥": "巳",
}

# 六害
LIUHAI = {
    "子": "未", "未": "子",
    "丑": "午", "午": "丑",
    "寅": "巳", "巳": "寅",
    "卯": "辰", "辰": "卯",
    "申": "亥", "亥": "申",
    "酉": "戌", "戌": "酉",
}

# 三刑
SANXING = {
    "寅": "巳", "巳": "申", "申": "寅",  # 寅巳申三刑
    "丑": "戌", "戌": "未", "未": "丑",  # 丑戌未三刑
    "子": "卯", "卯": "子",              # 子卯相刑
}


def get_taisui_year(year: int) -> str:
    """取得流年太歲地支"""
    return DI_ZHI[(year - 4) % 12]


def check_taisui_conflict(year: int, day_zhi: str, year_zhi_birth: str = None) -> dict:
    """
    檢查日支與流年太歲的關係
    year: 用事年份
    day_zhi: 當日地支
    year_zhi_birth: 命主出生年支（用於犯太歲個人判斷）
    """
    taisui_zhi = get_taisui_year(year)
    results = []
    score_penalty = 0

    # 日支與太歲關係
    if day_zhi == taisui_zhi:
        results.append({"type": "值太歲", "severity": "中凶", "desc": f"日支{day_zhi}值太歲，宜謹慎行事"})
        score_penalty -= 15
    elif LIUCHONG.get(day_zhi) == taisui_zhi:
        results.append({"type": "衝太歲", "severity": "大凶", "desc": f"日支{day_zhi}沖太歲{taisui_zhi}，大忌動土嫁娶"})
        score_penalty -= 30
    elif LIUHAI.get(day_zhi) == taisui_zhi:
        results.append({"type": "害太歲", "severity": "小凶", "desc": f"日支{day_zhi}害太歲，稍有阻礙"})
        score_penalty -= 10
    elif SANXING.get(day_zhi) == taisui_zhi:
        results.append({"type": "刑太歲", "severity": "中凶", "desc": f"日支{day_zhi}刑太歲，宜靜不宜動"})
        score_penalty -= 20

    # 命主個人犯太歲
    if year_zhi_birth:
        if year_zhi_birth == taisui_zhi:
            results.append({"type": "本命年", "severity": "中凶", "desc": f"命主本命年（{year_zhi_birth}年），凡事宜謹慎"})
            score_penalty -= 10
        elif LIUCHONG.get(year_zhi_birth) == taisui_zhi:
            results.append({"type": "沖太歲", "severity": "大凶", "desc": f"命主生肖{year_zhi_birth}沖太歲，大事宜避"})
            score_penalty -= 25

    if not results:
        results.append({"type": "安太歲", "severity": "無礙", "desc": f"日支{day_zhi}與太歲{taisui_zhi}無衝刑害，安太歲"})

    return {
        "流年太歲": taisui_zhi,
        "年份": year,
        "判斷": results,
        "太歲扣分": score_penalty,
    }


# ── 歲破日 ──────────────────────────────────────────────────
def is_suipo(year: int, day_zhi: str) -> bool:
    """歲破日：日支與太歲六沖"""
    taisui = get_taisui_year(year)
    return LIUCHONG.get(day_zhi) == taisui


# ── 月破日 ──────────────────────────────────────────────────
def is_yuepо(month_zhi: str, day_zhi: str) -> bool:
    """月破日：日支與月支六沖"""
    return LIUCHONG.get(day_zhi) == month_zhi


# ── 三合局 ──────────────────────────────────────────────────
SANHЕ = {
    "申子辰": "水局", "亥卯未": "木局",
    "寅午戌": "火局", "巳酉丑": "金局",
}


def get_sanhe(day_zhi: str, hour_zhi: str, month_zhi: str) -> str | None:
    """判斷日支+時支+月支是否構成三合局"""
    combo = frozenset([day_zhi, hour_zhi, month_zhi])
    for k, v in SANHЕ.items():
        if frozenset(k) == combo:
            return v
    return None


# ── 合併神煞評估 ────────────────────────────────────────────
def evaluate_shenshe(
    year: int,
    month_zhi: str,
    day_gan: str,
    day_zhi: str,
    hour_zhi: str,
    birth_year_zhi: str = None,
) -> dict:
    """
    綜合評估通書神煞 + 太歲衝破
    回傳評分加減與詳細說明
    """
    total_score = 0
    details = []

    # 1. 建除十二神
    jianshen = get_jianshen(month_zhi, day_zhi)
    nat = jianshen["性質"]
    if nat == "吉":
        total_score += 8
        details.append(f"+8 建除：{jianshen['建除神']}日（{nat}）— {jianshen['說明'][:15]}")
    elif nat == "大凶":
        total_score -= 20
        details.append(f"-20 建除：{jianshen['建除神']}日（{nat}）— {jianshen['說明'][:15]}")
    elif nat == "凶":
        total_score -= 10
        details.append(f"-10 建除：{jianshen['建除神']}日（{nat}）— {jianshen['說明'][:15]}")

    # 2. 黃道黑道
    huang = get_huangdao(month_zhi, day_zhi)
    if huang["黃道"]:
        total_score += 10
        details.append(f"+10 {huang['性質']}【{huang['神煞']}】")
    else:
        total_score -= 10
        details.append(f"-10 {huang['性質']}【{huang['神煞']}】")

    # 3. 太歲衝破
    taisui = check_taisui_conflict(year, day_zhi, birth_year_zhi)
    total_score += taisui["太歲扣分"]
    for item in taisui["判斷"]:
        if item["severity"] != "無礙":
            details.append(f"{taisui['太歲扣分']} 太歲：{item['desc']}")
        else:
            details.append(f"+0 太歲：{item['desc']}")

    # 4. 歲破/月破
    if is_suipo(year, day_zhi):
        total_score -= 25
        details.append(f"-25 歲破日！日支{day_zhi}沖太歲，大凶，萬事不宜")
    if is_yuepо(month_zhi, day_zhi):
        total_score -= 15
        details.append(f"-15 月破日！日支{day_zhi}沖月建{month_zhi}，忌重要事務")

    return {
        "建除神": jianshen,
        "黃道判斷": huang,
        "太歲判斷": taisui,
        "通書總分": total_score,
        "通書明細": details,
    }
