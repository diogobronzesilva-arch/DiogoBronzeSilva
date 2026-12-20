(() => {
  "use strict";

  const filters = document.querySelector(".notes-filters");
  if (!filters) return;
  const groups = document.querySelectorAll("[data-note-group]");
  const topic = filters.querySelector('[name="topic"]');
  const language = filters.querySelector('[name="language"]');
  const query = filters.querySelector('[name="query"]');
  const status = filters.querySelector('[role="status"]');
  if (!topic || !language || !query || !status) return;

  function normalize(text) {
    return text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().trim();
  }

  const archive = Array.from(groups, (group) => ({
    group,
    entries: Array.from(group.querySelectorAll("[data-topic]"), (entry) => {
      const titleEl = entry.querySelector(".entry__title");
      const dekEl = entry.querySelector(".entry__dek");
      return {
        entry,
        text: normalize((titleEl ? titleEl.textContent : "") + " " + (dekEl ? dekEl.textContent : "")),
      };
    }),
  }));

  let announceTimer = null;

  function announce(total) {
    status.textContent = total ? `${status.dataset.count} · ${total}` : status.dataset.empty;
  }

  function updateArchive(debounceStatus = false) {
    const search = normalize(query.value);
    let total = 0;

    for (const { group, entries } of archive) {
      let visible = 0;
      for (const { entry, text } of entries) {
        const languages = (entry.dataset.lang || "").split(/\s+/).filter(Boolean);
        const matches = (!topic.value || entry.dataset.topic === topic.value) &&
          (!language.value || languages.includes(language.value)) &&
          text.includes(search);
        entry.hidden = !matches;
        if (matches) visible += 1;
      }
      group.hidden = visible === 0;
      total += visible;
    }

    if (announceTimer !== null) {
      window.clearTimeout(announceTimer);
      announceTimer = null;
    }
    if (debounceStatus) {
      announceTimer = window.setTimeout(() => {
        announce(total);
        announceTimer = null;
      }, 250);
    } else {
      announce(total);
    }
  }

  topic.addEventListener("change", () => updateArchive(false));
  language.addEventListener("change", () => updateArchive(false));
  query.addEventListener("input", () => updateArchive(true));
  updateArchive(false);
  filters.hidden = false;
})();
