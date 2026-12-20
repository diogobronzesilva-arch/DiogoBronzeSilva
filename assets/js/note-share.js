(() => {
  "use strict";

  const share = document.querySelector(".note-share");
  if (!share) return;
  const copy = share.querySelector("[data-copy-link]");
  const status = share.querySelector('[role="status"]');
  const fallback = share.querySelector("input");
  const canonical = document.querySelector('link[rel="canonical"]');
  if (!copy || !status || !fallback || !canonical) return;

  const url = canonical.href;
  let resetTimer = null;

  copy.addEventListener("click", async () => {
    if (resetTimer !== null) {
      window.clearTimeout(resetTimer);
      resetTimer = null;
    }
    status.textContent = "";
    try {
      await navigator.clipboard.writeText(url);
      fallback.hidden = true;
      window.requestAnimationFrame(() => {
        status.textContent = copy.dataset.copied;
      });
      resetTimer = window.setTimeout(() => {
        status.textContent = "";
        resetTimer = null;
      }, 4000);
    } catch {
      fallback.value = url;
      fallback.hidden = false;
      fallback.focus();
      fallback.select();
    }
  });

  share.hidden = false;
})();
