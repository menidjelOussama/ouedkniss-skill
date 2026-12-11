// Ouedkniss listing extractor. Paste the whole file into the browser's javascript tool
// once, on a results page (e.g. /immobilier-location-local/1?regionIds=16&...).
// It defines helpers on window and does nothing else until called.
//
//   await window.okRun('Local', 5)  -> extracts the current page, clicks "next", repeats
//                                      up to 5 pages; returns {done, cur, total}.
//                                      Keep each call ≤ 5 pages: the tool times out at ~45 s.
//   window.okDump(0, 130)           -> returns rows 0..130 as "id~price~surface~commune~seller~img" lines
//                                      (with "TYPE=<label>" lines when the type changes).
//   window.okReset()                -> clears the accumulator (it lives only in this tab).
//
// Sponsored "reel" cards at the top ignore the filters, so they are skipped.

window.okAcc = window.okAcc || {};
window.okOrder = window.okOrder || [];

window.okExtract = async function (type) {
  for (let i = 0; i < 6; i++) { window.scrollTo(0, document.body.scrollHeight); await new Promise(r => setTimeout(r, 600)); }
  const cards = [...document.querySelectorAll('.o-announ-card')].filter(c => !c.className.includes('reel'));
  return cards.map(c => {
    const a = c.querySelector('a[href*="-d"]');
    const href = a && a.getAttribute('href');
    const id = href && (href.match(/-d(\d+)$/) || [])[1];
    const t = c.innerText;
    const price = ((c.querySelector('.price') || {}).innerText || '').replace(/\s+/g, ' ').trim()
      .replace(' مليون', 'M').replace(' دج/م²', '/m2').replace(' دج', '');
    const sup = ((t.match(/([\d ]+)\s*m²/) || [])[1] || '').replace(/\s/g, '');
    const locLine = (t.match(/\n([^\n]+, \d{1,2})\n/) || [])[1] || '';
    let seller = (t.match(/, \d{1,2}\n[^\n]+\n([^\n]+)\n/) || [])[1] || '';
    if (/^(إتصال|رسالة)$/.test(seller)) seller = '';
    let img = [...c.querySelectorAll('img')].map(i => i.src).find(s => /medias/.test(s)) || '';
    img = img.includes('default.png') ? '' : img.replace(/^https:\/\/cdn(\d*)\.ouedkniss\.com\//, '$1|');
    return id && { id, type, line: [id, price, sup, locLine.replace(/,\s*\d+$/, ''), seller.replace(/~/g, '-'), img].join('~') };
  }).filter(Boolean);
};

window.okRun = async function (type, maxPages) {
  let pages = 0;
  while (pages < maxPages) {
    const cur = (location.pathname.match(/\/(\d+)$/) || [])[1];
    (await window.okExtract(type)).forEach(r => {
      if (!window.okAcc[r.id]) window.okOrder.push(r.id);
      window.okAcc[r.id] = r;
    });
    pages++;
    const next = [...document.querySelectorAll('.v-pagination button')].pop();
    if (!next || next.disabled || next.classList.contains('v-btn--disabled'))
      return { done: true, cur, total: window.okOrder.length };
    next.click();
    await new Promise(r => setTimeout(r, 2500));
    if ((location.pathname.match(/\/(\d+)$/) || [])[1] === cur) return { stuck: true, cur, total: window.okOrder.length };
  }
  return { done: false, cur: location.pathname, total: window.okOrder.length };
};

window.okDump = function (from, to) {
  let last = null; const out = [];
  window.okOrder.slice(from, to).forEach(id => {
    const r = window.okAcc[id];
    if (r.type !== last) { out.push('TYPE=' + r.type); last = r.type; }
    out.push(r.line);
  });
  return out.join('\n');
};

window.okReset = function () { window.okAcc = {}; window.okOrder = []; return 'ok'; };
'okRun / okDump ready';
