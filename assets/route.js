// The page of another source or destination, at the same part. Where a link stands below, it leads there.
{
  const [from, to, go] = ["from", "to", "go"].map((id) => document.getElementById(id));
  const show = () => {
    const page = `${from.value}-to-${to.value}.html`;
    if (!go) return location.assign(page + location.hash);
    go.href = page;
    go.lastElementChild.textContent = [from, to].map((s) => s.selectedOptions[0].text).join(" to ");
  };
  for (const select of [from, to]) select.addEventListener("change", show);
  if (go) show();
}
