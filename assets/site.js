function copyButtons(root) {
  if (!navigator.clipboard) return;
  root.querySelectorAll(".code:has(figcaption)").forEach((figure) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Copy";
    button.setAttribute("aria-live", "polite");
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(figure.querySelector("code").textContent + "\n");
        button.textContent = "Copied";
      } catch {
        button.textContent = "Not copied";
      }
      setTimeout(() => (button.textContent = "Copy"), 1600);
    });
    figure.append(button);
  });
}
copyButtons(document);

// The menu shows the page you are on, however long it is.
const here = document.querySelector(".menu.wide [aria-current]");
if (here) here.closest("nav").scrollTop = here.offsetTop - 300;

// A page opened straight from disk loads its font too late to be used on its own.
if (location.protocol === "file:") {
  const script = document.querySelector('script[src$="site.js"]');
  const url = new URL("recursive.woff2", script.src);
  new FontFace("Recursive", `url("${url}")`, { weight: "400 700" })
    .load()
    .then((font) => document.fonts.add(font), () => {});
}
