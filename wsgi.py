import sys
import os

# 把 backend 目錄加入 Python 搜尋路徑
_root = os.path.dirname(os.path.abspath(__file__))
_backend = os.path.join(_root, 'backend')
if _backend not in sys.path:
    sys.path.insert(0, _backend)

# 設定 Flask static folder 用絕對路徑，避免相對路徑問題
os.environ.setdefault('ZERI_FRONTEND', os.path.join(_root, 'frontend'))

from app import app  # noqa: E402

if __name__ == '__main__':
    app.run()
