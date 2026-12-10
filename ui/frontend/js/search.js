const searchState = {
  profile: null,
  favorites: [],
  currentResults: [],
  selectedGenre: "ALL",
  debounceTimer: null,
  activeController: null,
  latestRequestId: 0
};

document.addEventListener("DOMContentLoaded", () => {
  initSpotlight();
  loadUserProfile();
  loadSavedFavorites();
  bindEvents();
  executeSearch("");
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

function loadUserProfile() {
  try {
    const raw = sessionStorage.getItem(APP_CONFIG.STORAGE_KEYS.PROFILE);
    if (!raw) {
      showToast("لطفاً ابتدا مشخصات کاربری خود را تکمیل کنید.", "warning");
      setTimeout(() => {
        window.location.href = "profile.html";
      }, 800);
      return;
    }

    const parsed = JSON.parse(raw);
    if (
      !Number.isInteger(parsed.age_idx) ||
      !Number.isInteger(parsed.gender_idx) ||
      !Number.isInteger(parsed.occ_idx)
    ) {
      throw new Error("Invalid profile");
    }

    searchState.profile = parsed;
    document.getElementById("profile-summary-text").textContent =
      `${parsed.gender_label || "کاربر"} • ${parsed.age_label || ""} • ${parsed.occ_label || ""}`;
  } catch {
    showToast("اطلاعات پروفایل نامعتبر است؛ به صفحه پروفایل هدایت می‌شوید.", "warning");
    setTimeout(() => {
      window.location.href = "profile.html";
    }, 800);
  }
}

function loadSavedFavorites() {
  const maxFavs = APP_CONFIG.MAX_FAVORITES || 20;
  try {
    const raw = sessionStorage.getItem(APP_CONFIG.STORAGE_KEYS.FAVORITES);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed)) {
        const seen = new Set();
        const validFavs = [];

        for (const item of parsed) {
          if (
            item &&
            Number.isInteger(item.movie_id) &&
            item.movie_id > 0 &&
            typeof item.title === "string" &&
            item.title.trim() !== "" &&
            !seen.has(item.movie_id)
          ) {
            seen.add(item.movie_id);
            validFavs.push({
              movie_id: item.movie_id,
              title: item.title,
              year: Number.isInteger(item.year) ? item.year : null,
              genres: Array.isArray(item.genres) ? item.genres : []
            });
          }
          if (validFavs.length >= maxFavs) break;
        }

        searchState.favorites = validFavs;
        if (parsed.length > maxFavs) {
          showToast(`حداکثر ${maxFavs} فیلم قابل نگهداری است؛ لیست تنظیم شد.`, "warning");
        }
        saveFavorites();
      }
    }
  } catch {
    searchState.favorites = [];
  }
  renderFavorites();
}

function saveFavorites() {
  sessionStorage.setItem(
    APP_CONFIG.STORAGE_KEYS.FAVORITES,
    JSON.stringify(searchState.favorites)
  );
  // با تغییر لیست علاقه‌مندی‌ها، Cache نتایج قبلی نامعتبر می‌شود
  sessionStorage.removeItem(APP_CONFIG.STORAGE_KEYS.RECOMMENDATIONS);
}

function bindEvents() {
  const input = document.getElementById("movie-search-input");
  const clearBtn = document.getElementById("clear-search-btn");

  input.addEventListener("input", () => {
    clearBtn.classList.toggle("visible", input.value.length > 0);
    clearTimeout(searchState.debounceTimer);
    searchState.debounceTimer = setTimeout(() => {
      executeSearch(input.value);
    }, 240);
  });

  clearBtn.addEventListener("click", () => {
    input.value = "";
    clearBtn.classList.remove("visible");
    executeSearch("");
    input.focus();
  });

  // ارسال فیلتر ژانر به API بک‌اند تا روی کل دیتاست اعمال شود
  document.querySelectorAll("#genre-filters .genre-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll("#genre-filters .genre-chip").forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");
      searchState.selectedGenre = chip.dataset.genre || "ALL";
      executeSearch(input.value);
    });
  });

  document.getElementById("clear-all-favs-btn").addEventListener("click", () => {
    if (searchState.favorites.length === 0) return;
    searchState.favorites = [];
    saveFavorites();
    renderFavorites();
    renderSearchResults();
    showToast("فهرست انتخاب‌ها پاک شد.", "warning");
  });

  document.getElementById("get-recs-btn").addEventListener("click", handleGetRecommendations);
}

