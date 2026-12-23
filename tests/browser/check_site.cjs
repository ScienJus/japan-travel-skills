/* Optional offline check of the generated public site with a fresh headless profile. */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");

async function checkPrompts(page) {
  const prompts = page.locator("blockquote[data-copy]");
  assert(await prompts.count());
  for (const quote of await prompts.all()) {
    if (!await quote.isVisible()) await quote.locator("..").locator("summary").click();
    assert(await quote.isVisible());
    const expected = (await quote.locator("p").allInnerTexts()).join("\n\n");
    assert(!/［|\[(date|paste|place|branch|itinerary)|\bdoctor\b/i.test(expected), expected);
    const button = quote.getByRole("button");
    await button.click();
    assert.equal(await page.evaluate(() => window.lastCopy), expected.trim());
    assert.equal(await button.innerText(), await quote.getAttribute("data-copied"));
  }
}

async function checkScenery(page) {
  const remaining = () => page.locator(".directions").evaluate(
    line => parseFloat(getComputedStyle(line).strokeDashoffset));
  const scene = () => page.locator(".landscape .express").evaluate(train => getComputedStyle(train).transform);
  const pin = () => page.locator(".route-map .pin").evaluate(node => getComputedStyle(node).opacity);
  const scroll = ratio => page.evaluate(async ratio => {
    const section = document.getElementById("start");
    scrollBy(0, section.getBoundingClientRect().top - ratio * innerHeight);
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  }, ratio);
  await page.emulateMedia({reducedMotion: "no-preference"});
  const initial = await scene();
  await scroll(1);
  const length = await remaining();
  assert(length > 0);
  assert.equal(await pin(), "0");
  await scroll(.68);
  assert.notEqual(initial, await scene());
  const partial = await remaining();
  assert(partial > 0 && partial < length);
  await scroll(.25);
  assert.equal(await remaining(), 0);
  assert.equal(await pin(), "1");
  await scroll(.68);
  assert.equal(await remaining(), partial);
  await page.emulateMedia({reducedMotion: "reduce"});
  await scroll(1);
  assert.equal(await remaining(), 0);
  assert.equal(await pin(), "1");
  assert.equal(await scene(), initial);
  await page.emulateMedia({reducedMotion: "no-preference"});
  await page.evaluate(() => scrollTo(0, 0));
}

async function checkTripLinks(page, deck) {
  const demos = page.locator("#example");
  assert.equal(await demos.locator("details, iframe, button").count(), 0);
  const links = await demos.locator(".example").evaluateAll(items =>
    items.map(item => Array.from(item.querySelectorAll("a"), a => a.getAttribute("href"))));
  assert.deepEqual(links, [
    ["assets/kyoto-nara-demo.html", "assets/kyoto-nara-daily.html", "kyoto-nara-slides.html", deck],
    ["hokuriku-six-days.html", "jr-pass-calculator.html"]
  ]);
  assert(await demos.locator('a[download][href$=".pptx"]').isVisible());
  assert.equal(await page.getAttribute("#ask-slides a[download]", "href"), deck);
}

async function checkSearch(page) {
  await page.locator(".find").click();
  const input = page.locator(".finder input");
  await input.fill("unmatched-1234");
  assert(await page.locator(".finder [role=status]").isVisible());
  await input.fill("JR Pass");
  assert(await page.locator('.finder a[href="jr-pass-calculator.html"]').isVisible());
  await input.fill("best-practices");
  assert(await page.locator('.finder a[href="best-practices.html"]').isVisible());
  if (await page.getAttribute("html", "lang") === "zh-CN") {
    for (const [term, target] of [["新干线", "index.html#ask-train"], ["回本", "jr-pass-calculator.html"],
      ["祭典", "skills.html#skill-japan-city-guide"], ["富士山天气", "index.html#ask-fuji"]]) {
      await input.fill(term);
      assert(await page.locator('.finder a[href="' + target + '"]').isVisible(), term);
    }
  }
  await input.fill("japan-transit");
  await page.locator('.finder a[href="skills.html#skill-japan-transit"]').click();
  await page.waitForURL(/skills\.html#skill-japan-transit$/);
  assert.equal(await page.locator(":target > a:first-child").innerText(), "japan-transit");
}

async function main() {
  const root = path.resolve(process.argv[2]);
  const xml = await fs.readFile(path.join(root, "sitemap.xml"), "utf8");
  const browser = await chromium.launch({headless: true, executablePath: process.argv[3]});
  try {
    const page = await browser.newPage();
    const errors = [];
    // Exercise copying without touching the developer's clipboard.
    await page.addInitScript(() => {
      Object.defineProperty(navigator, "clipboard", {
        value: {writeText: async text => { window.lastCopy = text; }}
      });
    });
    page.on("pageerror", error => errors.push(error.message));
    await page.route(/^https?:/, route => route.abort());
    const urls = await page.evaluate(xml => [...new DOMParser().parseFromString(xml, "application/xml")
      .querySelectorAll("url > loc")].map(node => node.textContent), xml);
    const base = urls[0];
    assert(base.startsWith("https://") && base.endsWith("/"));
    const visualGuide = "japan-itinerary-map-and-powerpoint.html";
    const primary = ["getting-started.html", "skills.html", visualGuide, "best-practices.html"];
    const guides = ["check-japan-itinerary.html",
      "hokuriku-six-days.html", "jr-pass-calculator.html", "mount-fuji-visibility.html",
      "japan-restaurant-availability.html"];
    const pages = ["", ...primary, "japan-fuji.html", "tabelog.html", ...guides];
    const languages = {en: "", "zh-CN": "zh/", ja: "ja/"};
    const titles = new Set(), descriptions = new Set();
    assert.equal(urls.length, pages.length * Object.keys(languages).length);
    for (const [lang, prefix] of Object.entries(languages)) {
      const deck = (prefix ? "../" : "") + "assets/kyoto-nara/kyoto-nara.pptx";
      let installMessage;
      for (const file of pages) {
        const canonical = base + prefix + file;
        assert(urls.includes(canonical), canonical);
        await page.goto(pathToFileURL(path.join(root, prefix, file || "index.html")).href);
        assert.equal(await page.getAttribute("html", "lang"), lang);
        assert.equal(await page.locator("h1").count(), 1);
        assert.equal(await page.locator('meta[name="robots"][content*="noindex"]').count(), 0);
        assert.equal(await page.getAttribute('link[rel="canonical"]', "href"), canonical);
        for (const [locale, other] of Object.entries({...languages, "x-default": ""})) {
          assert.equal(await page.getAttribute(`link[hreflang="${locale}"]`, "href"), base + other + file);
        }
        const title = await page.title(), description = await page.getAttribute('meta[name="description"]', "content");
        const schema = JSON.parse(await page.textContent('script[type="application/ld+json"]'));
        assert.equal(schema["@context"], "https://schema.org");
        assert.equal(schema["@type"], !file ? "WebPage" : "Article");
        assert.equal(schema.url, canonical);
        assert.equal(schema.description, description);
        assert.equal(schema.inLanguage, lang);
        assert.equal(schema.name, file ? await page.textContent("h1") : title);
        assert.equal(await page.getAttribute('meta[property="og:url"]', "content"), canonical);
        assert.equal(await page.getAttribute('meta[property="og:title"]', "content"), title);
        assert.equal(await page.getAttribute('meta[property="og:image"]', "content"), base + "assets/nara-park.jpg");
        assert(await page.getAttribute('meta[property="og:image:alt"]', "content"));
        assert(title && !titles.has(title), title);
        assert(description && !descriptions.has(description), description);
        titles.add(title);
        descriptions.add(description);
        assert.equal(await page.locator("script[src*=calculator], .calculator").count(), 0);
        const topics = await page.locator(".topics a").evaluateAll(nodes =>
          nodes.map(node => node.getAttribute("href")));
        assert.deepEqual(topics, [file ? "index.html" : "#top", ...primary]);
        const current = page.locator(".topics a[aria-current]");
        assert.equal(await current.getAttribute("href"), !file ? "#top" : primary.includes(file) ? file :
          guides.includes(file) ? "best-practices.html" : "skills.html");
        if (primary.includes(file)) {
          assert(await page.locator(".primary-guide .article-head h1 + p").isVisible());
        }
        if (file === visualGuide) {
          assert.equal(await page.locator(".visuals .request").count(), 4);
          assert.equal(await page.locator("#demo a").count(), 4);
          assert.equal(await page.getAttribute("#demo a[download]", "href"), deck);
          assert(await page.locator('#demo a[href="kyoto-nara-slides.html"]').isVisible());
        }
        if (file === "getting-started.html") {
          const install = page.locator(".intro > h2:first-child + blockquote[data-copy]");
          assert(await install.isVisible());
          assert.equal(await install.locator("p").count(), 1);
          installMessage = await install.locator("p").innerText();
          const [message, url, ...extra] = installMessage.split("\n");
          assert(message.includes("Japan Travel Skills"));
          assert.equal(url, "https://raw.githubusercontent.com/ScienJus/japan-travel-skills/main/docs/installation.md");
          assert.equal(extra.length, 0);
          assert.equal(await page.locator(".intro a[href*='installation.md'], .intro blockquote a").count(), 0);
          const agent = page.locator(".agent-choice select");
          const baseCommand = "npx skills add ScienJus/japan-travel-skills";
          assert.equal(await page.locator(".terminal code").innerText(), baseCommand);
          for (const slug of ["openclaw", "hermes-agent", "cursor", "gemini-cli", "github-copilot", "opencode", "trae-cn", ""]) {
            await agent.selectOption(slug);
            await page.locator(".terminal button").click();
            assert.equal(await page.evaluate(() => window.lastCopy), baseCommand + (slug ? " -a " + slug : ""));
          }
        }
        if ([visualGuide, "check-japan-itinerary.html", "japan-fuji.html", "mount-fuji-visibility.html",
          "tabelog.html", "japan-restaurant-availability.html"].includes(file)) {
          const help = page.locator(".setup-help");
          assert.equal(await help.count(), 1);
          assert(await page.locator(".prose .request").first().evaluate(el =>
            el.nextElementSibling.matches("details.setup-help:not([open])")));
          assert.equal(await help.locator("a").getAttribute("href"), "getting-started.html");
          await help.locator("summary").click();
          assert.equal(await help.locator(".install-prompt p").innerText(), installMessage);
        }
        if (file === "best-practices.html") {
          for (const guide of [...guides, visualGuide]) assert(await page.locator('.prose a[href="' + guide + '"]').count(), guide);
          assert.equal(await page.locator(".prose h2").count(), await page.locator(".prose .request").count());
        }
        const links = await page.locator("main a, .topbar a").evaluateAll(nodes => nodes.map(node => node.getAttribute("href")));
        if (!file) {
          for (const target of pages.slice(1)) assert(links.includes(target), canonical + " missing " + target);
        } else {
          assert(links.includes("skills.html"), canonical);
          assert(links.includes("getting-started.html"), canonical);
          assert(!await page.locator('.related a[href="' + file + '"]').count());
        }
        if (file === "skills.html") {
          assert.equal(await page.getAttribute("#skill-japan-travel-visuals > a", "href"), visualGuide);
          const entries = await page.locator(".prose li > a:first-child").allTextContents();
          assert(await page.locator(".catalog li").evaluateAll(items =>
            items.every(item => item.querySelectorAll("blockquote[data-copy]").length === 1)));
          const skills = await fs.readdir(path.resolve(__dirname, "../../skills"), {withFileTypes: true});
          assert.deepEqual(entries.sort(), skills.filter(s => s.isDirectory() && !s.name.startsWith("."))
            .map(s => s.name).sort());
        }
        assert(await page.locator("td").evaluateAll(cells =>
          cells.every(cell => cell.dataset.label && cell.children.length === 1)));
        for (const width of [1280, 980, 830, 768, 581, 390, 320]) {
          await page.setViewportSize({width, height: 844});
          assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), canonical + " " + width);
          assert(await page.locator(".topics a").evaluateAll(items =>
            items.every(link => link.offsetTop === items[0].offsetTop)), canonical + " wrapped navigation at " + width);
          if (!file) {
            const [single, combined, outputs, demos] = await page.locator(".uses > section, .journey").evaluateAll(
              sections => sections.map(section => section.getBoundingClientRect().toJSON()));
            assert(single.bottom < combined.top && combined.bottom < outputs.top && outputs.bottom < demos.top,
              "Each use and the sample trips should occupy separate rows at " + width);
            if (width <= 900) {
              const [title, illustration, lead] = await page.locator("#visual-title, .showcase, #visuals .lead")
                .evaluateAll(items => items.map(item => item.getBoundingClientRect().toJSON()));
              assert(title.bottom <= illustration.top && illustration.bottom <= lead.top,
                "The map illustration should fit between the title and text at " + width);
            }
          }
        }
        if (!file) {
          assert.equal(await page.locator(".uses section:first-child blockquote").count(), 5);
          assert.equal(await page.locator("#start blockquote").count(), 3);
          assert.equal(await page.locator("#visuals blockquote").count(), 3);
          for (const task of ["map", "daily", "slides"]) {
            assert(await page.locator("#visuals #ask-" + task + " summary").isVisible());
          }
          assert(await page.locator('#visuals a[href="' + visualGuide + '"]').isVisible());
          assert(await page.locator(".uses summary").evaluateAll(items =>
            items.every(item => item.querySelector("svg use")?.getBBox().width > 0)),
            "Each example question needs a matching drawing");
          await checkScenery(page);
          await checkPrompts(page);
          for (let attempt = 0; attempt < 2; attempt++) {
            await page.locator("#ask-train summary").click();
            await page.locator(".find").click();
            await page.locator('.finder a[href="index.html#ask-train"]').click();
            await page.locator("#ask-train[open]").waitFor({timeout: 2500});
          }
          await checkTripLinks(page, deck);
          await checkSearch(page);
        } else {
          const contents = page.locator(".article-index");
          await page.locator(".article-index:not([open])").waitFor({timeout: 2500});
          await contents.locator("summary").click();
          await contents.locator("a").first().click();
          assert.equal(new URL(page.url()).hash, "#section-1");
          assert(!await contents.evaluate(el => el.open));
        }
        if (file && file !== "hokuriku-six-days.html") {
          await checkPrompts(page);
        }
      }
      await page.goto(pathToFileURL(path.join(root, prefix, "kyoto-nara-slides.html")).href);
      assert.equal(await page.getAttribute("html", "lang"), lang);
      assert.equal(await page.locator("figure").count(), 9);
      assert.equal(await page.getAttribute("a[download]", "href"), deck);
      assert.equal(await page.getAttribute('header a:first-child', 'href'), visualGuide);
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      for (const image of await page.locator("figure img").all()) {
        await image.scrollIntoViewIfNeeded();
        await image.evaluate(node => node.decode());
        assert(await image.evaluate(node => node.naturalWidth === 1440 && node.alt && node.closest("a").href === node.src));
      }
      const [download] = await Promise.all([page.waitForEvent("download"), page.locator("a[download]").click()]);
      assert.equal(download.suggestedFilename(), "kyoto-nara.pptx");
      assert((await fs.readFile(await download.path())).equals(await fs.readFile(path.join(root, prefix, deck))));
      for (const demo of ["kyoto-nara-demo.html", "kyoto-nara-daily.html"]) {
        await page.goto(pathToFileURL(path.join(root, prefix, "assets", demo)).href);
        assert.match(await page.getAttribute('meta[name="robots"]', "content"), /noindex/);
      }
    }
    assert.deepEqual(errors, []);
    console.log("Checked", urls.length, "pages, skill directories and copyable requests.");
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
