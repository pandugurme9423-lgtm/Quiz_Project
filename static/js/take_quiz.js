// Quiz attempt page: progress tracking, timer, and safe submission.
(() => {
  "use strict";

  const form = document.getElementById("quizForm");
  if (!form) return;

  const total = parseInt(form.dataset.total, 10) || 0;
  const cards = [...form.querySelectorAll("[data-question]")];
  const answeredEl = document.getElementById("answeredCount");
  const progress = document.getElementById("answerProgress");
  const bar = progress.querySelector(".progress-bar");
  const submitBtn = document.getElementById("submitQuizBtn");
  const modalEl = document.getElementById("unansweredModal");
  const modal = new bootstrap.Modal(modalEl);
  let submitting = false;

  const unansweredCards = () => cards.filter((c) => !c.querySelector("input:checked"));

  const update = () => {
    const answered = total - unansweredCards().length;
    answeredEl.textContent = answered;
    bar.style.width = (total ? (answered / total) * 100 : 0) + "%";
    progress.setAttribute("aria-valuenow", answered);
    cards.forEach((c) => {
      const isAnswered = !!c.querySelector("input:checked");
      c.classList.toggle("answered", isAnswered);
      if (isAnswered) c.classList.remove("unanswered-flag");
    });
  };

  form.addEventListener("change", (e) => {
    update();
    // Gently move to the next unanswered question.
    const card = e.target.closest("[data-question]");
    const next = cards.slice(cards.indexOf(card) + 1).find((c) => !c.querySelector("input:checked"));
    if (next && window.matchMedia("(min-width: 768px)").matches) {
      setTimeout(() => next.scrollIntoView({ behavior: "smooth", block: "start" }), 200);
    }
  });

  // ---- Timer ----
  const elapsedEl = document.getElementById("elapsed");
  const start = Date.now();
  setInterval(() => {
    const s = Math.floor((Date.now() - start) / 1000);
    elapsedEl.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
  }, 1000);

  // ---- Submission ----
  const doSubmit = () => {
    submitting = true;
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>Scoring...';
    form.submit();
  };

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    if (submitting) return;
    const missing = unansweredCards();
    if (missing.length) {
      document.getElementById("unansweredCount").textContent = missing.length;
      missing.forEach((c) => c.classList.add("unanswered-flag"));
      modal.show();
      return;
    }
    doSubmit();
  });

  document.getElementById("confirmSubmitBtn").addEventListener("click", () => {
    modal.hide();
    doSubmit();
  });

  modalEl.addEventListener("hidden.bs.modal", () => {
    if (submitting) return;
    const first = unansweredCards()[0];
    first?.scrollIntoView({ behavior: "smooth", block: "start" });
    first?.querySelector("input")?.focus({ preventScroll: true });
  });

  // Warn before leaving mid-quiz with answers selected.
  window.addEventListener("beforeunload", (e) => {
    if (!submitting && unansweredCards().length < total) {
      e.preventDefault();
      e.returnValue = "";
    }
  });

  update();
})();
