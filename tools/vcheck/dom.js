// vcheck.py の補助: 画面を Playwright の Chromium で開き、見えている文字を位置つきの文字列で返す。
// 使い方: node dom.js <URL か HTML のパス> <aria|text> [幅] [高さ]
// aria: アクセシビリティの木(役割と名前)。UI のボタンや見出しの確認に向く。
// text: 見えている文字の塊ごとに「x y 幅 高さ 文字」の1行。スライドなど、位置が意味を持つ画面に向く。
// Playwright は環境に入っているものを使う(NODE_PATH か、グローバルの node_modules)。
const path = require('path');
let chromium;
try { ({ chromium } = require('playwright')); } catch (e) {
  const { execSync } = require('child_process');
  const root = execSync('npm root -g').toString().trim();
  ({ chromium } = require(path.join(root, 'playwright')));
}

const [target, mode = 'text', W = '1280', H = '720'] = process.argv.slice(2);
if (!target) { console.error('usage: node dom.js <url|file> <aria|text> [w] [h]'); process.exit(2); }
const url = /^[a-z]+:\/\//i.test(target) ? target : 'file://' + path.resolve(target);

const TEXT = () => {
  const out = [];
  const seen = new Set();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const el = walker.currentNode.parentElement;
    if (!el || seen.has(el) || !walker.currentNode.textContent.trim()) continue;
    seen.add(el);
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none' || parseFloat(cs.opacity) === 0) continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    // 子要素の文字を除いた、この要素自身の文字
    const own = Array.from(el.childNodes).filter((n) => n.nodeType === 3).map((n) => n.textContent).join('').replace(/\s+/g, ' ').trim();
    if (!own) continue;
    out.push([Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height), own]);
  }
  out.sort((a, b) => a[1] - b[1] || a[0] - b[0]);
  return out;
};

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: +W, height: +H } });
    await page.goto(url, { waitUntil: 'load' });
    if (mode === 'aria') {
      process.stdout.write(await page.locator('body').ariaSnapshot() + '\n');
    } else {
      const rows = await page.evaluate(TEXT);
      process.stdout.write(rows.map((r) => r.join(' ')).join('\n') + '\n');
    }
  } finally { await browser.close(); }
})().catch((e) => { console.error(String(e)); process.exit(1); });
