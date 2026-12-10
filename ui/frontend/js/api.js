/* داده‌های آزمایشی فقط برای حالت APP_MODE === "mock" */
const LOCAL_MOVIES_MOCK = [
  { movie_id: 1, title: "Toy Story (1995)", year: 1995, genres: ["Animation", "Children's", "Comedy"] },
  { movie_id: 2, title: "Jumanji (1995)", year: 1995, genres: ["Adventure", "Children's", "Fantasy"] },
  { movie_id: 260, title: "Star Wars: Episode IV - A New Hope (1977)", year: 1977, genres: ["Action", "Adventure", "Sci-Fi"] },
  { movie_id: 318, title: "Shawshank Redemption, The (1994)", year: 1994, genres: ["Drama"] },
  { movie_id: 356, title: "Forrest Gump (1994)", year: 1994, genres: ["Comedy", "Romance", "War"] },
  { movie_id: 364, title: "Lion King, The (1994)", year: 1994, genres: ["Animation", "Children's", "Musical"] },
  { movie_id: 480, title: "Jurassic Park (1993)", year: 1993, genres: ["Action", "Adventure", "Sci-Fi"] },
  { movie_id: 527, title: "Schindler's List (1993)", year: 1993, genres: ["Drama", "War"] },
  { movie_id: 589, title: "Terminator 2: Judgment Day (1991)", year: 1991, genres: ["Action", "Sci-Fi", "Thriller"] },
  { movie_id: 593, title: "Silence of the Lambs, The (1991)", year: 1991, genres: ["Drama", "Thriller"] },
  { movie_id: 608, title: "Fargo (1996)", year: 1996, genres: ["Crime", "Drama", "Thriller"] },
  { movie_id: 858, title: "Godfather, The (1972)", year: 1972, genres: ["Action", "Crime", "Drama"] },
  { movie_id: 1196, title: "Star Wars: Episode V - The Empire Strikes Back (1980)", year: 1980, genres: ["Action", "Adventure", "Sci-Fi"] },
  { movie_id: 1197, title: "Princess Bride, The (1987)", year: 1987, genres: ["Action", "Adventure", "Comedy"] },
  { movie_id: 1198, title: "Raiders of the Lost Ark (1981)", year: 1981, genres: ["Action", "Adventure"] },
  { movie_id: 1210, title: "Star Wars: Episode VI - Return of the Jedi (1983)", year: 1983, genres: ["Action", "Adventure", "Sci-Fi"] },
  { movie_id: 1270, title: "Back to the Future (1985)", year: 1985, genres: ["Comedy", "Sci-Fi"] },
  { movie_id: 1580, title: "Men in Black (1997)", year: 1997, genres: ["Action", "Adventure", "Comedy", "Sci-Fi"] },
  { movie_id: 1721, title: "Titanic (1997)", year: 1997, genres: ["Drama", "Romance"] },
  { movie_id: 2028, title: "Saving Private Ryan (1998)", year: 1998, genres: ["Action", "Drama", "War"] },
  { movie_id: 2329, title: "American History X (1998)", year: 1998, genres: ["Drama"] },
  { movie_id: 2571, title: "Matrix, The (1999)", year: 1999, genres: ["Action", "Sci-Fi", "Thriller"] },
  { movie_id: 2762, title: "Sixth Sense, The (1999)", year: 1999, genres: ["Thriller"] },
  { movie_id: 2858, title: "American Beauty (1999)", year: 1999, genres: ["Comedy", "Drama"] },
  { movie_id: 2959, title: "Fight Club (1999)", year: 1999, genres: ["Drama"] }
];

