'use strict';
const $ = id => document.getElementById(id);
let gridCols = 4, gridRows = 2;
const value = id => $(id).value.trim();
const quotePS = text => "'" + String(text).replace(/'/g, "''") + "'";
const isAbsolute = path => /^(?:[a-zA-Z]:[\\/]|\\\\|\/)/.test(path);

function createGrid(id, cols, rows, initial) {
  const container = $(id);
  const old = Array.from(container.querySelectorAll('input')).map(x => x.value);
  const oldCols = Number(container.dataset.cols || 0);
  container.replaceChildren();
  container.style.gridTemplateColumns = `repeat(${cols}, 90px)`;
  container.dataset.cols = cols;
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    const input = document.createElement('input');
    input.value = oldCols && c < oldCols && r * oldCols + c < old.length
      ? old[r * oldCols + c] : (initial ? String(1 + 2 * (r * cols + c)) : 'null');
    input.setAttribute('aria-label', `${id === 'frontGrid' ? 'Front' : 'Back'} hàng ${r + 1}, cột ${c + 1}`);
    input.addEventListener('input', update);
    container.append(input);
  }
}

function matrix(id) {
  const flat = Array.from($(id).querySelectorAll('input')).map(x => x.value.trim());
  return Array.from({length: gridRows}, (_, r) => flat.slice(r * gridCols, (r + 1) * gridCols));
}
function parseCell(s) {
  if (s.toLowerCase() === 'null') return null;
  const m = /^(\d+)(?:\*|@(-?90|-?180|-?270))?$/.exec(s);
  if (!m || !Number.isSafeInteger(Number(m[1])) || Number(m[1]) < 1) throw Error(`Ô không hợp lệ: ${s || '(trống)'}. Dùng số trang dương hoặc null.`);
  return {number: Number(m[1]), angle: s.includes('*') ? 180 : ((Number(m[2] || 0) % 360) + 360) % 360};
}
function backCell(s) {
  const page = parseCell(s);
  if (!page) return 'null';
  const angle = (page.angle + (value('backRotation') === 'rotate180' ? 180 : 0)) % 360;
  return String(page.number + 1) + (angle ? '@' + angle : '');
}
function drawPreview(id, data) {
  const el = $(id); el.replaceChildren(); el.style.gridTemplateColumns = `repeat(${gridCols}, minmax(48px, 1fr))`;
  data.flat().forEach(s => { const cell = document.createElement('span'); cell.textContent = s || '—'; el.append(cell); });
}
function makeMatrix(data) { return data.map(row => row.join(',')).join(';'); }
function update() {
  const problems = [];
  const front = matrix('frontGrid');
  let back = Array.from({length:gridRows}, () => Array(gridCols).fill('—'));
  const numeric = {};
  for (const id of ['sheetW','sheetH','pageW','pageH','cols','rows','gapX','gapY','bleed']) {
    const str = value(id), n = Number(str);
    if (!str || !Number.isFinite(n) || (['gapX','gapY','bleed'].includes(id) ? n < 0 : n <= 0)) problems.push(`Thông số ${id} không hợp lệ.`);
    numeric[id] = n;
  }
  if (!Number.isInteger(numeric.cols) || !Number.isInteger(numeric.rows) || numeric.cols > 20 || numeric.rows > 20) problems.push('Số cột và hàng phải là số nguyên từ 1 đến 20.');
  if (numeric.cols !== gridCols || numeric.rows !== gridRows) problems.push('Bấm “Tạo lại lưới” để áp dụng số cột và hàng mới.');
  if (!isAbsolute(value('scriptPath'))) problems.push('Nhập đường dẫn đầy đủ tới scripts/impose.py.');
  if (!isAbsolute(value('inputDir'))) problems.push('Nhập đường dẫn đầy đủ tới thư mục PDF nguồn.');
  if (!isAbsolute(value('output'))) problems.push('Nhập đường dẫn đầy đủ tới thư mục kết quả.');
  if (value('sourceMode') === 'multi' && !isAbsolute(value('source'))) problems.push('Nhập đường dẫn đầy đủ tới PDF nhiều trang.');
  try {
    front.flat().forEach(parseCell);
    if (value('backMode') === 'auto') back = front.map(row => row.map(backCell).reverse());
    if (value('backMode') === 'manual') { back = matrix('backGrid'); back.flat().forEach(parseCell); }
  } catch (e) { problems.push(e.message); }
  const width = numeric.cols * numeric.pageW + (numeric.cols - 1) * numeric.gapX;
  const height = numeric.rows * numeric.pageH + (numeric.rows - 1) * numeric.gapY;
  $('gridInfo').textContent = `Lưới: ${width} × ${height} mm · tính theo kích thước ô đã khai báo.`;
  if (width + 2 * numeric.bleed > numeric.sheetW + 1e-9 || height + 2 * numeric.bleed > numeric.sheetH + 1e-9) problems.push('Lưới và bleed ngoài cùng vượt khổ tờ in.');
  drawPreview('frontPreview', front); drawPreview('backPreview', back);
  $('manualWrap').hidden = value('backMode') !== 'manual';
  $('backRotation').disabled = value('backMode') !== 'auto';
  $('sourceLabel').hidden = value('sourceMode') !== 'multi';
  $('errors').textContent = problems.join('\n');
  $('copyStatus').textContent = '';
  if (problems.length) { $('command').value = ''; $('copy').disabled = true; return; }
  const args = ['python','-B',value('scriptPath'),'--standalone','--sheet',`${value('sheetW')}x${value('sheetH')}`,'--grid',`${gridCols}x${gridRows}`,'--page',`${value('pageW')}x${value('pageH')}`,'--gap-x',value('gapX'),'--gap-y',value('gapY'),'--bleed',value('bleed'),$('trim').checked ? '--trim' : '--no-trim','--input',value('inputDir'),'--output',value('output'),'--front',makeMatrix(front)];
  if (value('sourceMode') === 'multi') args.push('--source-pdf',value('source'));
  if (value('backMode') === 'auto') args.push('--auto-back','left-right','--back-rotation',value('backRotation'));
  if (value('backMode') === 'manual') args.push('--back',makeMatrix(back));
  if (value('backMode') === 'front') args.push('--side','front');
  if (value('sheetRotation') !== '0') args.push('--sheet-rotation',value('sheetRotation'));
  if ($('accept').checked) args.push('--accept-layout-warnings');
  if ($('dry').checked) args.push('--dry-run');
  $('command').value = args.map((arg, i) => i < 2 ? arg : quotePS(arg)).join(' ');
  $('copy').disabled = false;
}
function resizeGrid() {
  const cols = Number(value('cols')), rows = Number(value('rows'));
  if (!Number.isInteger(cols) || !Number.isInteger(rows) || cols < 1 || rows < 1 || cols > 20 || rows > 20) { update(); return; }
  createGrid('frontGrid', cols, rows, false); createGrid('backGrid', cols, rows, false);
  gridCols = cols; gridRows = rows; update();
}
$('resize').addEventListener('click', resizeGrid);
document.querySelectorAll('input:not(#frontGrid input):not(#backGrid input), select').forEach(el => el.addEventListener('input', update));
$('copy').addEventListener('click', async () => {
  try { await navigator.clipboard.writeText($('command').value); $('copyStatus').textContent = 'Đã sao chép'; }
  catch { $('command').focus(); $('command').select(); $('copyStatus').textContent = 'Nhấn Ctrl+C để sao chép'; }
});
createGrid('frontGrid', gridCols, gridRows, true); createGrid('backGrid', gridCols, gridRows, false); update();
