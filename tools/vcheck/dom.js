// vcheck.py の補助: 画面を Playwright の Chromium で開き、見えている文字を位置つきの文字列で返す。
// 使い方: node dom.js <URL か HTML のパス> <aria|text|shot> [幅] [高さ] [shot の出力先] [full]
// aria: アクセシビリティの木(役割と名前)。UI のボタンや見出しの確認に向く。
// text: 見えている文字の塊ごとに「x y 幅 高さ 文字」の1行。スライドなど、位置が意味を持つ画面に向く。
// shot: 画面を PNG に撮る。full を付けると、ページ全体を撮る。撮った後、text と同じ文字も出す。
// Playwright は環境に入っているものを使う(NODE_PATH か、グローバルの node_modules)。
const path = require('path');
let chromium;
try { ({ chromium } = require('playwright')); } catch (e) {
  const { execSync } = require('child_process');
  const root = execSync('npm root -g').toString().trim();
  ({ chromium } = require(path.join(root, 'playwright')));
}

const [target, mode = 'text', W = '1280', H = '720', OUT, FULL] = process.argv.slice(2);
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
  // 入力欄の値と、画像の代わりの文字(alt)も読む。文字の節には出ないため
  document.querySelectorAll('input:not([type=hidden]), textarea, select, img[alt]').forEach((el) => {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return;
    let v = el.tagName === 'IMG' ? el.alt : el.tagName === 'SELECT' ? (el.selectedOptions[0] || {}).text : el.value;
    if (el.type === 'checkbox' || el.type === 'radio') v = el.checked ? '[x]' : '[ ]';
    if (el.type === 'password') v = '***';
    if (!v || !String(v).trim()) return;
    out.push([Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height), `[${el.tagName.toLowerCase()}] ` + String(v).trim()]);
  });
  out.sort((a, b) => a[1] - b[1] || a[0] - b[0]);
  return out;
};

(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: +W, height: +H } });
    await page.goto(url, { waitUntil: 'load' });
    if (mode === 'shot') {
      if (!OUT) throw new Error('shot には出力先が要る');
      await page.screenshot({ path: OUT, fullPage: FULL === 'full' });
      const rows = await page.evaluate(TEXT);
      process.stdout.write(rows.map((r) => r.join(' ')).join('\n') + '\n');
    } else if (mode === 'aria') {
      process.stdout.write(await page.locator('body').ariaSnapshot() + '\n');
    } else {
      const rows = await page.evaluate(TEXT);
      process.stdout.write(rows.map((r) => r.join(' ')).join('\n') + '\n');
    }
  } finally { await browser.close(); }
})().catch((e) => { console.error(String(e)); process.exit(1); });
