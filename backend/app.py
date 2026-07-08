"""
app.py — Flask 後端

路由:
  GET  /                 → 前端頁面 frontend/index.html
  GET  /api/geocode?q=   → OpenStreetMap Nominatim 地名查經緯度
  POST /api/zeri         → 擇日推算(主引擎)
  GET  /api/health       → 健康檢查

本機啟動:  python backend/app.py   （或用根目錄 run.bat）
"""
from __future__ import annotations
import os
import sys
import traceback

# Windows 主控台預設 cp950,輸出中文/符號會崩潰 → 強制 UTF-8
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:  # noqa: BLE001
    pass

import requests
from flask import Flask, request, jsonify, send_from_directory

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import zeri  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(ROOT, "frontend")

app = Flask(__name__, static_folder=None)

NOMINATIM = "https://nominatim.openstreetmap.org/search"
HEADERS = {"User-Agent": "zeri-app/2.0 (electional-astrology; local use)"}


@app.after_request
def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return resp


@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/api/health")
def health():
    return jsonify({"ok": True, "service": "zeri", "version": "2.0"})


@app.route("/api/geocode")
def api_geocode():
    q = (request.args.get("q") or "").strip()
    if not q:
        return jsonify({"ok": False, "error": "缺少查詢字串", "results": []})
    try:
        r = requests.get(
            NOMINATIM,
            params={"q": q, "format": "json", "limit": 6,
                    "accept-language": "zh-TW", "addressdetails": 0},
            headers=HEADERS, timeout=10,
        )
        r.raise_for_status()
        data = r.json()
        results = []
        for item in data:
            name = item.get("display_name", "")
            results.append({
                "lat": float(item["lat"]),
                "lon": float(item["lon"]),
                "name": name,
                "short_name": name.split(",")[0].strip() or q,
            })
        return jsonify({"ok": True, "results": results})
    except Exception as e:  # noqa: BLE001
        return jsonify({"ok": False, "error": f"地理查詢失敗：{e}", "results": []})


@app.route("/api/zeri", methods=["POST", "OPTIONS"])
def api_zeri():
    if request.method == "OPTIONS":
        return ("", 204)
    try:
        payload = request.get_json(force=True, silent=False)
        if not payload:
            return jsonify({"ok": False, "error": "請求內容為空或非 JSON"}), 400
        result = zeri.run(payload)
        return jsonify(result)
    except KeyError as e:
        return jsonify({"ok": False, "error": f"缺少必要欄位：{e}"}), 400
    except Exception as e:  # noqa: BLE001
        return jsonify({"ok": False, "error": str(e),
                        "trace": traceback.format_exc()}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"\n  ☯ 弧角天星七政四餘擇日系統  ->  http://127.0.0.1:{port}\n")
    # 本機使用:關閉 reloader(避免 Windows 子進程問題),保留錯誤頁
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True, use_reloader=False)
