const POSTER_THEMES = [
  { gradient: "linear-gradient(135deg, #7f1d1d, #1e1b4b)", emoji: "🎬" },
  { gradient: "linear-gradient(135deg, #3b0764, #831843)", emoji: "🍿" },
  { gradient: "linear-gradient(135deg, #064e3b, #0f172a)", emoji: "🎞️" },
  { gradient: "linear-gradient(135deg, #78350f, #450a0a)", emoji: "⭐" },
  { gradient: "linear-gradient(135deg, #1e3a8a, #312e81)", emoji: "🎭" }
];

document.addEventListener("DOMContentLoaded", () => {
  initSpotlight();
  loadAndRenderResults();
  document.getElementById("refresh-recs-btn").addEventListener("click", handleRefreshRecommendations);
});

function initSpotlight() {
  const spotlight = document.getElementById("spotlight");
  if (!spotlight || window.matchMedia("(pointer: coarse)").matches) return;

  document.addEventListener("mousemove", (e) => {
    spotlight.style.opacity = "1";
    spotlight.style.left = `${e.clientX}px`;
    spotlight.style.top = `${e.clientY}px`;
  });
}

function getStorageData(key) {
  try {
    const raw = sessionStorage.getItem(key);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function isProfileValid(profile) {
  return Boolean(
    profile &&
    Number.isInteger(profile.age_idx) && profile.age_idx >= 0 &&
    Number.isInteger(profile.gender_idx) && profile.gender_idx >= 0 &&
    Number.isInteger(profile.occ_idx) && profile.occ_idx >= 0
  );
}

function extractValidFavoriteIds(favorites) {
  if (!Array.isArray(favorites)) return [];
  const seen = new Set();
  const ids = [];
  for (const m of favorites) {
    if (m && Number.isInteger(m.movie_id) && m.movie_id > 0 && !seen.has(m.movie_id)) {
      seen.add(m.movie_id);
      ids.push(m.movie_id);
    }
  }
  return ids;
}

function isCacheValid(savedRecs, profile, favoriteIds) {
  if (!savedRecs || !savedRecs.profile || !Array.isArray(savedRecs.favorite_movie_ids)) {
    return false;
  }
  if (!Array.isArray(savedRecs.recommendations) || savedRecs.recommendations.length === 0) {
    return false;
  }
  const expectedMode = APP_CONFIG.APP_MODE === "api" ? "model" : "mock";
  if (savedRecs.mode !== expectedMode) {
    return false;}

  if (
    savedRecs.profile.age_idx !== profile.age_idx ||
    savedRecs.profile.gender_idx !== profile.gender_idx ||
    savedRecs.profile.occ_idx !== profile.occ_idx
  ) {
    return false;
  }

  const cachedSorted = [...savedRecs.favorite_movie_ids].sort((a, b) => a - b);
  const currentSorted = [...favoriteIds].sort((a, b) => a - b);

  if (cachedSorted.length !== currentSorted.length) return false;
  return cachedSorted.every((id, idx) => id === currentSorted[idx]);
}

async function loadAndRenderResults() {
  const profile = getStorageData(APP_CONFIG.STORAGE_KEYS.PROFILE);
  const favorites = getStorageData(APP_CONFIG.STORAGE_KEYS.FAVORITES) || [];
  const favoriteIds = extractValidFavoriteIds(favorites);
  const maxFavs = APP_CONFIG.MAX_FAVORITES || 20;

  if (!isProfileValid(profile) || favoriteIds.length === 0 || favoriteIds.length > maxFavs) {
    renderEmptyError(
      "اطلاعات کافی یا معتبر برای نمایش پیشنهادها وجود ندارد.",
      `لطفاً پروفایل را تکمیل کنید و بین ۱ تا ${maxFavs} فیلم مورد علاقه انتخاب کنید.`,
      !isProfileValid(profile) ? "profile.html" : "search.html",
      !isProfileValid(profile) ? "تکمیل پروفایل" : "انتخاب فیلم‌های محبوب"
    );
    return;
  }

  renderHeaderMeta(profile, favorites);

  const savedRecs = getStorageData(APP_CONFIG.STORAGE_KEYS.RECOMMENDATIONS);
  if (!isCacheValid(savedRecs, profile, favoriteIds)) {
    sessionStorage.removeItem(APP_CONFIG.STORAGE_KEYS.RECOMMENDATIONS);
    await fetchFreshRecommendations(profile, favoriteIds);
    return;
  }

  updateModeUI(savedRecs.mode || "mock");
  renderRecommendationsGrid(savedRecs.recommendations);
}

function renderHeaderMeta(profile, favorites) {
  document.getElementById("user-summary-text").textContent =
    `پروفایل کاربر: ${profile.gender_label || ""} • ${profile.age_label || ""} • ${profile.occ_label || ""}`;

  const chipsWrap = document.getElementById("selected-fav-chips");
  chipsWrap.innerHTML = favorites
    .map((m) => `<span class="fav-summary-chip">${escapeHtml(m.title)}</span>`)
    .join("");
}

function updateModeUI(mode) {
  const navBadge = document.getElementById("nav-mode-badge");
  const navText = document.getElementById("nav-mode-text");
  const banner = document.getElementById("mode-alert-banner");
  const icon = document.getElementById("mode-alert-icon");
  const title = document.getElementById("mode-alert-title");
  const desc = document.getElementById("mode-alert-desc");

  const isLiveModel = mode === "model";

  navBadge.classList.toggle("model-live", isLiveModel);
  banner.classList.toggle("model-live", isLiveModel);

  if (isLiveModel) {
    navText.textContent = "Model Connected";
    icon.textContent = "🚀";
    title.textContent = "متصل به مدل Wide & Deep (PyTorch)";
    desc.textContent = "پیشنهادهای زیر به‌صورت زنده توسط مدل آموزش‌دیده رتبه‌بندی شده‌اند.";
  } else {
    navText.textContent = "Mock Mode";
    icon.textContent = "🧪";
    title.textContent = "حالت آزمایشی (Mock Mode)";
    desc.textContent = "نتایج زیر آزمایشی هستند و نتایج واقعی مدل محسوب نمی‌شوند.";
  }
}

function resolveYear(movie) {
  if (movie.year) return movie.year;
  const match = String(movie.title || "").match(/\((\d{4})\)\s*$/);
  return match ? match[1] : "نامشخص";
}

/* نرمال‌سازی نسبی فقط برای عرض نوار پیشرفت بدون دستکاری مقدار خام Score */
function computeNormalizedBarWidths(sortedMovies) {
  const scores = sortedMovies.map((m) => Number(m.score));
  const minScore = Math.min(...scores);
  const maxScore = Math.max(...scores);

  return scores.map((score) => {
    if (maxScore === minScore) {
      return 50; // جلوگیری از تقسیم بر صفر در صورت برابری تمام Scoreها
    }
    const normalized = (score - minScore) / (maxScore - minScore);
    return Math.round(normalized * 100);
  });
}

function formatRawScore(score) {
  const num = Number(score);
  return Number.isFinite(num) ? num.toFixed(3) : "0.000";
}

function renderRecommendationsGrid(rawRecommendations) {
  const container = document.getElementById("results-container");

  if (!Array.isArray(rawRecommendations) || rawRecommendations.length === 0) {
    renderEmptyError(
      "پیشنهادی از مدل دریافت نشد",
      "خروجی دریافتی خالی بود. لطفاً دوباره تلاش کنید یا فیلم‌های انتخابی خود را تغییر دهید.",
      "search.html",
      "بازگشت به انتخاب فیلم"
    );
    return;
  }

  // مرتب‌سازی نزولی بر اساس Score خام مدل
  const sorted = [...rawRecommendations]
    .sort((a, b) => Number(b.score) - Number(a.score))
    .slice(0, APP_CONFIG.TOP_K);

  const barWidths = computeNormalizedBarWidths(sorted);

  container.innerHTML = `<div class="rec-grid" id="rec-grid"></div>`;
  const grid = document.getElementById("rec-grid");

  grid.innerHTML = sorted
    .map((movie, index) => {
      const rank = index + 1;
      const theme = POSTER_THEMES[index % POSTER_THEMES.length];
      const year = resolveYear(movie);
      const rawScoreText = formatRawScore(movie.score);
      const barWidth = barWidths[index];
      const genres = Array.isArray(movie.genres) && movie.genres.length > 0
        ? movie.genres
        : ["MovieLens 1M"];

      // پوستر فقط در صورت وجود URL معتبر؛ در غیر این صورت Placeholder گرافیکی
      const posterHtml = movie.poster_url
        ? `<img src="${escapeHtml(movie.poster_url)}" alt="${escapeHtml(movie.title)}" class="poster-img" onerror="this.remove()" /><div class="poster-overlay"></div>`
        : "";

      return `
        <article class="rec-card ${rank === 1 ? "top-rank" : ""}" style="animation-delay: ${index * 65}ms;">
          <div class="rec-poster" style="background: ${theme.gradient};">
            ${posterHtml}
            <div class="rec-poster-top">
              <span class="rec-rank ${rank === 1 ? "rank-1" : ""}">#${rank}</span>
              <span class="rec-id-tag">id: ${movie.movie_id}</span>
            </div>
            <div class="rec-poster-center">${movie.poster_url ? "" : theme.emoji}</div>
            <div class="rec-poster-bottom">
              <span class="rec-year">${escapeHtml(String(year))}</span>
            </div>
          </div>

          <div class="rec-body">
            <div>
              <h2 class="rec-title">${escapeHtml(movie.title || `Movie #${movie.movie_id}`)}</h2>
              <div class="rec-genres">
                ${genres.map((g) => `<span class="genre-pill">${escapeHtml(g)}</span>`).join("")}
              </div>
            </div>

            <div class="score-wrap">
              <div class="score-label">
                <span>امتیاز مدل (Score)</span>
                <strong>${rawScoreText}</strong>
              </div>
              <div class="score-bar" title="نمای نسبی در میان پیشنهادهای فعلی">
                <div class="score-fill" data-width="${barWidth}%"></div>
              </div>
            </div>
          </div>
        </article>
      `;
    })
    .join("");

  requestAnimationFrame(() => {
    setTimeout(() => {
      document.querySelectorAll(".score-fill").forEach((bar) => {
        bar.style.width = bar.dataset.width;
      });
    }, 100);
  });
}

async function handleRefreshRecommendations() {
  const profile = getStorageData(APP_CONFIG.STORAGE_KEYS.PROFILE);
  const favorites = getStorageData(APP_CONFIG.STORAGE_KEYS.FAVORITES) || [];
  const favoriteIds = extractValidFavoriteIds(favorites);

  if (!isProfileValid(profile) || favoriteIds.length === 0) {
    showToast("اطلاعات پروفایل یا فیلم‌های انتخابی معتبر نیست.", "warning");
    return;
  }

  await fetchFreshRecommendations(profile, favoriteIds);
}

async function fetchFreshRecommendations(profile, favoriteIds) {
  const overlay = document.getElementById("loading-overlay");
  overlay.classList.add("active");

  const payload = {
    age_idx: profile.age_idx,
    gender_idx: profile.gender_idx,
    occ_idx: profile.occ_idx,
    favorite_movie_ids: favoriteIds,
    top_k: APP_CONFIG.TOP_K
  };

  try {
    const data = await ApiClient.getRecommendations(payload);
    sessionStorage.setItem(
      APP_CONFIG.STORAGE_KEYS.RECOMMENDATIONS,
      JSON.stringify({
        mode: data.mode || "model",
        profile: {
          age_idx: payload.age_idx,
          gender_idx: payload.gender_idx,
          occ_idx: payload.occ_idx
        },
        favorite_movie_ids: [...favoriteIds].sort((a, b) => a - b),
        recommendations: data.recommendations
      })
    );
    updateModeUI(data.mode || "model");
    renderRecommendationsGrid(data.recommendations);
    showToast("۱۰ پیشنهاد جدید با موفقیت دریافت شد.", "success");
  } catch (err) {
    updateModeUI("error");
    renderEmptyError(
      "خطا در دریافت پیشنهادها",
      err.message || "سرویس توصیه‌گر در دسترس نیست.",
      "search.html",
      "بازگشت به انتخاب فیلم"
    );
  } finally {
    overlay.classList.remove("active");
  }
}

function renderEmptyError(title, desc, href, btnText) {
  document.getElementById("results-container").innerHTML = `
    <div class="glass-panel error-card">
      <h2>${escapeHtml(title)}</h2>
      <p>${escapeHtml(desc)}</p>
      <a href="${href}" class="btn btn-primary">${escapeHtml(btnText)}</a>
    </div>
  `;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text ?? "";
  return div.innerHTML;
}

function showToast(message, type = "error") {
  const container = document.getElementById("toast-container");
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => toast.remove(), 3200);
}