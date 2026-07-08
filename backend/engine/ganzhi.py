"""
ganzhi.py — 干支曆(四柱)計算與五行 / 納音對照表

重點:
  - 年柱、月柱以「節氣」(太陽真黃經)為界,修正原版以曆月近似造成的月柱誤差。
  - 日柱以連續六十甲子推算(子初 23:00 換日)。
  - 時柱以五鼠遁,並可用真太陽時定時辰。
  - 提供地支藏干、六十甲子納音、五行生剋等工具。

所有需要太陽黃經的計算都接 astro.sun_lon(UTC)。輸入若為台灣時間,先在 zeri 層轉 UTC。
"""
from __future__ import annotations
from datetime import datetime, timedelta, date
from . import astro

TIANGAN = "甲乙丙丁戊己庚辛壬癸"
DIZHI = "子丑寅卯辰巳午未申酉戌亥"

GAN_WUXING = {"甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土",
              "己": "土", "庚": "金", "辛": "金", "壬": "水", "癸": "水"}
GAN_YINYANG = {"甲": "陽", "乙": "陰", "丙": "陽", "丁": "陰", "戊": "陽",
               "己": "陰", "庚": "陽", "辛": "陰", "壬": "陽", "癸": "陰"}
ZHI_WUXING = {"子": "水", "丑": "土", "寅": "木", "卯": "木", "辰": "土",
              "巳": "火", "午": "火", "未": "土", "申": "金", "酉": "金",
              "戌": "土", "亥": "水"}
ZHI_SHENGXIAO = {"子": "鼠", "丑": "牛", "寅": "虎", "卯": "兔", "辰": "龍",
                 "巳": "蛇", "午": "馬", "未": "羊", "申": "猴", "酉": "雞",
                 "戌": "狗", "亥": "豬"}

# 地支藏干(本氣、中氣、餘氣),用於八字五行統計
ZHI_CANGGAN = {
    "子": ["癸"], "丑": ["己", "癸", "辛"], "寅": ["甲", "丙", "戊"],
    "卯": ["乙"], "辰": ["戊", "乙", "癸"], "巳": ["丙", "庚", "戊"],
    "午": ["丁", "己"], "未": ["己", "丁", "乙"], "申": ["庚", "壬", "戊"],
    "酉": ["辛"], "戌": ["戊", "辛", "丁"], "亥": ["壬", "甲"],
}

# 五行生剋
WUXING_SHENG = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}  # 生
WUXING_KE = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}      # 剋

# 六十甲子納音(每兩柱共一納音)
NAYIN = {
    "甲子": "海中金", "乙丑": "海中金", "丙寅": "爐中火", "丁卯": "爐中火",
    "戊辰": "大林木", "己巳": "大林木", "庚午": "路旁土", "辛未": "路旁土",
    "壬申": "劍鋒金", "癸酉": "劍鋒金", "甲戌": "山頭火", "乙亥": "山頭火",
    "丙子": "澗下水", "丁丑": "澗下水", "戊寅": "城頭土", "己卯": "城頭土",
    "庚辰": "白蠟金", "辛巳": "白蠟金", "壬午": "楊柳木", "癸未": "楊柳木",
    "甲申": "泉中水", "乙酉": "泉中水", "丙戌": "屋上土", "丁亥": "屋上土",
    "戊子": "霹靂火", "己丑": "霹靂火", "庚寅": "松柏木", "辛卯": "松柏木",
    "壬辰": "長流水", "癸巳": "長流水", "甲午": "砂中金", "乙未": "砂中金",
    "丙申": "山下火", "丁酉": "山下火", "戊戌": "平地木", "己亥": "平地木",
    "庚子": "壁上土", "辛丑": "壁上土", "壬寅": "金箔金", "癸卯": "金箔金",
    "甲辰": "覆燈火", "乙巳": "覆燈火", "丙午": "天河水", "丁未": "天河水",
    "戊申": "大驛土", "己酉": "大驛土", "庚戌": "釵釧金", "辛亥": "釵釧金",
    "壬子": "桑柘木", "癸丑": "桑柘木", "甲寅": "大溪水", "乙卯": "大溪水",
    "丙辰": "沙中土", "丁巳": "沙中土", "戊午": "天上火", "己未": "天上火",
    "庚申": "石榴木", "辛酉": "石榴木", "壬戌": "大海水", "癸亥": "大海水",
}
NAYIN_WUXING = {  # 納音名 → 五行
    "金": "金", "木": "木", "水": "水", "火": "火", "土": "土",
}


