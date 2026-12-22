(() => {
  if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js');
  if (matchMedia('(display-mode: standalone)').matches || navigator.standalone) return;
  const ios = /iphone|ipad|ipod/i.test(navigator.userAgent);
  let prompt;
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = 'نزّل التطبيق';
  b.style.cssText = 'position:fixed;left:50%;transform:translateX(-50%);bottom:calc(16px + env(safe-area-inset-bottom,0px));z-index:9999;padding:12px 22px;border:1px solid #c08a5a;border-radius:999px;background:#10262b;color:#fff;font:600 15px/1.5 inherit;font-family:inherit;max-width:60vw;display:none';
  document.body.appendChild(b);
  if (ios) b.style.display = 'block';
  addEventListener('beforeinstallprompt', e => {
    e.preventDefault();
    prompt = e;
    b.style.display = 'block';
  });
  addEventListener('appinstalled', () => b.remove());
  b.onclick = async () => {
    if (prompt) { prompt.prompt(); await prompt.userChoice; b.remove(); }
    else if (b.dataset.help) b.remove();
    else { b.dataset.help = 1; b.textContent = 'دوس زرار المشاركة ثم «إضافة إلى الشاشة الرئيسية»'; }
  };
})();