async function executeSearch(query) {
  const countLabel = document.getElementById("results-count-label");
  const badge = document.getElementById("connection-badge");
  const connText = document.getElementById("connection-text");

  if (searchState.activeController) {
    searchState.activeController.abort();
  }

  const controller = new AbortController();
  searchState.activeController = controller;
  const requestId = ++searchState.latestRequestId;

  countLabel.textContent = "در حال جست‌وجو...";

  try {
    const { source, results } = await ApiClient.searchMovies(
      query,
      APP_CONFIG.SEARCH_LIMIT || 30,
      searchState.selectedGenre,
      controller.signal
    );

    if (requestId !== searchState.latestRequestId) return;

    searchState.currentResults = results;

    if (source === "api") {
      badge.classList.add("connected");
      connText.textContent = "API Connected";
    } else {
      badge.classList.remove("connected");
      connText.textContent = "Mock Mode";
    }

    renderSearchResults();
  } catch (err) {
    if (err.name === "AbortError" || requestId !== searchState.latestRequestId) {
      return;
    }

    badge.classList.remove("connected");
    connText.textContent = "API Error";
    searchState.currentResults = [];
    document.getElementById("search-results").innerHTML =
      `<div class="empty-state">خطا در بارگذاری فیلم‌ها: ${escapeHtml(err.message)}</div>`;
    countLabel.textContent = "خطا در دریافت داده‌ها";
    showToast(err.message || "خطا در جست‌وجو", "error");
  }
}

function renderSearchResults() {
  const container = document.getElementById("search-results");
  const countLabel = document.getElementById("results-count-label");
  const maxFavs = APP_CONFIG.MAX_FAVORITES || 20;
  const limitReached = searchState.favorites.length >= maxFavs;

  // فیلتر نهایی سازگار با ژانر انتخاب‌شده (درخواست از کل دیتاست در Backend فیلتر شده است)
  const list =
    searchState.selectedGenre === "ALL"
      ? searchState.currentResults
      : searchState.currentResults.filter((m) =>
          (m.genres || []).includes(searchState.selectedGenre)
        );

  countLabel.textContent = `نمایش ${list.length} فیلم از دیتاست`;

  if (list.length === 0) {
    const q = document.getElementById("movie-search-input").value.trim();
    container.innerHTML = `
      <div class="empty-state">
        فیلمی ${q ? `با عنوان «${escapeHtml(q)}»` : "در این فیلتر"} در دیتاست MovieLens یافت نشد.
      </div>
    `;
    return;
  }

  container.innerHTML = list
    .map((movie) => {
      const isSelected = searchState.favorites.some((f) => f.movie_id === movie.movie_id);
      const isDisabled = isSelected || limitReached;
      const btnText = isSelected
        ? "✓ انتخاب شده"
        : limitReached
          ? `سقف ${maxFavs} فیلم`
          : "+ افزودن";

      const genresHtml = (movie.genres || [])
        .map((g) => `<span class="genre-pill">${escapeHtml(g)}</span>`)
        .join("");

      return `
        <article class="movie-row">
          <div class="movie-info">
            <h3>${escapeHtml(movie.title)}</h3>
            <div class="movie-tags">
              <span class="id-badge">movie_id: ${movie.movie_id}</span>
              ${genresHtml}
            </div>
          </div>
          <button
            type="button"
            class="btn-add"
            data-movie-id="${movie.movie_id}"
            ${isDisabled ? "disabled" : ""}
          >
            ${btnText}
          </button>
        </article>
      `;
    })
    .join("");

  container.querySelectorAll(".btn-add:not(:disabled)").forEach((btn) => {
    btn.addEventListener("click", () => {
      addFavorite(Number(btn.dataset.movieId));
    });
  });
}

