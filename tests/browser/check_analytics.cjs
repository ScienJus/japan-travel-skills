/* Run against a GA4-enabled build. Serve local files and stub all other traffic. */
"use strict";
const assert = require("node:assert/strict");
const path = require("node:path");
const {chromium} = require("playwright");

async function main() {
  const root = path.resolve(process.argv[2]);
  const base = "https://www.scienjus.com/japan-travel-skills/";
  const browser = await chromium.launch({executablePath: process.argv[3]});
  try {
    const page = await browser.newPage({viewport: {width: 360, height: 780}});
    const requests = [], errors = [];
    page.on("pageerror", e => errors.push(e.message));
    await page.route("**/*", async route => {
      const url = route.request().url();
      if (url.startsWith(base)) {
        const file = new URL(url).pathname.slice(new URL(base).pathname.length);
        return route.fulfill({path: path.join(root, !file || file.endsWith("/") ? file + "index.html" : file)});
      }
      requests.push(url);
      await route.fulfill({contentType: "application/javascript", body: ""});
    });
    await page.addInitScript(() => {
      Object.defineProperty(navigator, "clipboard", {value: {writeText: async () => {
        if (window.failCopy) throw Error("No clipboard");
      }}});
    });
    const events = () => page.evaluate(() => (window.dataLayer || [])
      .filter(args => args[0] === "event").map(args => args[1]));
    const visit = base + "zh/getting-started.html";
    await page.goto(visit + "#install");
    await page.locator('#stats [value="no"]').click();
    await page.locator(".terminal button").click();
    assert.deepEqual(requests, []);
    assert.deepEqual(await events(), []);
    await page.locator("#stats-settings").click();
    await page.locator('#stats [value="yes"]').click();
    await page.waitForFunction(() => window.dataLayer?.length);
    await page.locator(".terminal button").click();
    await page.locator(".install-prompt button").click();
    await page.evaluate(() => { window.failCopy = true; });
    await page.locator(".install-prompt button").click();
    assert.deepEqual(await events(), ["copy_install_command", "copy_install_prompt"]);
    assert.equal(requests.length, 1);
    assert.match(requests[0], /^https:\/\/www\.googletagmanager\.com\/gtm\.js\?id=GTM-[A-Z0-9]+$/);
    assert.equal(await page.evaluate(() => window.dataLayer.find(args => args[0] === "set")[1].page_location), visit);
    assert(!await page.evaluate(() => JSON.stringify(window.dataLayer).includes("private-text")));
    await page.goto(visit + "?q=private-text");
    assert.equal(requests.length, 1);
    assert.equal(await page.evaluate(() => window.dataLayer), undefined);
    await page.goto(base + "ja/tabelog.html");
    await page.locator(".prose .request button").first().click();
    await page.locator(".setup-help summary").click();
    await page.locator(".setup-help .install-prompt button").click();
    assert.deepEqual(await events(), ["copy_prompt", "copy_install_prompt"]);
    await page.goto(base + "ja/");
    await page.evaluate(() => {
      document.addEventListener("click", e => e.preventDefault());
      for (const link of document.querySelectorAll("#example a")) link.click();
    });
    assert.deepEqual(await events(), ["open_map", "open_daily_plan", "preview_slides", "download_slides"]);
    await page.locator("#stats-settings").click();
    await Promise.all([page.waitForEvent("load"), page.locator('#stats [value="no"]').click()]);
    await page.goto(base);
    assert.deepEqual(await events(), []);
    assert.equal(requests.length, 3);
    assert.deepEqual(errors, []);
    console.log("Checked consent, revocation, copy outcomes, demo clicks and canonical URLs.");
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