def nayin_of(gz: str) -> str:
    return NAYIN.get(gz, "")


def nayin_wuxing(nayin_name: str) -> str:
    for ch in "金木水火土":
        if nayin_name.endswith(ch):
            return ch
    return ""


# ── 年柱(以立春 315° 為界)──
def year_pillar(dt_utc: datetime) -> str:
    """節氣年柱:立春前歸前一年。"""
    g_year = (dt_utc + timedelta(hours=8)).year  # 以台灣日期判斷年份基準
    # 找該年立春(太陽黃經=315°)的近似時刻:每年約 2/4。
    # 用太陽黃經直接判斷:若當下黃經 < 315 且 > 某界,屬寅月以後…
    # 簡潔法:比較當前太陽黃經所屬的「節氣年」。
    lon = astro.sun_lon(dt_utc)
    # 立春~下個立春為一個干支年。太陽黃經 315(立春)→ 進入新干支年(寅年起)。
    # 判斷該公曆年是否已過立春:
    solar_year = _solar_year_for(dt_utc)
    gan = TIANGAN[(solar_year - 4) % 10]
    zhi = DIZHI[(solar_year - 4) % 12]
    return gan + zhi


def _solar_year_for(dt_utc: datetime) -> int:
    """回傳干支年所屬的西元年(以立春換年)。"""
    tw = dt_utc + timedelta(hours=8)
    y = tw.year
    # 立春多落在 2/3~2/5;以太陽黃經精準判斷:
    # 找今年立春時刻(黃經 315),若 dt 在其前,屬 y-1。
    lichun = _solar_term_time(y, 315.0)
    return y if dt_utc >= lichun else y - 1


def _solar_term_time(year: int, target_lon: float) -> datetime:
    """二分法求某年太陽黃經達 target_lon 的 UTC 時刻(節氣時刻)。"""
    # 立春約 2/4;以該節氣的大致日期為搜尋中心。每 30° 約一個月。
    # 以 target_lon 推估月份:315→2月, 345→3月, 15→4月 …
    approx_month = int(((target_lon - 315) % 360) / 30)  # 0=立春(2月)
    # 立春(approx_month=0)對應 2 月初
    base_month = 2 + approx_month
    base_year = year
    if base_month > 12:
        base_month -= 12
        base_year += 1
    lo = datetime(base_year, base_month, 1) - timedelta(days=20)
    hi = lo + timedelta(days=60)

    def f(dt):
        # 與 target 的有向差(-180~180)
        d = (astro.sun_lon(dt) - target_lon + 180) % 360 - 180
        return d

    # 確保區間跨越 0
    for _ in range(60):
        mid = lo + (hi - lo) / 2
        if f(lo) * f(mid) <= 0:
            hi = mid
        else:
            lo = mid
        if (hi - lo).total_seconds() < 30:
            break
    return lo


# 12 節(定月支):立春寅、驚蟄卯 … 小寒丑。節氣黃經 = 315 + 30k。
def month_pillar(dt_utc: datetime, year_gan: str) -> str:
    """節氣月柱。year_gan = 年柱天干,用於五虎遁定月干。"""
    lon = astro.sun_lon(dt_utc)
    k = int(((lon - 315) % 360) / 30)          # 0=寅月 … 11=丑月
    zhi_index = (k + 2) % 12                     # 寅=2
    zhi = DIZHI[zhi_index]
    # 五虎遁:寅月天干起點 s = (年干index % 5) * 2 + 2
    y = TIANGAN.index(year_gan)
    s = ((y % 5) * 2 + 2) % 10
    gan = TIANGAN[(s + k) % 10]
    return gan + zhi


