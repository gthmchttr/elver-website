// Finds parts of the docs. The words of all pages load when somebody searches.
{
  const box = document.getElementById("search");
  const words = document.getElementById("words");
  const hits = document.getElementById("hits");
  const none = document.getElementById("none");
  let index;
  window.found = (parts) => {
    index = parts.map(([url, page, title, text]) => ({ url, page, title, text, low: [title || page, page, text].map((t) => t.toLowerCase()) }));
    look();
  };

  function openSearch() {
    box.showModal();
    words.select();
    if (index) return;
    const script = document.createElement("script");
    script.src = new URL("search-index.js", document.getElementById("search-js").src);
    script.onerror = () => (none.textContent = "The search could not be loaded.");
    document.head.append(script);
  }

  // Every word has to occur. A title counts most, then the page, then the text.
  function score(part, terms) {
    let sum = 0;
    for (const term of terms) {
      const [title, page, text] = part.low;
      const at = title.indexOf(term);
      if (at >= 0) sum += title === term ? 60 : at === 0 ? 40 : 25;
      else if (page.includes(term)) sum += 10;
      else if (text.includes(term)) sum += 4;
      else return 0;
    }
    return sum + (part.title ? 0 : 5);
  }

  function look() {
    const terms = words.value.toLowerCase().split(/\s+/).filter(Boolean);
    hits.replaceChildren();
    none.textContent = "";
    if (!index || !terms.length) return;
    const best = index.map((part) => [score(part, terms), part]).filter(([n]) => n).sort((a, b) => b[0] - a[0]).slice(0, 8);
    if (!best.length) none.textContent = `Nothing found for “${words.value}”.`;
    for (const [, part] of best) {
      const link = document.createElement("a");
      link.href = part.url;
      const title = document.createElement("strong");
      title.textContent = part.title || part.page;
      const where = document.createElement("span");
      where.textContent = part.title ? part.page : "";
      const about = document.createElement("small");
      const at = Math.max(0, part.low[2].indexOf(terms[0]) - 40);
      const from = at ? part.text.indexOf(" ", at) + 1 : 0;
      const cut = part.text.length > from + 130;
      const to = cut ? part.text.lastIndexOf(" ", from + 130) : part.text.length;
      about.textContent = (from ? "… " : "") + part.text.slice(from, to) + (cut ? " …" : "");
      link.append(title, " ", where, about);
      const item = document.createElement("li");
      item.append(link);
      hits.append(item);
    }
  }

  for (const button of document.querySelectorAll("[data-find]")) button.addEventListener("click", openSearch);
  words.addEventListener("input", look);
  box.addEventListener("click", (event) => (event.target === box || event.target.closest("a")) && box.close());
  box.addEventListener("keydown", (event) => {
    const links = [...hits.querySelectorAll("a")];
    const at = links.indexOf(document.activeElement);
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const next = at + (event.key === "ArrowDown" ? 1 : -1);
      (links[next] || (next < 0 ? words : links[at]))?.focus();
    } else if (event.key === "Enter" && document.activeElement === words) {
      event.preventDefault();
      links[0]?.click();
    }
  });
  addEventListener("keydown", (event) => {
    if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey || box.open || event.target.closest("input, select, textarea")) return;
    event.preventDefault();
    openSearch();
  });
}