const DEFAULT_MAPPINGS_MOCK = {
  ages: [
    { idx: 0, code: 1, label: "زیر ۱۸ سال" },
    { idx: 1, code: 18, label: "۱۸ تا ۲۴ سال" },
    { idx: 2, code: 25, label: "۲۵ تا ۳۴ سال" },
    { idx: 3, code: 35, label: "۳۵ تا ۴۴ سال" },
    { idx: 4, code: 45, label: "۴۵ تا ۴۹ سال" },
    { idx: 5, code: 50, label: "۵۰ تا ۵۵ سال" },
    { idx: 6, code: 56, label: "۵۶ سال به بالا" }
  ],
  genders: [
    { idx: 0, code: "F", label: "زن" },
    { idx: 1, code: "M", label: "مرد" }
  ],
  occupations: [
    { idx: 0, label: "سایر / نامشخص" },
    { idx: 1, label: "دانشگاهی / مدرس" },
    { idx: 2, label: "هنرمند" },
    { idx: 3, label: "اداری / دفتری" },
    { idx: 4, label: "دانشجو" },
    { idx: 5, label: "خدمات مشتریان" },
    { idx: 6, label: "پزشک / کادر درمان" },
    { idx: 7, label: "مدیر اجرایی" },
    { idx: 8, label: "کشاورز" },
    { idx: 9, label: "خانه‌دار" },
    { idx: 10, label: "دانش‌آموز" },
    { idx: 11, label: "وکیل" },
    { idx: 12, label: "برنامه‌نویس" },
    { idx: 13, label: "بازنشسته" },
    { idx: 14, label: "فروش و بازاریابی" },
    { idx: 15, label: "دانشمند / پژوهشگر" },
    { idx: 16, label: "خویش‌فرما / آزاد" },
    { idx: 17, label: "تکنسین / مهندس" },
    { idx: 18, label: "پیشه‌ور / فنی" },
    { idx: 19, label: "بیکار" },
    { idx: 20, label: "نویسنده" }
  ]
};