function addFavorite(movieId) {
  const maxFavs = APP_CONFIG.MAX_FAVORITES || 20;

  if (searchState.favorites.length >= maxFavs) {
    showToast(`حداکثر ${maxFavs} فیلم می‌توانید انتخاب کنید.`, "warning");
    return;
  }

  if (searchState.favorites.some((f) => f.movie_id === movieId)) {
    showToast("این فیلم قبلاً انتخاب شده است.", "warning");
    return;
  }

  const movie = searchState.currentResults.find((m) => m.movie_id === movieId);
  if (!movie) return;

  searchState.favorites.push({
    movie_id: movie.movie_id,
    title: movie.title,
    year: Number.isInteger(movie.year) ? movie.year : null,
    genres: Array.isArray(movie.genres) ? movie.genres : []
  });

  document.getElementById("favorites-panel").classList.remove("has-error");
  saveFavorites();
  renderFavorites();
  renderSearchResults();

  if (searchState.favorites.length === maxFavs) {
    showToast(`«${movie.title}» اضافه شد (به سقف ${maxFavs} فیلم رسیدید).`, "warning");
  } else {
    showToast(`«${movie.title}» اضافه شد.`, "success");
  }
}

function removeFavorite(movieId) {
  searchState.favorites = searchState.favorites.filter((f) => f.movie_id !== movieId);
  saveFavorites();
  renderFavorites();
  renderSearchResults();
}

function renderFavorites() {
  const listEl = document.getElementById("fav-list");
  const countEl = document.getElementById("fav-count");
  const idsPreview = document.getElementById("fav-ids-preview");
  const maxFavs = APP_CONFIG.MAX_FAVORITES || 20;

  countEl.textContent = `${searchState.favorites.length} / ${maxFavs} فیلم`;
  idsPreview.textContent = JSON.stringify(searchState.favorites.map((m) => m.movie_id));

  if (searchState.favorites.length === 0) {
    listEl.innerHTML = `
      <div class="empty-state">
        هنوز فیلمی انتخاب نکرده‌اید.<br>
        حداقل ۱ و حداکثر ${maxFavs} فیلم اضافه کنید.
      </div>
    `;
    return;
  }

  listEl.innerHTML = searchState.favorites
    .map(
      (movie) => `
      <div class="fav-chip">
        <div class="fav-chip-info">
          <div class="fav-chip-title">${escapeHtml(movie.title)}</div>
          <div class="fav-chip-id">movie_id: ${movie.movie_id}</div>
        </div>
        <button type="button" class="btn-remove" title="حذف" data-remove-id="${movie.movie_id}">✕</button>
      </div>
    `
    )
    .join("");

  listEl.querySelectorAll(".btn-remove").forEach((btn) => {
    btn.addEventListener("click", () => {
      removeFavorite(Number(btn.dataset.removeId));
    });
  });
}

async function handleGetRecommendations() {
  const maxFavs = APP_CONFIG.MAX_FAVORITES || 20;

  if (!searchState.profile) {
    showToast("اطلاعات کاربر یافت نشد؛ به صفحه پروفایل هدایت می‌شوید.", "warning");
    window.location.href = "profile.html";
    return;
  }

  if (searchState.favorites.length === 0) {
    document.getElementById("favorites-panel").classList.add("has-error");
    showToast("لطفاً حداقل یک فیلم مورد علاقه انتخاب کنید.", "warning");
    return;
  }

  if (searchState.favorites.length > maxFavs) {
    showToast(`حداکثر ${maxFavs} فیلم مجاز است.`, "warning");
    return;
  }

  const overlay = document.getElementById("loading-overlay");
  overlay.classList.add("active");

  const favoriteIds = searchState.favorites.map((m) => m.movie_id);
  const payload = {
    age_idx: searchState.profile.age_idx,
    gender_idx: searchState.profile.gender_idx,
    occ_idx: searchState.profile.occ_idx,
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
    window.location.href = "results.html";
  } catch (err) {
    overlay.classList.remove("active");
    showToast(err.message || "خطا در دریافت پیشنهادها از سرور.", "error");
  }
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