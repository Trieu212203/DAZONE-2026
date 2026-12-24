// node r2/render.js shot <trang.html> <anh.png> | pdf <slide.html> <slide.pdf>   (cần Playwright)
const { chromium } = require('playwright');
const { pathToFileURL } = require('url');
const [mode, src, out] = process.argv.slice(2);

(async () => {
  const browser = await chromium.launch();
  const shot = mode === 'shot';
  const page = await browser.newPage(shot
    ? { viewport: { width: 1320, height: 815 }, deviceScaleFactor: 2 }
    : { viewport: { width: 1920, height: 1080 } });
  await page.goto(pathToFileURL(src).href);
  await page.evaluate(() => document.fonts.ready);
  if (shot) await page.screenshot({ path: out });
  else {
    // Dừng nếu có nội dung tràn khỏi slide hoặc đè lên chân trang.
    const bad = await page.evaluate(() => [...document.querySelectorAll('section')].flatMap(s => {
      const top = s.getBoundingClientRect().top, foot = s.querySelector('.foot');
      const max = foot ? foot.getBoundingClientRect().top - top - 8 : 960;
      return [...s.querySelectorAll('*')].filter(e => e !== foot && !e.closest('aside') && !e.closest('.stripe'))
        .filter(e => { const q = e.getBoundingClientRect(); return q.bottom - top > max || q.right > 1800; })
        .slice(0, 1).map(e => `${s.id}: ${e.tagName} ${e.className} đáy ${Math.round(e.getBoundingClientRect().bottom - top)}/${Math.round(max)}`);
    }));
    if (!await page.evaluate(() => [...document.fonts].some(f => f.status === 'loaded')))
      console.error('Cảnh báo: chưa tải được font Be Vietnam Pro, PDF dùng font thay thế.');
    await page.pdf({ path: out, width: '1920px', height: '1080px', printBackground: true });
    if (bad.length) { console.error('Slide bị tràn:\n' + bad.join('\n')); process.exitCode = 1; }
  }
  await browser.close();
})();
