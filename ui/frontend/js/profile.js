const QUICK_OCC_IDS = [4, 12, 17, 1, 2, 6, 7];

const profileState = {
  mappings: null,
  mappingsLoaded: false,
  age_idx: null,
  gender_idx: null,
  occ_idx: null
};

document.addEventListener("DOMContentLoaded", async () => {
  initSpotlight();
  const loaded = await loadMappings();
  if (loaded) {
    renderAgeOptions();
    renderGenderOptions();
    renderOccupationOptions();
    loadSavedProfile();
  }
  bindFormSubmit();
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

async function loadMappings() {
  const sourceTag = document.getElementById("mapping-source-tag");
  const badge = document.getElementById("system-status-badge");
  const statusText = document.getElementById("system-status-text");
  const submitBtn = document.querySelector('#profile-form button[type="submit"]');

  try {
    const { source, data } = await ApiClient.getMappings();
    profileState.mappings = data;
    profileState.mappingsLoaded = true;

    if (source === "api") {
      sourceTag.textContent = "منبع نگاشت: API واقعی (Mapping زمان آموزش مدل)";
      badge.classList.add("connected");
      statusText.textContent = "API Connected";
    } else {
      sourceTag.textContent = "منبع نگاشت: حالت آزمایشی (Mock Mode)";
      badge.classList.remove("connected");
      statusText.textContent = "Mock Mode";
    }
    return true;
  } catch (err) {
    profileState.mappingsLoaded = false;
    sourceTag.textContent = `خطا در دریافت Mapping: ${err.message}`;
    badge.classList.remove("connected");
    statusText.textContent = "API Disconnected";
    if (submitBtn) submitBtn.disabled = true;
    showToast(err.message || "خطا در ارتباط با سرور برای دریافت Mappingها", "error");
    return false;
  }
}

function renderAgeOptions() {
  const container = document.getElementById("age-grid");
  container.innerHTML = profileState.mappings.ages
    .map(
      (item) => `
      <div class="choice-card" data-age-idx="${item.idx}">
        <span class="choice-main">${escapeHtml(item.label)}</span>
        <span class="choice-sub">age_idx: ${item.idx}</span>
      </div>
    `
    )
    .join("");

  container.querySelectorAll(".choice-card").forEach((card) => {
    card.addEventListener("click", () => selectAge(Number(card.dataset.ageIdx)));
  });
}

function renderGenderOptions() {
  const container = document.getElementById("gender-grid");
  container.innerHTML = profileState.mappings.genders
    .map((item) => {
      const isFemale = item.code === "F" || item.idx === 0;
      const icon = isFemale ? "👩" : "👨";
      return `
        <div class="choice-card gender-card" data-gender-idx="${item.idx}">
          <span>${icon}</span>
          <span>${escapeHtml(item.label)}</span>
        </div>
      `;
    })
    .join("");

  container.querySelectorAll(".gender-card").forEach((card) => {
    card.addEventListener("click", () => selectGender(Number(card.dataset.genderIdx)));
  });
}

function renderOccupationOptions() {
  const quickWrap = document.getElementById("quick-occ");
  const select = document.getElementById("occ-select");

  const availableQuick = QUICK_OCC_IDS
    .map((id) => profileState.mappings.occupations.find((o) => o.idx === id))
    .filter(Boolean);

  quickWrap.innerHTML = availableQuick
    .map((occ) => `<button type="button" class="occ-chip" data-occ-idx="${occ.idx}">${escapeHtml(occ.label)}</button>`)
    .join("");

  quickWrap.querySelectorAll(".occ-chip").forEach((chip) => {
    chip.addEventListener("click", () => selectOccupation(Number(chip.dataset.occIdx)));
  });

  select.innerHTML = `<option value="">-- انتخاب شغل از فهرست کامل --</option>`;
  profileState.mappings.occupations.forEach((occ) => {
    const opt = document.createElement("option");
    opt.value = occ.idx;
    opt.textContent = `${occ.label} (occ_idx: ${occ.idx})`;
    select.appendChild(opt);
  });

  select.addEventListener("change", (e) => {
    if (e.target.value === "") {
      profileState.occ_idx = null;
      syncOccupationUI();
      updatePreview();
    } else {
      selectOccupation(Number(e.target.value));
    }
  });
}

function selectAge(idx) {
  if (!profileState.mappings?.ages.some((a) => a.idx === idx)) return;
  profileState.age_idx = idx;
  document.getElementById("block-age").classList.remove("has-error");
  document.querySelectorAll("[data-age-idx]").forEach((el) => {
    el.classList.toggle("selected", Number(el.dataset.ageIdx) === idx);
  });
  updatePreview();
}

function selectGender(idx) {
  if (!profileState.mappings?.genders.some((g) => g.idx === idx)) return;
  profileState.gender_idx = idx;
  document.getElementById("block-gender").classList.remove("has-error");
  document.querySelectorAll("[data-gender-idx]").forEach((el) => {
    el.classList.toggle("selected", Number(el.dataset.genderIdx) === idx);
  });
  updatePreview();
}

function selectOccupation(idx) {
  if (!profileState.mappings?.occupations.some((o) => o.idx === idx)) return;
  profileState.occ_idx = idx;
  document.getElementById("block-occ").classList.remove("has-error");
  syncOccupationUI();
  updatePreview();
}

function syncOccupationUI() {
  const select = document.getElementById("occ-select");
  select.value = profileState.occ_idx !== null ? String(profileState.occ_idx) : "";

  document.querySelectorAll(".occ-chip").forEach((chip) => {
    chip.classList.toggle("selected", Number(chip.dataset.occIdx) === profileState.occ_idx);
  });
}

function updatePreview() {
  if (!profileState.mappings) return;
  const ageObj = profileState.mappings.ages.find((a) => a.idx === profileState.age_idx);
  const genderObj = profileState.mappings.genders.find((g) => g.idx === profileState.gender_idx);
  const occObj = profileState.mappings.occupations.find((o) => o.idx === profileState.occ_idx);

  const ageEl = document.getElementById("prev-age-label");
  const genderEl = document.getElementById("prev-gender-label");
  const occEl = document.getElementById("prev-occ-label");
  const avatarEl = document.getElementById("preview-avatar");

  ageEl.textContent = ageObj ? ageObj.label : "انتخاب نشده";
  ageEl.classList.toggle("filled", Boolean(ageObj));

  genderEl.textContent = genderObj ? genderObj.label : "انتخاب نشده";
  genderEl.classList.toggle("filled", Boolean(genderObj));
  avatarEl.textContent = genderObj ? (genderObj.code === "F" || genderObj.idx === 0 ? "👩" : "👨") : "👤";

  occEl.textContent = occObj ? occObj.label : "انتخاب نشده";
  occEl.classList.toggle("filled", Boolean(occObj));

  document.getElementById("mapping-json-preview").textContent = JSON.stringify(
    {
      age_idx: profileState.age_idx,
      gender_idx: profileState.gender_idx,
      occ_idx: profileState.occ_idx
    },
    null,
    2
  );

  const completed = [profileState.age_idx, profileState.gender_idx, profileState.occ_idx].filter(
    (v) => v !== null
  ).length;
  const percent = Math.round((completed / 3) * 100);
  document.getElementById("completion-percent").textContent = `${percent}%`;
  document.getElementById("completion-fill").style.width = `${percent}%`;
}

function loadSavedProfile() {
  try {
    const raw = sessionStorage.getItem(APP_CONFIG.STORAGE_KEYS.PROFILE);
    if (!raw) {
      updatePreview();
      return;
    }
    const saved = JSON.parse(raw);
    if (typeof saved.age_idx === "number") selectAge(saved.age_idx);
    if (typeof saved.gender_idx === "number") selectGender(saved.gender_idx);
    if (typeof saved.occ_idx === "number") selectOccupation(saved.occ_idx);
  } catch {
    updatePreview();
  }
}

function bindFormSubmit() {
  const form = document.getElementById("profile-form");
  form.addEventListener("submit", (e) => {
    e.preventDefault();

    if (!profileState.mappingsLoaded) {
      showToast("امکان ثبت بدون دریافت Mapping معتبر از سرور وجود ندارد.", "error");
      return;
    }

    let valid = true;
    if (profileState.age_idx === null) {
      document.getElementById("block-age").classList.add("has-error");
      valid = false;
    }
    if (profileState.gender_idx === null) {
      document.getElementById("block-gender").classList.add("has-error");
      valid = false;
    }
    if (profileState.occ_idx === null) {
      document.getElementById("block-occ").classList.add("has-error");
      valid = false;
    }

    if (!valid) {
      showToast("لطفاً تمام مشخصات (سن، جنسیت و شغل) را انتخاب کنید.", "warning");
      return;
    }

    const ageObj = profileState.mappings.ages.find((a) => a.idx === profileState.age_idx);
    const genderObj = profileState.mappings.genders.find((g) => g.idx === profileState.gender_idx);
    const occObj = profileState.mappings.occupations.find((o) => o.idx === profileState.occ_idx);

    const payload = {
      age_idx: profileState.age_idx,
      gender_idx: profileState.gender_idx,
      occ_idx: profileState.occ_idx,
      age_label: ageObj ? ageObj.label : "",
      gender_label: genderObj ? genderObj.label : "",
      occ_label: occObj ? occObj.label : ""
    };

    // باطل کردن Cache نتایج قبلی در صورت تغییر پروفایل
    sessionStorage.removeItem(APP_CONFIG.STORAGE_KEYS.RECOMMENDATIONS);
    sessionStorage.setItem(APP_CONFIG.STORAGE_KEYS.PROFILE, JSON.stringify(payload));

    showToast("مشخصات ذخیره شد! در حال انتقال به انتخاب فیلم...", "success");
    setTimeout(() => {
      window.location.href = "search.html";
    }, 350);
  });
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