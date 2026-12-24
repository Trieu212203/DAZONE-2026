// node r2/render.js shot <trang.html> <anh.png> | pdf <slide.html> <slide.pdf>
// | layout <slide.html> <layout.json>   (cần Playwright)
const { chromium } = require('playwright');
const { pathToFileURL } = require('url');
const fs = require('fs');
const [mode, src, out] = process.argv.slice(2);

// Đọc vị trí và kiểu chữ của mọi thành phần, để pptx.py dựng lại bằng hình và chữ sửa được.
function layout() {
  const hex = c => { const m = c.match(/[\d.]+/g).map(Number); return m[3] === 0 ? null : m.slice(0, 3).map(v => v.toString(16).padStart(2, '0')).join(''); };
  return [...document.querySelectorAll('section')].map(sec => {
    const o = sec.getBoundingClientRect(), items = [];
    const box = e => { const r = e.getBoundingClientRect(); return [r.left - o.left, r.top - o.top, r.width, r.height]; };
    const runs = e => {
      const out = [];
      for (const n of e.childNodes) {
        const s = getComputedStyle(n.nodeType === 3 ? e : n);
        if (n.nodeName === 'BR') out.push({ br: true });
        else { const text = n.textContent.replace(/\s+/g, ' '); if (text) out.push({ text, bold: +s.fontWeight >= 600, color: hex(s.color) }); }
      }
      return out;
    };
    const text = e => {
      const s = getComputedStyle(e), r = document.createRange(); r.selectNodeContents(e);
      const lines = new Set([...r.getClientRects()].map(q => Math.round(q.top / 8))).size;
      return { runs: runs(e), size: parseFloat(s.fontSize), align: s.textAlign, line: parseFloat(s.lineHeight) / parseFloat(s.fontSize), lines };
    };
    (function walk(e) {
      for (const c of e.children) {
        const tag = c.tagName, s = getComputedStyle(c);
        if (tag === 'ASIDE') continue;
        if (tag === 'IMG') items.push({ kind: 'image', box: box(c), src: c.getAttribute('src'), alt: c.alt });
        else if (tag === 'svg') for (const g of c.children) {
          if (g.tagName === 'circle') items.push({ kind: 'dot', box: box(g), fill: g.getAttribute('fill').slice(1) });
          else { const b = box(g); items.push({ kind: 'rect', box: [b[0], b[1], b[2], 2], fill: g.getAttribute('stroke').slice(1) }); }
        }
        else if (tag === 'TABLE') items.push({ kind: 'table', box: box(c), rows: [...c.rows].map(r => ({ h: box(r)[3], head: r.cells[0].tagName === 'TH',
          cells: [...r.cells].map(d => ({ ...text(d), w: box(d)[2], fill: hex(getComputedStyle(d).backgroundColor), rule: hex(getComputedStyle(d).borderBottomColor), pad: parseFloat(getComputedStyle(d).paddingLeft) })) })) });
        else if (/^(H1|H2|H3|P)$/.test(tag)) items.push({ kind: 'text', box: box(c), ...text(c), title: /^H[12]$/.test(tag) });
        else {
          const fill = hex(s.backgroundColor);
          if (fill) items.push({ kind: parseFloat(s.borderRadius) > 8 ? 'dot' : 'rect', box: box(c), fill });
          walk(c);
        }
      }
    })(sec);
    return { id: sec.id, bg: hex(getComputedStyle(sec).backgroundColor), notes: sec.querySelector('aside').textContent, items };
  });
}

(async () => {
  const browser = await chromium.launch();
  const shot = mode === 'shot';
  const page = await browser.newPage(shot
    ? { viewport: { width: 1320, height: 750 }, deviceScaleFactor: 2 }
    : { viewport: { width: 1920, height: 1080 } });
  await page.goto(pathToFileURL(src).href);
  await page.evaluate(() => document.fonts.ready);
  if (shot) await page.screenshot({ path: out });
  else if (mode === 'layout') fs.writeFileSync(out, JSON.stringify(await page.evaluate(layout)));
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
