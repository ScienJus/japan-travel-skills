// Search is local to this language and works from a downloaded copy.
const finder = document.querySelector(".finder");
if (finder.showModal) {
  const openButton = document.querySelector(".find");
  const field = finder.querySelector("input");
  const items = Array.from(finder.querySelectorAll("li"));
  const normalize = value => value.normalize("NFKC").toLowerCase().replace(/[\s-]+/g, "");
  field.addEventListener("input", () => {
    const query = normalize(field.value);
    for (const item of items) {
      item.hidden = !normalize(item.textContent + " " + item.dataset.terms).includes(query);
    }
    finder.querySelector("[role=status]").hidden = items.some(item => !item.hidden);
  });
  field.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.isComposing) finder.querySelector("li:not([hidden]) a")?.click();
  });
  openButton.addEventListener("click", () => finder.showModal());
  finder.addEventListener("click", event => {
    if (event.target.closest("a, button") || event.target === finder) finder.close();
  });
  openButton.hidden = false;
}

const contents = document.querySelector(".article-index");
if (contents) {
  const desktop = matchMedia("(min-width: 901px)");
  contents.open = desktop.matches;
  desktop.addEventListener("change", () => { contents.open = desktop.matches; });
  contents.querySelector("nav").addEventListener("click", event => {
    if (!desktop.matches && event.target.closest("a")) contents.open = false;
  });
}

// Follow the current chapter in the sticky contents list.
const chapters = Array.from(document.querySelectorAll('.article-index a'), link => ({
  link, section: document.getElementById(link.hash.slice(1))
}));
if (chapters.length) {
  let active;
  function updateChapter() {
    // A short final chapter can reach the end of the page before its heading reaches the top.
    const atEnd = Math.ceil(window.scrollY + window.innerHeight) >= document.documentElement.scrollHeight;
    let current;
    for (const chapter of chapters) {
      const {top, height} = chapter.section.getBoundingClientRect();
      if (!height) continue;
      if (top <= 90) current = chapter;
      if (atEnd && top >= 0 && top < window.innerHeight && chapter.link.hash === location.hash) {
        current = chapter;
        break;
      }
    }
    if (current === active) return;
    active?.link.removeAttribute("aria-current");
    current?.link.setAttribute("aria-current", "location");
    active = current;
  }
  window.addEventListener("scroll", updateChapter, {passive: true});
  window.addEventListener("resize", updateChapter);
  window.addEventListener("hashchange", updateChapter);
  updateChapter();
}

const agentChoice = document.querySelector(".agent-choice");
if (agentChoice) {
  const agent = agentChoice.querySelector("select");
  const command = document.querySelector(".terminal code");
  const base = command.textContent;
  function updateCommand() {
    command.textContent = base + (agent.value ? " -a " + agent.value : "");
    const quote = command.closest("blockquote");
    const copy = quote.querySelector("button");
    if (copy) copy.textContent = quote.dataset.copy;
  }
  agent.addEventListener("change", updateCommand);
  updateCommand();
  agentChoice.hidden = false;
}

// Leave the request selectable even when clipboard access is unavailable.
if (navigator.clipboard?.writeText) {
  for (const quote of document.querySelectorAll("blockquote[data-copy]")) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "copy-prompt";
    button.textContent = quote.dataset.copy;
    button.setAttribute("aria-live", "polite");
    button.addEventListener("click", async () => {
      try {
        const prompt = Array.from(quote.querySelectorAll("p"), p => p.innerText.trim()).join("\n\n");
        await navigator.clipboard.writeText(prompt);
        quote.dispatchEvent(new Event("prompt-copied", {bubbles: true}));
        button.textContent = quote.dataset.copied;
        setTimeout(() => { button.textContent = quote.dataset.copy; }, 2200);
      } catch {
        button.remove();
        const range = document.createRange();
        range.selectNodeContents(quote);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
      }
    });
    quote.append(button);
  }
}
