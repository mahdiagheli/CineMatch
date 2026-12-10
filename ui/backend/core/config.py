from pathlib import Path

# مسیر ریشه پروژه (cinematch/)
BASE_DIR = Path(__file__).resolve().parents[3]
DATA_PROCESSED_DIR = BASE_DIR / "data" / "processed"

# فایل‌های داده و Mapping
UI_DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "processed"

MOVIES_DAT_PATH = UI_DATA_DIR / "movies.dat"
MAPPINGS_JSON_PATH = DATA_PROCESSED_DIR / "mappings.json"

# وضعیت مدل:
# True  -> حالت آزمایشی (جست‌وجو روی movies.dat واقعی + امتیازدهی Mock)
# False -> اتصال واقعی به مدل PyTorch نفر دوم در ml/inference.py
USE_MOCK_MODEL: bool = False

# محدودیت‌های Pipeline
PAD_IDX: int = 0
K_MAX_FAVORITES: int = 20
DEFAULT_TOP_K: int = 10
MAX_TOP_K: int = 50