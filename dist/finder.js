// The native dialog keeps focus within search and restores it to the opener.
(() => {
  "use strict";
  window.setupMeasureFinder = (families, labels, select) => {
    const index = window.AtlasMeasureSearch.create(families, labels);
    const dialog = document.querySelector("#finder");
    const input = dialog.querySelector("input");
    const list = dialog.querySelector("[role=listbox]");
    const count = dialog.querySelector("[role=status]");
    const triggers = document.querySelectorAll(".find-measure");
    let results = [];
    let active = -1;

    function highlight(position) {
      list.children[active]?.setAttribute("aria-selected", "false");
      active = position;
      const choice = list.children[active];
      if (!choice) {
        input.removeAttribute("aria-activedescendant");
        return;
      }
      input.setAttribute("aria-activedescendant", choice.id);
      choice.setAttribute("aria-selected", "true");
      choice.scrollIntoView({ block: "nearest" });
    }

    function render() {
      results = index.find(input.value);
      highlight(-1);
      list.replaceChildren();
      count.textContent = results.length
        ? results.length === index.count ? "All " + index.count + " measures"
          : results.length + (results.length === 1 ? " result" : " results")
        : "No matching measures. Try a shorter term, like “tax” or “rent”.";
      for (const { item, proxy } of results) {
        const row = document.createElement("li");
        row.id = "finder-option-" + list.children.length;
        row.setAttribute("role", "option");
        row.setAttribute("aria-selected", "false");
        const group = document.createElement("small");
        group.textContent = item.label + (proxy ? " · Related measure" : "");
        const name = document.createElement("strong");
        name.textContent = item.title;
        const meta = document.createElement("span");
        meta.textContent = item.dataset.unit + " · " + item.dataset.period;
        row.append(group, name, meta);
        list.append(row);
      }
      list.scrollTop = 0;
      if (input.value.trim() && results.length) highlight(0);
    }

    function choose(position) {
      const result = results[position];
      if (!result) return;
      dialog.close();
      select(result.item.family, result.item.dataset);
    }

    input.addEventListener("input", render);
    input.addEventListener("keydown", event => {
      if (event.isComposing) return;
      if (event.key === "Escape") {
        event.preventDefault();
        dialog.close();
        return;
      }
      if (!results.length) return;
      if (event.key === "Enter") {
        event.preventDefault();
        choose(Math.max(0, active));
      } else if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        const next = event.key === "ArrowDown" ? active + 1 : active < 0 ? results.length - 1 : active - 1;
        highlight((next + results.length) % results.length);
      }
    });
    list.addEventListener("click", event => {
      const row = event.target.closest('[role="option"]');
      if (row) choose([...list.children].indexOf(row));
    });
    dialog.querySelector("button").addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", event => {
      if (event.target === dialog) dialog.close();
    });
    for (const trigger of triggers) {
      trigger.querySelector("b").textContent = index.count;
      trigger.disabled = false;
      trigger.addEventListener("click", () => {
        input.value = "";
        dialog.showModal();
        render();
        input.focus();
      });
    }
  };
})();