const ApiClient = {
  isMockMode() {
    return APP_CONFIG.APP_MODE === "mock";
  },

  async _fetchWithTimeout(url, options = {}, timeoutMs = 8000, externalSignal = null) {
    if (externalSignal && externalSignal.aborted) {
      throw new DOMException("The operation was aborted.", "AbortError");
    }

    const controller = new AbortController();
    let timedOut = false;

    const onExternalAbort = () => controller.abort();
    if (externalSignal) {
      externalSignal.addEventListener("abort", onExternalAbort, { once: true });
    }

    const timer = setTimeout(() => {
      timedOut = true;
      controller.abort();
    }, timeoutMs);

    try {
      const response = await fetch(url, {
        ...options,
        signal: controller.signal
      });
      return response;
    } catch (err) {
      if (externalSignal && externalSignal.aborted) {
        throw err; // لغو عمدی توسط تایپ جدید کاربر
      }
      if (timedOut) {
        throw new Error("زمان پاسخ‌گویی سرور به پایان رسید (Timeout).");
      }
      throw new Error("ارتباط با سرور Backend برقرار نشد. لطفاً از اجرای سرور مطمئن شوید.");
    } finally {
      clearTimeout(timer);
      if (externalSignal) {
        externalSignal.removeEventListener("abort", onExternalAbort);
      }
    }
  },

  async _parseError(response, fallbackMsg) {
    try {
      const data = await response.json();
      if (data && data.detail) {
        return typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
      }
    } catch {
      // ignore invalid JSON error body
    }
    return `${fallbackMsg} (کد خطا: ${response.status})`;
  },

  async getMappings() {
    if (this.isMockMode()) {
      return { source: "mock", data: DEFAULT_MAPPINGS_MOCK };
    }

    const url = `${APP_CONFIG.API_BASE_URL}/mappings`;
    const response = await this._fetchWithTimeout(url, {}, APP_CONFIG.SEARCH_TIMEOUT_MS);

    if (!response.ok) {
      throw new Error(await this._parseError(response, "خطا در دریافت نگاشت‌های کاربر از سرور"));
    }

    const data = await response.json();
    if (
      !data ||
      !Array.isArray(data.ages) ||
      !Array.isArray(data.genders) ||
      !Array.isArray(data.occupations) ||
      data.ages.length === 0 ||
      data.genders.length === 0 ||
      data.occupations.length === 0
    ) {
      throw new Error("ساختار Mapping دریافتی از سرور نامعتبر یا ناقص است.");
    }

    return { source: "api", data };
  },

  async searchMovies(query = "", limit = APP_CONFIG.SEARCH_LIMIT, genre = "ALL", externalSignal = null) {
    if (this.isMockMode()) {
      const q = String(query).trim().toLowerCase();
      const filtered = LOCAL_MOVIES_MOCK.filter((m) => {
        const matchesTitle = !q || m.title.toLowerCase().includes(q);
        const matchesGenre = !genre || genre === "ALL" || (m.genres || []).includes(genre);
        return matchesTitle && matchesGenre;
      }).slice(0, limit);

      return { source: "mock", results: filtered };
    }

    const params = new URLSearchParams({
      q: String(query).trim(),
      limit: String(limit)
    });
    if (genre && genre !== "ALL") {
      params.set("genre", genre);
    }

    const url = `${APP_CONFIG.API_BASE_URL}/movies/search?${params.toString()}`;
    const response = await this._fetchWithTimeout(
      url,
      {},
      APP_CONFIG.SEARCH_TIMEOUT_MS,
      externalSignal
    );

    if (!response.ok) {
      throw new Error(await this._parseError(response, "خطا در جست‌وجوی فیلم از سرور"));
    }

    const data = await response.json();
    if (!data || !Array.isArray(data.results)) {
      throw new Error("ساختار پاسخ جست‌وجو از سرور نامعتبر است.");
    }

    return { source: "api", results: data.results };
  },

  async getRecommendations(payload) {
    this._validateRecommendationPayload(payload);

    if (this.isMockMode()) {
      return this._localMockRecommend(payload);
    }

    const url = `${APP_CONFIG.API_BASE_URL}/recommendations`;
    const response = await this._fetchWithTimeout(
      url,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      },
      APP_CONFIG.RECOMMEND_TIMEOUT_MS
    );

    if (!response.ok) {
      throw new Error(await this._parseError(response, "خطا در دریافت پیشنهادها از سرور"));
    }

    const data = await response.json();
    if (!data || !Array.isArray(data.recommendations) || data.recommendations.length === 0) {
      throw new Error("خروجی پیشنهادها از سرور خالی یا نامعتبر است.");
    }

    for (const item of data.recommendations) {
      if (!Number.isInteger(item.movie_id) || item.movie_id <= 0 || !Number.isFinite(Number(item.score))) {
        throw new Error("فرمت آیتم‌های پیشنهادی دریافت‌شده از سرور نامعتبر است.");
      }
    }

    return {
      mode: data.mode || "model",
      count: data.recommendations.length,
      recommendations: data.recommendations
    };
  },

  _validateRecommendationPayload(payload) {
    if (!payload || typeof payload !== "object") {
      throw new Error("اطلاعات ارسالی نامعتبر است.");
    }
    if (
      !Number.isInteger(payload.age_idx) || payload.age_idx < 0 ||
      !Number.isInteger(payload.gender_idx) || payload.gender_idx < 0 ||
      !Number.isInteger(payload.occ_idx) || payload.occ_idx < 0
    ) {
      throw new Error("کدهای مشخصات کاربری نامعتبر هستند.");
    }
    if (!Array.isArray(payload.favorite_movie_ids)) {
      throw new Error("لیست فیلم‌های مورد علاقه نامعتبر است.");
    }
    if (payload.favorite_movie_ids.length < 1 || payload.favorite_movie_ids.length > APP_CONFIG.MAX_FAVORITES) {
      throw new Error(`تعداد فیلم‌های مورد علاقه باید بین ۱ تا ${APP_CONFIG.MAX_FAVORITES} باشد.`);
    }
    const uniqueIds = new Set(payload.favorite_movie_ids);
    if (uniqueIds.size !== payload.favorite_movie_ids.length) {
      throw new Error("شناسه فیلم تکراری در لیست انتخاب‌شده وجود دارد.");
    }
    for (const id of payload.favorite_movie_ids) {
      if (!Number.isInteger(id) || id <= 0) {
        throw new Error("شناسه فیلم (movie_id) نامعتبر است.");
      }
    }
  },

  _localMockRecommend({ age_idx, gender_idx, occ_idx, favorite_movie_ids, top_k = 10 }) {
    const favMovies = LOCAL_MOVIES_MOCK.filter((m) => favorite_movie_ids.includes(m.movie_id));
    const favGenres = new Set(favMovies.flatMap((m) => m.genres));

    const recs = LOCAL_MOVIES_MOCK
      .filter((m) => !favorite_movie_ids.includes(m.movie_id))
      .map((m) => {
        const overlap = m.genres.filter((g) => favGenres.has(g)).length;
        const bias = ((age_idx + gender_idx + occ_idx + m.movie_id) % 8) * 0.14;
        const score = Number((-0.25 + overlap * 0.85 + bias).toFixed(3));
        return {
          movie_id: m.movie_id,
          title: m.title,
          year: m.year,
          genres: m.genres,
          score,
          poster_url: null
        };
      })
      .sort((a, b) => b.score - a.score)
      .slice(0, top_k);

    return {
      mode: "mock",
      count: recs.length,
      recommendations: recs
    };
  }
};