# CineMatch — Cold-Start Movie Recommendation System

رابط کاربری و لایه API سیستم توصیه‌گر فیلم **CineMatch** برای کاربران جدید (Cold-Start) مبتنی بر دیتاست **MovieLens 1M** و آماده اتصال به مدل **Wide & Deep (PyTorch)**.

---

## ۱. فناوری‌ها و کتابخانه‌های استفاده‌شده

### Backend (Python)
- **FastAPI** (`>=0.110.0`): پیاده‌سازی REST API، مدیریت CORS و مستندات Swagger (`/docs`)
- **Uvicorn** (`>=0.29.0`): اجرای سرور ASGI
- **Pydantic** (`>=2.6.0`): اعتبارسنجی ورودی و خروجی درخواست‌ها و پاسخ‌ها
- **Pytest** & **HTTPX** (`>=8.0.0`, `>=0.27.0`): اجرای تست‌های خودکار Backend

### Frontend
- **HTML5 / CSS3 / Vanilla JavaScript (ES6+)**
- ارتباط با سرور از طریق `fetch`، `AbortController` و مدیریت State در `sessionStorage`

---

## ۲. ساختار پروژه و وظیفه فایل‌ها و کلاس‌ها

```text
cinematch/
├── backend/
│   ├── main.py                      # نقطه ورود FastAPI، رویداد lifespan (لود دیتاست و Mapping) و CORS
│   ├── requirements.txt             # کتابخانه‌های مورد نیاز Backend
│   ├── core/
│   │   ├── config.py                # تنظیمات پروژه (USE_MOCK_MODEL, PAD_IDX=0, K_MAX_FAVORITES=20)
│   │   └── exceptions.py            # خطاهای اختصاصی (DatasetNotReadyError, ModelUnavailableError, ValidationDomainError)
│   ├── db/
│   │   └── movie_repository.py      # کلاس MovieRepository: بارگذاری movies.dat، استخراج سال و ژانر، جست‌وجو و فیلتر کل دیتاست
│   ├── schemas/
│   │   └── models.py                # مدل‌های Pydantic (MappingsResponse, MovieSearchResponse, RecommendationRequest/Response)
│   ├── services/
│   │   ├── mapping_service.py       # کلاس MappingService: خواندن mappings.json و تبدیل movie_id <-> movie_idx
│   │   └── recommender_service.py   # کلاس RecommenderService: اجرای Mock/مدل، حذف pad_idx=0 و Favoriteها، بازیابی متادیتا
│   └── api/
│       └── routes.py                # مسیرهای /api/health، /api/mappings، /api/movies/search و /api/recommendations
├── frontend/
│   ├── index.html                   # صفحه اصلی (معرفی سیستم و شروع)
│   ├── profile.html                 # صفحه ۱: فرم Age, Gender, Occupation (دریافت پویا از /api/mappings)
│   ├── search.html                  # صفحه ۲: جست‌وجوی واقعی روی movies.dat و انتخاب ۱ تا ۲۰ فیلم (movie_id)
│   ├── results.html                 # صفحه ۳: نمایش ۱۰ پیشنهاد مرتب‌شده با Score خام (Logit) و نوار پیشرفت نسبی
│   ├── css/                         # استایل صفحات (home.css, profile.css, search.css, results.css)
│   └── js/                          # منطق صفحات + config.js + api.js
├── ml/
│   └── inference.py                 # کلاس WideAndDeepInference (محل اتصال مدل PyTorch نفر دوم)
├── data/processed/
│   ├── movies.dat                   # دیتاست اصلی MovieLens 1M (جداکننده ::)
│   └── mappings.json                # (توسط نفر دوم قرار داده می‌شود) نگاشت زمان آموزش مدل
└── tests/
    └── test_cinematch.py            # ۹ تست خودکار پوشش‌دهنده تمام معیارهای پذیرش
```

---

## ۳. قرارداد APIهای Backend

- `GET /api/health`: بررسی وضعیت سرور و حالت فعال (`mock` یا `model`)
- `GET /api/mappings`: دریافت نگاشت‌های واقعی سن، جنسیت و شغل
- `GET /api/movies/search?q=...&limit=30&genre=...`: جست‌وجو و فیلتر ژانر روی کل دیتاست `movies.dat` با حفظ `movie_id` اصلی
- `POST /api/recommendations`: دریافت `age_idx`، `gender_idx`، `occ_idx` و لیست `favorite_movie_ids` (۱ تا ۲۰ شناسه اصلی) و بازگرداندن ۱۰ پیشنهاد مرتب‌شده بر اساس `score` خام مدل

---

## ۴. راهنمای نصب و اجرا

### الف) راه‌اندازی Backend
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --reload
```
- سرور API روی `http://127.0.0.1:8000` و مستندات Swagger روی `http://127.0.0.1:8000/docs` در دسترس است.

### ب) راه‌اندازی Frontend (در ترمینال دوم)
```powershell
python -m http.server 5500 -d frontend
```
- سپس در مرورگر آدرس `http://127.0.0.1:5500` را باز کنید.

### ج) اجرای تست‌های خودکار
```powershell
python -m pytest -v
```

---

## ۵. راهنمای اتصال مدل واقعی PyTorch (برای نفر دوم)

1. فایل `data/processed/mappings.json` (نگاشت‌های زمان آموزش شامل `age_to_idx`، `gender_to_idx`، `occ_to_idx` و `movie_id_to_idx`) را در پوشه `data/processed/` قرار دهید.
2. در فایل `ml/inference.py` متدهای کلاس `WideAndDeepInference` را پیاده‌سازی کنید:
   - `load_model()`: بارگذاری وزن‌های مدل PyTorch و قرار دادن در حالت `eval()`
   - `score_candidates(age_idx, gender_idx, occ_idx, favorite_movie_idxs, candidate_movie_idxs)` ← خروجی: لیست `(movie_idx, raw_logit_score)`
   - تبدیل `movie_idx -> movie_id`، حذف `pad_idx=0`، حذف Favoriteها و بازیابی عنوان/سال/ژانر به‌صورت خودکار در `RecommenderService` انجام می‌شود.
3. در `backend/core/config.py` مقدار `USE_MOCK_MODEL = False` قرار دهید.
4. پس از بنچمارک مدل روی CPU، مقدار `RECOMMEND_TIMEOUT_MS` در `frontend/js/config.js` (فعلاً `25000` میلی‌ثانیه) را در صورت نیاز تنظیم کنید.