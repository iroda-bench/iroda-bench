// Renders the 1200 × 630 share images into ../dist and the design specimens
// into docs/design. Run from the repository root: node site/og/render.js
// Both pages load their fonts from Google Fonts, so this needs network access.
const { chromium } = require("playwright");
const path = require("node:path");
const { pathToFileURL } = require("node:url");

const root = path.join(__dirname, "..", "..");
const jobs = [
  { page: path.join(__dirname, "card.html"), size: [1200, 630], scale: 1, out: (lang) => path.join(root, "site", "dist", `og-${lang}.png`) },
  { page: path.join(root, "docs", "design", "specimen.html"), size: [1120, 600], scale: 2, out: (lang) => path.join(root, "docs", "design", `specimen.${lang}.png`) },
];

(async () => {
  const browser = await chromium.launch();
  for (const { page: file, size: [width, height], scale, out } of jobs) {
    const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: scale });
    for (const lang of ["hu", "en"]) {
      await page.goto(`${pathToFileURL(file).href}?lang=${lang}`, { waitUntil: "networkidle" });
      await page.evaluate(() => document.fonts.ready);
      await page.screenshot({ path: out(lang) });
    }
    await page.close();
  }
  await browser.close();
})();