# ── 日柱(連續六十甲子,子初 23:00 換日)──
# 錨點:2026-04-15 為己未日(由原系統 API 驗證)。己未 = 六十甲子第 55(0 起)。
_DAY_ANCHOR_ORD = date(2026, 4, 15).toordinal()
_DAY_ANCHOR_IDX = 55  # 己未


def day_pillar(dt_local: datetime) -> str:
    """
    日柱。dt_local 為當地(台灣)鐘面時間。
    子初換日:23:00(含)後算翌日干支。
    """
    d = dt_local.date()
    if dt_local.hour >= 23:
        d = d + timedelta(days=1)
    idx = (d.toordinal() - _DAY_ANCHOR_ORD + _DAY_ANCHOR_IDX) % 60
    return TIANGAN[idx % 10] + DIZHI[idx % 12]


# ── 時柱(五鼠遁)──
HOUR_ZHI_RANGES = ["子", "丑", "寅", "卯", "辰", "巳",
                   "午", "未", "申", "酉", "戌", "亥"]
HOUR_LABEL = {
    "子": "子時(23-1)", "丑": "丑時(1-3)", "寅": "寅時(3-5)", "卯": "卯時(5-7)",
    "辰": "辰時(7-9)", "巳": "巳時(9-11)", "午": "午時(11-13)", "未": "未時(13-15)",
    "申": "申時(15-17)", "酉": "酉時(17-19)", "戌": "戌時(19-21)", "亥": "亥時(21-23)",
}


def hour_zhi_from_hours(hours: float) -> str:
    """由小時數(可為真太陽時)定時支。"""
    return HOUR_ZHI_RANGES[int(((hours + 1) % 24) // 2)]


def hour_pillar(day_gan: str, hour_zhi: str) -> str:
    """五鼠遁:由日干與時支定時柱干支。"""
    g = TIANGAN.index(day_gan)
    zi_stem = (g % 5) * 2 % 10
    zhi_index = DIZHI.index(hour_zhi)
    gan = TIANGAN[(zi_stem + zhi_index) % 10]
    return gan + hour_zhi


def hour_label(hour_zhi: str) -> str:
    return HOUR_LABEL.get(hour_zhi, hour_zhi)


# ── 完整四柱 ──
def four_pillars(dt_local: datetime, lat: float = None, lon: float = None,
                 use_true_solar: bool = True) -> dict:
    """
    由台灣鐘面時間 dt_local 求四柱。
    若給經緯度且 use_true_solar,時柱以真太陽時定時辰(較準)。
    回傳含各柱干支、納音、時辰、真太陽時資訊。
    """
    dt_utc = dt_local - timedelta(hours=8)
    yp = year_pillar(dt_utc)
    mp = month_pillar(dt_utc, yp[0])
    dp = day_pillar(dt_local)
    # 時支
    if lat is not None and lon is not None and use_true_solar:
        tsh = astro.true_solar_hours(dt_utc, lat, lon)
        hour_basis = tsh
        basis_label = "真太陽時"
    else:
        hour_basis = dt_local.hour + dt_local.minute / 60
        basis_label = "鐘面時"
    hz = hour_zhi_from_hours(hour_basis)
    hp = hour_pillar(dp[0], hz)
    return {
        "年柱": yp, "月柱": mp, "日柱": dp, "時柱": hp,
        "年納音": nayin_of(yp), "月納音": nayin_of(mp),
        "日納音": nayin_of(dp), "時納音": nayin_of(hp),
        "時支": hz, "時辰": hour_label(hz),
        "時辰基準": basis_label,
        "真太陽時小時": round(hour_basis, 3),
    }
