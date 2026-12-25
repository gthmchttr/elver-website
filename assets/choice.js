// What to load, from where, to where: chosen once, followed by every page of the docs.
const TABLES = {{tables}};
const { names, labels, possible, near, common } = TABLES;
const KEYS = ["from", "to", "scenario"];
const at = (key) => document.getElementById(key);
const article = document.querySelector("article");
const needs = JSON.parse(article.dataset.needs || "{}");
const parts = [...article.children].filter((part) => part.matches("section"));
const more = document.createElement("section");
const loaded = {};
let choice;

const open = (from, to) => possible[from]?.[to] || [];
const fits = (when, c) => Object.entries(when).every(([key, values]) =>
  key === "either" ? values.includes(c.from) || values.includes(c.to) : values.includes(c[key]));

// The closest scenario that this source and destination have.
function closest(c) {
  const all = open(c.from, c.to);
  const good = needs.scenario ? needs.scenario.filter((s) => all.includes(s)) : all;
  return [c.scenario, ...(near[c.scenario] || [])].find((s) => good.includes(s)) || good[0];
}

// A guide about one kind of load shows that kind, without changing what was chosen.
function adapt(wanted) {
  if (fits(needs, wanted)) return wanted;
  const ids = Object.keys(names);
  let best;
  for (const from of [wanted.from, common.from, ...ids]) {
    for (const to of [wanted.to, common.to, ...ids]) {
      const c = { from, to, scenario: wanted.scenario };
      if (!(c.scenario = closest(c)) || !fits(needs, c)) continue;
      const cost = (from !== wanted.from) + (to !== wanted.to);
      if (!best || cost < best.cost) best = { c, cost };
    }
  }
  return best.c;
}

const sentence = (c) => `${names[c.from]} to ${names[c.to]}, ${labels[c.scenario]}`;

function fill(shown) {
  for (const place of article.querySelectorAll("[data-show]")) {
    const html = shown[place.dataset.show];
    if (html !== undefined && place.firstChild?.outerHTML !== html) {
      place.innerHTML = html;
      copyButtons(place);
    }
  }
  const words = { from: names[choice.from], to: names[choice.to], source: choice.from, target: choice.to, file: shown.file, scenario: labels[choice.scenario] };
  for (const word of article.querySelectorAll("[data-name]")) word.textContent = words[word.dataset.name];
  article.classList.remove("waiting");
}

// The files and output of one source and destination, all scenarios together.
function examples(key, then) {
  if (loaded[key]) return then(loaded[key]);
  const script = document.createElement("script");
  script.src = new URL(`choices/${key}.js`, at("choice-js").src);
  script.onload = () => then(loaded[key]);
  script.onerror = () => article.classList.remove("waiting");
  document.head.append(script);
}
function elver(key, data) { loaded[key] = data; }

// Parts for other choices go to the end of the page, closed.
function arrange() {
  more.replaceChildren();
  const title = document.createElement("h2");
  title.id = "more";
  title.textContent = "More";
  const about = document.createElement("p");
  about.textContent = "For other sources, destinations and scenarios.";
  more.append(title, about);
  for (const part of parts) {
    const id = part.querySelector("h2").id;
    const applies = fits(JSON.parse(part.dataset.when || "{}"), choice);
    for (const link of document.querySelectorAll(`.parts a[href="#${id}"], .toc a[href="#${id}"]`)) link.parentNode.hidden = !applies;
    if (applies) {
      article.append(part);
      continue;
    }
    const box = document.createElement("details");
    box.className = "part";
    const summary = document.createElement("summary");
    summary.textContent = part.querySelector("h2").textContent;
    const note = document.createElement("span");
    if (part.dataset.for !== summary.textContent.toLowerCase()) note.textContent = part.dataset.for;
    summary.append(" ", note);
    box.append(summary, part);
    more.append(box);
  }
  if (more.querySelector("details")) article.append(more);
  else more.remove();
  for (const list of document.querySelectorAll(".parts, .toc ul")) {
    list.querySelector(".more")?.remove();
    if (more.isConnected) {
      const item = document.createElement("li");
      item.className = "more";
      item.innerHTML = '<a href="#more">More</a>';
      list.append(item);
    }
  }
  for (const block of article.querySelectorAll("[data-when]:not(section)")) block.hidden = !fits(JSON.parse(block.dataset.when), choice);
}

