(function() {
  const root = document.documentElement;
  const btn = document.getElementById('themeToggle');
  if (!btn) return;

  const moon = btn.querySelector('.icon-moon');
  const sun = btn.querySelector('.icon-sun');
  const stored = localStorage.getItem('theme');
  const theme = stored || 'dark';

  function applyIcons(t) {
    const isDark = t === 'dark';
    if (moon) moon.hidden = !isDark;
    if (sun) sun.hidden = isDark;
  }

  root.setAttribute('data-theme', theme);
  applyIcons(theme);

  btn.addEventListener('click', () => {
    const current = root.getAttribute('data-theme');
    const next = current === 'dark' ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    applyIcons(next);
    localStorage.setItem('theme', next);
  });
})();
