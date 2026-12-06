// Quiz catalogue: category filtering, search, and the "configure quiz" drawer.
(() => {
  "use strict";

  const PLATFORM_MAX = JSON.parse(document.getElementById("maxQuestions").textContent);
  const MIN = 1;

  // ---------------- Filtering & search ----------------
  const pills = document.querySelectorAll(".filter-pills [data-filter]");
  const cols = document.querySelectorAll(".quiz-col");
  const search = document.getElementById("quizSearch");
  const noResults = document.getElementById("noResults");
  let activeFilter = document.querySelector(".filter-pills .active")?.dataset.filter || "all";

  const applyFilters = () => {
    const term = (search?.value || "").trim().toLowerCase();
    let visible = 0;
    cols.forEach((col) => {
      const matchesCat = activeFilter === "all" || col.dataset.category === activeFilter;
      const matchesTerm = !term || col.dataset.name.includes(term);
      const show = matchesCat && matchesTerm;
      col.classList.toggle("is-hidden", !show);
      if (show) visible += 1;
    });
    noResults?.classList.toggle("d-none", visible > 0 || cols.length === 0);
  };

  pills.forEach((pill) => {
    pill.addEventListener("click", () => {
      pills.forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
      activeFilter = pill.dataset.filter;
      const url = new URL(window.location);
      if (activeFilter === "all") url.searchParams.delete("category");
      else url.searchParams.set("category", activeFilter);
      history.replaceState(null, "", url);
      applyFilters();
    });
  });
  search?.addEventListener("input", applyFilters);
  applyFilters();

  // ---------------- Drawer ----------------
  const drawer = document.getElementById("quizDrawer");
  if (!drawer) return;

  const range = document.getElementById("numQuestionsRange");
  const input = document.getElementById("numQuestionsInput");
  const display = document.getElementById("drawerCountDisplay");
  const rangeMaxLabel = document.getElementById("drawerRangeMax");
  const inputMaxLabel = document.getElementById("drawerInputMax");
  const availability = document.getElementById("drawerAvailability");
  const form = document.getElementById("startQuizForm");
  const startBtn = document.getElementById("startQuizBtn");
  let currentMax = PLATFORM_MAX;

  const clamp = (n) => Math.min(currentMax, Math.max(MIN, Number.isFinite(n) ? n : MIN));

  const setCount = (value, { fromInput = false } = {}) => {
    const n = clamp(parseInt(value, 10));
    range.value = n;
    if (!fromInput) input.value = n;
    display.textContent = n;
  };

  range.addEventListener("input", () => setCount(range.value));
  input.addEventListener("input", () => {
    if (input.value === "") return;
    setCount(input.value, { fromInput: true });
  });
  input.addEventListener("blur", () => setCount(input.value));

  drawer.querySelectorAll("[data-pick]").forEach((btn) => {
    btn.addEventListener("click", () => setCount(btn.dataset.pick === "max" ? currentMax : btn.dataset.pick));
  });

  // Fill the drawer with the clicked card's data.
  drawer.addEventListener("show.bs.offcanvas", (event) => {
    const card = event.relatedTarget;
    if (!card) return;

    const available = parseInt(card.dataset.questionCount, 10) || 0;
    currentMax = Math.max(MIN, Math.min(PLATFORM_MAX, available));

    document.getElementById("drawerCategoryId").value = card.dataset.categoryId;
    document.getElementById("quizDrawerLabel").textContent = card.dataset.categoryName;
    document.getElementById("drawerDesc").textContent = card.dataset.categoryDesc;
    document.getElementById("drawerIcon").className = "bi " + card.dataset.categoryIcon;

    range.max = currentMax;
    input.max = currentMax;
    rangeMaxLabel.textContent = currentMax;
    inputMaxLabel.textContent = currentMax;
    availability.innerHTML =
      `<i class="bi bi-info-circle me-1"></i>${available} question${available === 1 ? "" : "s"} available in this subject` +
      (available < PLATFORM_MAX ? ` (the maximum is ${PLATFORM_MAX} when enough questions exist).` : ".");

    // Hide quick picks larger than what this subject can offer.
    drawer.querySelectorAll("[data-pick]").forEach((btn) => {
      const v = btn.dataset.pick;
      btn.classList.toggle("d-none", v !== "max" && parseInt(v, 10) > currentMax);
    });

    setCount(Math.min(10, currentMax));
    startBtn.disabled = false;
    startBtn.innerHTML = '<i class="bi bi-play-fill me-1"></i>Start quiz';
  });

  form.addEventListener("submit", () => {
    setCount(input.value);
    startBtn.disabled = true;
    startBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>Preparing your quiz...';
  });

  // Restore the button if the user navigates back to this page.
  window.addEventListener("pageshow", () => {
    startBtn.disabled = false;
    startBtn.innerHTML = '<i class="bi bi-play-fill me-1"></i>Start quiz';
  });
})();
