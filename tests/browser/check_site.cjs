/* Optional offline check of the generated public site with a fresh headless profile. */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");

async function checkCalculator(page) {
  const output = page.locator("output");
  const labels = await output.evaluate(node => ({...node.dataset}));
  const compare = async (label, amount) => {
    const text = await output.textContent();
    assert(text.includes(label), text);
    if (amount) assert(text.split("\n").some(line => line.includes(label) && line.includes(amount)), text);
  };
  await compare(labels.incomplete);
  await page.click("#example-prices");
  await compare(labels.passSaves, "1,000");
  await compare(labels.breakEven, "15,000");
  await page.fill("#fares", "６，０００\n5500");
  await compare(labels.ticketsSave, "3,500");
  await page.fill("#extras", "");
  await compare(labels.incomplete);
  await page.fill("#extras", "0");
  await page.fill("#price", "11500");
  await compare(labels.equal);
  await page.fill("#price", "0");
  await compare(labels.invalid);
  await page.fill("#price", "10000");
  await page.fill("#extras", "12000");
  await compare(labels.ticketsSave, "10,500");
  assert(!(await output.textContent()).includes(labels.breakEven));
  await page.fill("#extras", "0");
  for (const bad of ["-1", "1,00", "1.2", "1e4", "100\n\n200"]) {
    await page.fill("#fares", bad);
    await compare(labels.invalid);
  }
  await page.click("#clear-prices");
  await compare(labels.incomplete);
}

async function main() {
  const root = path.resolve(process.argv[2]);
  const xml = await fs.readFile(path.join(root, "sitemap.xml"), "utf8");
  const browser = await chromium.launch({headless: true, executablePath: process.argv[3]});
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.route(/^https?:/, route => route.abort());
    const urls = await page.evaluate(xml => [...new DOMParser().parseFromString(xml, "application/xml")
      .querySelectorAll("url > loc")].map(node => node.textContent), xml);
    const base = urls[0];
    assert(base.startsWith("https://") && base.endsWith("/"));
    const pages = ["", "check-japan-itinerary.html", "japan-itinerary-map-and-powerpoint.html",
      "hokuriku-six-days.html", "jr-pass-calculator.html", "mount-fuji-visibility.html",
      "japan-restaurant-availability.html"];
    const languages = {en: "", "zh-CN": "zh/", ja: "ja/"};
    const titles = new Set(), descriptions = new Set();
    assert.equal(urls.length, pages.length * Object.keys(languages).length);
    for (const [lang, prefix] of Object.entries(languages)) {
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
        assert.equal(schema["@type"], !file ? "WebPage" : file === "jr-pass-calculator.html" ? "WebApplication" : "Article");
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
        const links = await page.locator("main a").evaluateAll(nodes => nodes.map(node => node.getAttribute("href")));
        for (const target of pages.slice(1)) {
          if (target !== file) assert(links.includes(target), canonical + " missing " + target);
        }
        for (const width of [1280, 390, 320]) {
          await page.setViewportSize({width, height: 844});
          assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), canonical + " " + width);
        }
        if (file === "jr-pass-calculator.html") await checkCalculator(page);
      }
      for (const demo of ["kyoto-nara-demo.html", "kyoto-nara-daily.html"]) {
        await page.goto(pathToFileURL(path.join(root, prefix, "assets", demo)).href);
        assert.match(await page.getAttribute('meta[name="robots"]', "content"), /noindex/);
      }
    }
    assert.deepEqual(errors, []);
    console.log("Checked", urls.length, "pages and all three calculators.");
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
