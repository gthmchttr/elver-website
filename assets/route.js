// The page of another source or destination, at the same part.
{
  const [from, to] = ["from", "to"].map((id) => document.getElementById(id));
  for (const select of [from, to]) {
    select.addEventListener("change", () => location.assign(`${from.value}-to-${to.value}.html${location.hash}`));
  }
}

// The numbers of a graph at one place, for a pointer, a finger or the keyboard.
for (const graph of document.querySelectorAll(".graph")) {
  const tip = graph.querySelector(".tip");
  const show = (event) => {
    const column = event.target.closest("[data-tip]");
    graph.querySelectorAll(".at").forEach((g) => g.classList.toggle("on", !!column && g.dataset.at === column.dataset.at));
    tip.hidden = !column;
    if (!column) return;
    tip.innerHTML = column.dataset.tip;
    const box = graph.getBoundingClientRect(), place = column.getBoundingClientRect();
    const x = place.left + place.width / 2 - box.left;
    tip.style.left = `${Math.max(0, Math.min(x + 12, box.width - tip.offsetWidth))}px`;
  };
  graph.addEventListener("pointerover", show);
  graph.addEventListener("focusin", show);
  graph.addEventListener("pointerleave", () => (tip.hidden = true));
}
