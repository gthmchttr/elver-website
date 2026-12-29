// The page of another source or destination, at the same part.
{
  const [from, to] = ["from", "to"].map((id) => document.getElementById(id));
  for (const select of [from, to]) {
    select.addEventListener("change", () => location.assign(`${from.value}-to-${to.value}.html${location.hash}`));
  }
}
