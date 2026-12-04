// kit.html을 A4 PDF와 미리보기 그림으로 만듭니다.
// 사용: node src/render.js
const path = require('path');
const { chromium } = require('playwright');

(async () => {
  const root = path.resolve(__dirname, '..');
  const html = 'file://' + path.join(__dirname, 'kit.html');
  const pdfOut = path.join(root, 'materials', '붕어빵가게_꾸미기도안_15명.pdf');
  const previewDir = process.env.PREVIEW_DIR || path.join(root, 'materials', 'preview');

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 1700 }, deviceScaleFactor: 1 });
  await page.goto(html, { waitUntil: 'networkidle' });
  await page.evaluate(() => document.fonts.ready);

  await page.pdf({ path: pdfOut, preferCSSPageSize: true, printBackground: true });
  console.log('PDF:', pdfOut);

  if (process.env.PREVIEW !== '0') {
    require('fs').mkdirSync(previewDir, { recursive: true });
    const pages = await page.$$('section.page');
    for (let i = 0; i < pages.length; i++) {
      const f = path.join(previewDir, `p${String(i + 1).padStart(2, '0')}.png`);
      await pages[i].screenshot({ path: f });
    }
    console.log('미리보기:', pages.length, '장 →', previewDir);
  }
  await browser.close();
})();
