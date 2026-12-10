document.addEventListener("DOMContentLoaded", () => {
  initNavbarScroll();
  initSpotlight();
  initPosterStage();
  initScrollReveal();
  initCounters();
  checkExistingSession();
  checkBackendHealth();
});

/* ۱. تغییر حالت نوار ناوبری هنگام اسکرول */
function initNavbarScroll() {
  const navbar = document.getElementById("navbar");
  if (!navbar) return;

  window.addEventListener("scroll", () => {
    navbar.classList.toggle("scrolled", window.scrollY > 24);
  });
}

/* ۲. نور سینمایی دنبال‌کننده موس */
function initSpotlight() {
  const spotlight = document.getElementById("spotlight");
  if (!spotlight || window.matchMedia("(pointer: coarse)").matches) return;

  document.addEventListener("mousemove", (e) => {
    spotlight.style.opacity = "1";
    spotlight.style.left = `${e.clientX}px`;
    spotlight.style.top = `${e.clientY}px`;
  });

  document.addEventListener("mouseleave", () => {
    spotlight.style.opacity = "0";
  });
}

/* ۳. تعامل سه‌بعدی و چرخش کارت‌های پوستر */
function initPosterStage() {
  const stage = document.getElementById("poster-stage");
  if (!stage) return;

  const cards = Array.from(stage.querySelectorAll("[data-card]"));
  const positions = ["pos-front", "pos-mid", "pos-back"];

  stage.addEventListener("mousemove", (e) => {
    const rect = stage.getBoundingClientRect();
    const x = (e.clientX - rect.left) / rect.width;
    const y = (e.clientY - rect.top) / rect.height;

    const rotateY = (x - 0.5) * 18;
    const rotateX = (0.5 - y) * 18;
    stage.style.transform = `rotateX(${rotateX}deg) rotateY(${rotateY}deg)`;

    const frontCard = stage.querySelector(".pos-front");
    if (frontCard) {
      frontCard.style.setProperty("--mx", `${x * 100}%`);
      frontCard.style.setProperty("--my", `${y * 100}%`);
    }
  });

  stage.addEventListener("mouseleave", () => {
    stage.style.transform = "rotateX(0deg) rotateY(0deg)";
  });

  stage.addEventListener("click", () => {
    cards.forEach((card) => {
      const currentIdx = positions.findIndex((p) => card.classList.contains(p));
      card.classList.remove(...positions);
      const nextIdx = (currentIdx + 1) % positions.length;
      card.classList.add(positions[nextIdx]);
    });
  });
}

/* ۴. انیمیشن ظاهر شدن بخش‌ها هنگام اسکرول */
function initScrollReveal() {
  const elements = document.querySelectorAll(".reveal");
  if (!elements.length) return;

  const observer = new IntersectionObserver(
    (entries, obs) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("visible");
          obs.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.14 }
  );

  elements.forEach((el) => observer.observe(el));
}

/* ۵. شمارشگر انیمیشنی آمار */
function initCounters() {
  const counters = document.querySelectorAll(".stat-value[data-target]");
  if (!counters.length) return;

  const animateCount = (el) => {
    const target = Number(el.dataset.target);
    const suffix = el.dataset.suffix || "";
    const duration = 1300;
    const startTime = performance.now();

    const step = (now) => {
      const progress = Math.min((now - startTime) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      const current = Math.floor(eased * target);
      el.textContent = current.toLocaleString("en-US") + suffix;

      if (progress < 1) {
        requestAnimationFrame(step);
      } else {
        el.textContent = target.toLocaleString("en-US") + suffix;
      }
    };

    requestAnimationFrame(step);
  };

  const observer = new IntersectionObserver(
    (entries, obs) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          animateCount(entry.target);
          obs.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.4 }
  );

  counters.forEach((c) => observer.observe(c));
}

/* ۶. تشخیص پروفایل قبلی کاربر در Session */
function checkExistingSession() {
  const resumeHint = document.getElementById("resume-hint");
  if (!resumeHint) return;

  try {
    const key = typeof APP_CONFIG !== "undefined"
      ? APP_CONFIG.STORAGE_KEYS.PROFILE
      : "cinematch_user_profile";
    const saved = sessionStorage.getItem(key);
    if (saved) {
      const parsed = JSON.parse(saved);
      if (typeof parsed.age_idx === "number") {
        resumeHint.hidden = false;
      }
    }
  } catch {
    // نادیده گرفتن در صورت خالی یا نامعتبر بودن
  }
}

/* ۷. بررسی وضعیت سرور API نفر دوم (اختیاری و بدون خطا در حالت آفلاین) */
async function checkBackendHealth() {
  if (typeof APP_CONFIG === "undefined") return;

  const badge = document.getElementById("system-status-badge");
  const statusText = document.getElementById("system-status-text");
  const moviesStat = document.getElementById("stat-movies-count");
  if (!badge || !statusText) return;

  try {
    const res = await fetch(`${APP_CONFIG.API_BASE_URL}/health`, {
      signal: AbortSignal.timeout(1800)
    });
    if (!res.ok) return;

    const data = await res.json();
    badge.classList.add("connected");
    statusText.textContent = data.mode === "model" ? "Model Connected" : "API Ready (Mock)";

    if (moviesStat && typeof data.total_movies === "number" && data.total_movies > 0) {
      moviesStat.dataset.target = String(data.total_movies);
    }
  } catch {
    // در حالت آفلاین یا قبل از بالا آمدن FastAPI، روی Mock Mode باقی می‌ماند
  }
}