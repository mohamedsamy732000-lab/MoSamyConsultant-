(() => {
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js');
  if (matchMedia('(display-mode: standalone)').matches || navigator.standalone) return;
  const ios = /iphone|ipad|ipod/i.test(navigator.userAgent);
  let prompt;
  const b = document.createElement('button');
  b.type = 'button';
  b.className = 'sc-install';
  const icon = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path class="sc-arrow" d="M12 3v11m-5-5 5 5 5-5"/><path d="M5 20h14"/></svg>';
  b.innerHTML = icon + '<span>نزّل التطبيق</span>';
  const css = document.createElement('style');
  css.textContent = '.sc-row{flex:0 0 100%;width:100%;display:flex;justify-content:center;padding:6px 12px;box-sizing:border-box;grid-column:1/-1}.sc-install{display:none;align-items:center;gap:8px;padding:9px 22px;border:0;border-radius:12px;background:linear-gradient(135deg,#e0b080,#b87945);color:#10262b;font-family:inherit;font-size:15px;font-weight:700;line-height:1.5;cursor:pointer;animation:sc-pulse 2s infinite}.sc-arrow{animation:sc-drop 1.2s ease-in-out infinite}@keyframes sc-pulse{0%{box-shadow:0 0 0 0 rgba(224,176,128,.7)}70%{box-shadow:0 0 0 10px rgba(224,176,128,0)}100%{box-shadow:0 0 0 0 rgba(224,176,128,0)}}@keyframes sc-drop{50%{transform:translateY(3px)}}@media(prefers-reduced-motion:reduce){.sc-install,.sc-arrow{animation:none}}';
  document.head.appendChild(css);
  const row = document.createElement('div');
  row.className = 'sc-row';
  row.appendChild(b);
  const header = document.querySelector('header');
  if (header) { header.style.flexWrap = 'wrap'; header.style.height = 'auto'; header.appendChild(row); }
  else document.body.prepend(row);
  if (ios) b.style.display = 'inline-flex';
  addEventListener('beforeinstallprompt', e => {
    e.preventDefault();
    prompt = e;
    b.style.display = 'inline-flex';
  });
  addEventListener('appinstalled', () => row.remove());
  b.onclick = async () => {
    if (prompt) { prompt.prompt(); await prompt.userChoice; row.remove(); }
    else if (b.dataset.help) row.remove();
    else { b.dataset.help = 1; b.querySelector('span').textContent = 'دوس زرار المشاركة ثم «إضافة إلى الشاشة الرئيسية»'; }
  };
})();
