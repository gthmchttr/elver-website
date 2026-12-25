// The source and the destination roll on by themselves until somebody takes over.
{
  const { names, files } = JSON.parse(document.getElementById("routes").textContent);
  const selects = { from: document.getElementById("from"), to: document.getElementById("to") };
  const keys = Object.keys(names);
  const example = document.querySelector(".file code");
  const guide = document.getElementById("guide");
  const button = document.getElementById("pause");
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  let paused = still.matches, resting = false, side = "to";

  // The new word pushes the old one out: up for the source, down for the destination. The line
  // below it follows the width of the word.
  function roll(name) {
    const slot = selects[name].parentNode.querySelector(".slot");
    const old = slot.lastElementChild;
    const word = document.createElement("span");
    word.textContent = names[selects[name].value];
    if (still.matches) return slot.replaceChildren(word);
    const way = name === "from" ? 1 : -1;
    const before = slot.offsetWidth;
    slot.replaceChildren(word);
    const after = slot.offsetWidth;
    old.style.width = 0;
    slot.prepend(old);
    const how = { duration: 520, easing: "cubic-bezier(0.3, 0.9, 0.3, 1)" };
    old.animate([{ transform: "none", opacity: 1 }, { transform: `translateY(${-100 * way}%)`, opacity: 0 }], how).onfinish = () => old.remove();
    word.animate([{ transform: `translateY(${100 * way}%)`, opacity: 0 }, { transform: "none", opacity: 1 }], how);
    slot.animate([{ width: `${before}px` }, { width: `${after}px` }], how);
  }

  function show(name) {
    roll(name);
    const from = selects.from.value, to = selects.to.value;
    example.innerHTML = files[from][to];
    guide.href = `docs/${from}-to-${to}.html`;
    guide.textContent = `${names[from]} to ${names[to]}: focused guide`;
  }

  function set(stop) {
    paused = stop;
    button.textContent = paused ? "Play animation" : "Pause animation";
  }

  setInterval(() => {
    if (paused || resting || document.hidden || scrollY > innerHeight) return;
    side = side === "from" ? "to" : "from";
    const other = selects[side === "from" ? "to" : "from"].value;
    let at = keys.indexOf(selects[side].value);
    do at = (at + 1) % keys.length; while (keys[at] === other);
    selects[side].value = keys[at];
    show(side);
  }, 2600);

  for (const name of ["from", "to"]) {
    selects[name].addEventListener("change", () => { set(true); show(name); });
    selects[name].addEventListener("focus", () => set(true));
  }
  for (const part of document.querySelectorAll(".roll, .file .code")) {
    part.addEventListener("pointerenter", () => (resting = true));
    part.addEventListener("pointerleave", () => (resting = false));
  }
  button.hidden = false;
  button.addEventListener("click", () => set(!paused));
  set(paused);
}
