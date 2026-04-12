"""
app.py — Flask API 主程式
弧角天星七政四餘擇日系統
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

# Windows UTF-8 fix
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from datetime import datetime, timedelta
import traceback

from bazi import calc_bazi, calc_bazi_full
from zeri import find_best_datetimes, generate_report, score_moment
from rules import get_event_list, get_event_rule
from ephemeris import get_planet_positions, get_all_aspects, PLANET_NATURE
import urllib.request
import urllib.parse
import json as _json

# 支援 Render 部署：static folder 可由環境變數覆蓋（絕對路徑）
_frontend = os.environ.get(
    'ZERI_FRONTEND',
    os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frontend')
)
app = Flask(__name__, static_folder=_frontend, static_url_path='')
CORS(app)

# ── 靜態頁面 ──────────────────────────────────────────────────
@app.route('/')
def index():
    return send_from_directory('../frontend', 'index.html')


# ── API: 取得事由列表 ─────────────────────────────────────────
@app.route('/api/events', methods=['GET'])
def api_events():
    return jsonify({"events": get_event_list()})


# ── API: 排八字 ───────────────────────────────────────────────
@app.route('/api/bazi', methods=['POST'])
def api_bazi():
    try:
        data = request.json
        birth_dt = _parse_datetime(data.get('birth_datetime'))
        result = calc_bazi_full(birth_dt)
        return jsonify({"ok": True, "bazi": result})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 400


# ── API: 地理編碼（地名 → 經緯度）────────────────────────────
@app.route('/api/geocode', methods=['GET'])
def api_geocode():
    """使用 Nominatim (OpenStreetMap) 免費地理編碼"""
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({"ok": False, "error": "請輸入地點名稱"}), 400
    try:
        params = urllib.parse.urlencode({
            "q": query,
            "format": "json",
            "limit": 5,
            "accept-language": "zh-TW,zh",
        })
        url = f"https://nominatim.openstreetmap.org/search?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": "ZeriApp/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = _json.loads(resp.read().decode())
        results = [
            {
                "name":        item.get("display_name", ""),
                "lat":         float(item["lat"]),
                "lon":         float(item["lon"]),
                "short_name":  item.get("display_name", "").split(",")[0].strip(),
            }
            for item in data[:5]
        ]
        return jsonify({"ok": True, "results": results})
    except Exception as e:
        return jsonify({"ok": False, "error": f"查詢失敗：{str(e)}"}), 500


# ── API: 查當前七政四餘位置 ───────────────────────────────────
@app.route('/api/planets', methods=['GET'])
def api_planets():
    try:
        dt_str = request.args.get('datetime')
        if dt_str:
            dt = datetime.fromisoformat(dt_str)
        else:
            dt = datetime.now()
        positions = get_planet_positions(dt)
        aspects = get_all_aspects(positions)
        return jsonify({
            "ok": True,
            "datetime": dt.strftime("%Y-%m-%d %H:%M"),
            "positions": positions,
            "aspects": aspects,
            "nature": PLANET_NATURE,
        })
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 400


# ── API: 核心擇日 ─────────────────────────────────────────────
@app.route('/api/zeri', methods=['POST'])
def api_zeri():
    """
    主要擇日 API
    """
    try:
        data = request.json
        # 解析輸入
        birth_dt = _parse_datetime(data['birth_datetime'])
        b_loc = data.get('birth_location', {})
        birth_lat = float(b_loc.get('lat', 25.05))
        birth_lon = float(b_loc.get('lon', 121.55))

        event_key = data.get('event_key', '祭祖')
        e_loc = data.get('event_location', {})
        event_lat = float(e_loc.get('lat', birth_lat))
        event_lon = float(e_loc.get('lon', birth_lon))
        direction = e_loc.get('direction', '')

        search_start = _parse_datetime(data.get('search_start', ''), date_only=True)
        search_end = _parse_datetime(data.get('search_end', ''), date_only=True)
        if not search_start:
            search_start = datetime.now().replace(hour=6, minute=0, second=0)
        if not search_end:
            search_end = search_start + timedelta(days=14)

        # 搜尋時段：早上6點到晚上9點
        search_start = search_start.replace(hour=6, minute=0, second=0)
        search_end_dt = search_end.replace(hour=21, minute=0, second=0)

        user_name = data.get('user_name', '弟子')
        top_n = int(data.get('top_n', 5))

        # 第一輪：60分鐘步長快速掃描
        best_list = find_best_datetimes(
            birth_dt=birth_dt,
            birth_lat=birth_lat,
            birth_lon=birth_lon,
            event_key=event_key,
            search_start=search_start,
            search_end=search_end_dt,
            event_lat=event_lat,
            event_lon=event_lon,
            top_n=top_n + 2,
            step_minutes=60,
        )

        if not best_list:
            return jsonify({"ok": False, "error": "未找到合適時機，請擴大搜尋範圍"})

        # 第二輪：對最佳候選精細掃描（5分鐘精度）
        refined = []
        for candidate in best_list[:min(3, len(best_list))]:
            cdt = candidate["datetime_obj"]
            fine_start = cdt - timedelta(hours=1)
            fine_end = cdt + timedelta(hours=1)
            fine_list = find_best_datetimes(
                birth_dt=birth_dt,
                birth_lat=birth_lat,
                birth_lon=birth_lon,
                event_key=event_key,
                search_start=fine_start,
                search_end=fine_end,
                event_lat=event_lat,
                event_lon=event_lon,
                top_n=1,
                step_minutes=5,
            )
            if fine_list:
                refined.append(fine_list[0])
            else:
                refined.append(candidate)

        # 合併結果並去重（按小時去重）
        all_results = refined + best_list[3:]
        all_results.sort(key=lambda x: x["score"], reverse=True)
        seen_hours, deduped = set(), []
        for r in all_results:
            hkey = r["datetime_obj"].strftime("%Y-%m-%d-%H")
            if hkey not in seen_hours:
                deduped.append(r)
                seen_hours.add(hkey)
        all_results = deduped

        # 生成報告（去掉不可序列化的物件）
        reports = []
        for r in all_results[:top_n]:
            report = generate_report(r, event_key, user_name, birth_dt, direction)
            r_clean = {k: v for k, v in r.items()
                       if k not in ('datetime_obj', 'positions', 'aspects', 'houses')}
            report['raw'] = r_clean
            reports.append(report)

        bazi = calc_bazi_full(birth_dt)

        return jsonify({
            "ok": True,
            "user_bazi": bazi,
            "event": event_key,
            "event_rule": {
                "notes": get_event_rule(event_key).get("notes", []),
                "ritual_notes": get_event_rule(event_key).get("ritual_notes", []),
            },
            "results": reports,
            "search_range": f"{search_start.strftime('%Y-%m-%d')} ~ {search_end.strftime('%Y-%m-%d')}",
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"ok": False, "error": str(e), "trace": traceback.format_exc()}), 500


# ── API: 單一時刻評分 ─────────────────────────────────────────
@app.route('/api/score', methods=['POST'])
def api_score():
    try:
        data = request.json
        birth_dt = _parse_datetime(data['birth_datetime'])
        target_dt = _parse_datetime(data['target_datetime'])
        event_key = data.get('event_key', '祭祖')
        birth_lat = float(data.get('birth_lat', 25.05))
        birth_lon = float(data.get('birth_lon', 121.55))

        result = score_moment(target_dt, birth_dt, birth_lat, birth_lon, event_key)
        result.pop('datetime_obj', None)
        if 'positions' in result:
            result['positions'] = {k: f"{v['sign']}座{v['deg_in_sign']:.1f}°"
                                   for k, v in result['positions'].items()}
        if 'houses' in result and result['houses']:
            result['houses'] = [f"{h['sign']}座{h['deg_in_sign']:.1f}°"
                                 for h in result['houses']]
        return jsonify({"ok": True, "score_result": result})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 400


# ── 工具函式 ──────────────────────────────────────────────────
def _parse_datetime(s: str, date_only: bool = False):
    if not s:
        return None
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%Y/%m/%d %H:%M",
        "%Y/%m/%d",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(s.strip(), fmt)
        except ValueError:
            continue
    return None


if __name__ == '__main__':
    print("=== 弧角天星七政四餘擇日系統 ===")
    print("啟動中... http://localhost:5000")
    app.run(debug=True, port=5000, host='0.0.0.0')