function others() {
  const list = at("others");
  if (!list) return;
  list.replaceChildren(...open(choice.from, choice.to).filter((s) => s !== choice.scenario).map((s) => {
    const item = document.createElement("li");
    const link = document.createElement("a");
    link.href = `?from=${choice.from}&to=${choice.to}&scenario=${s}`;
    link.textContent = labels[s];
    link.addEventListener("click", (event) => {
      event.preventDefault();
      choose({ ...choice, scenario: s });
      scrollTo({ top: 0 });
    });
    item.append(link);
    return item;
  }));
}

function show(wanted) {
  choice = adapt(wanted);
  for (const key of ["from", "to"]) at(key).value = choice[key];
  const all = open(choice.from, choice.to);
  at("scenario").replaceChildren(...all.filter((s) => !needs.scenario || needs.scenario.includes(s)).map((s) => new Option(labels[s], s)));
  at("scenario").value = choice.scenario;
  for (const key of ["from", "to"]) {
    for (const option of at(key).options) {
      const c = { ...choice, [key]: option.value };
      option.disabled = !(c.scenario = closest(c)) || !fits(needs, c);
    }
  }
  const note = at("adapted");
  if (note) {
    note.hidden = choice === wanted;
    if (!note.hidden) note.textContent = `Your choice was ${sentence(wanted)}. This page is about another kind of load.`;
  }
  arrange();
  others();
  const key = `${choice.from}-${choice.to}`;
  const scenario = choice.scenario;
  if (!article.querySelector("[data-show], [data-name]")) return;
  examples(key, (data) => {
    if (key === `${choice.from}-${choice.to}` && scenario === choice.scenario) fill({ ...data[scenario], ...data.pair });
  });
}

function keep(c) {
  try {
    localStorage.setItem("elver", JSON.stringify(c));
  } catch {}
}

// A choice that somebody made is kept for the other pages, and in the address to share.
function choose(c) {
  c.scenario = closest(c) || c.scenario;
  keep(c);
  try {
    history.replaceState(null, "", `?${new URLSearchParams(c)}${location.hash}`);
  } catch {}
  show(c);
}

function known(c) {
  return c && open(c.from, c.to).includes(c.scenario) ? { from: c.from, to: c.to, scenario: c.scenario } : null;
}
function start() {
  const asked = known(Object.fromEntries(new URLSearchParams(location.search)));
  if (asked) {
    keep(asked);
    return asked;
  }
  try {
    return known(JSON.parse(localStorage.getItem("elver"))) || common;
  } catch {
    return common;
  }
}

// A link into a part under More opens it.
function reveal() {
  const target = location.hash.length > 1 && at(decodeURIComponent(location.hash.slice(1)));
  const box = target && target.closest("details");
  if (box) box.open = true;
  if (target) (box && target.matches("h2") ? box : target).scrollIntoView();
}

for (const key of KEYS) {
  at(key).addEventListener("change", () => choose(Object.fromEntries(KEYS.map((k) => [k, at(k).value]))));
}
addEventListener("hashchange", reveal);
const first = start();
if (KEYS.some((key) => first[key] !== common[key]) || !fits(needs, first)) article.classList.add("waiting");
show(first);
if (location.hash) reveal();

// The numbers of a graph at one place, for a pointer, a finger or the keyboard.
for (const name of ["pointerover", "focusin"]) {
  article.addEventListener(name, (event) => {
    const graph = event.target.closest(".graph");
    for (const other of article.querySelectorAll(".graph")) {
      const column = other === graph && event.target.closest("[data-tip]");
      const tip = other.querySelector(".tip");
      other.querySelectorAll(".at").forEach((g) => g.classList.toggle("on", !!column && g.dataset.at === column.dataset.at));
      tip.hidden = !column;
      if (!column) continue;
      tip.innerHTML = column.dataset.tip;
      const box = other.getBoundingClientRect(), place = column.getBoundingClientRect();
      const x = place.left + place.width / 2 - box.left;
      tip.style.left = `${Math.max(0, Math.min(x + 12, box.width - tip.offsetWidth))}px`;
    }
  });
}
article.addEventListener("pointerleave", () => article.querySelectorAll(".tip").forEach((tip) => (tip.hidden = true)));
