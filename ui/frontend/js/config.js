const APP_CONFIG = {
  // آدرس API بک‌اند FastAPI
  API_BASE_URL: "/api",

  // "api" -> اتصال واقعی به Backend و دیتاست MovieLens 1M (بدون Fallback مخفی به Mock)
  // "mock" -> فقط برای تست آفلاین رابط کاربری بدون Backend
  APP_MODE: "api",

  // محدودیت‌های هماهنگ با Pipeline مدل (K_MAX = 20)
  MAX_FAVORITES: 20,
  SEARCH_LIMIT: 30,
  TOP_K: 10,

  // زمان انتظار درخواست‌ها (میلی‌ثانیه) - مناسب برای اجرای مدل روی CPU
  SEARCH_TIMEOUT_MS: 8000,
  RECOMMEND_TIMEOUT_MS: 25000,

  // کلیدهای مشترک انتقال داده بین صفحات در sessionStorage
  STORAGE_KEYS: {
    PROFILE: "cinematch_user_profile",
    FAVORITES: "cinematch_favorites",
    RECOMMENDATIONS: "cinematch_recommendations"
  }
};