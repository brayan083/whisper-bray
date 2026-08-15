(function() {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebarOverlay');
  const toggle = document.getElementById('menuToggle');
  if (!sidebar || !toggle) return;

  function open() {
    sidebar.classList.add('open');
    if (overlay) {
      overlay.hidden = false;
      requestAnimationFrame(() => overlay.classList.add('open'));
    }
    toggle.setAttribute('aria-expanded', 'true');
  }

  function close() {
    sidebar.classList.remove('open');
    if (overlay) {
      overlay.classList.remove('open');
      setTimeout(() => { overlay.hidden = true; }, 200);
    }
    toggle.setAttribute('aria-expanded', 'false');
  }

  toggle.addEventListener('click', () => {
    if (sidebar.classList.contains('open')) close();
    else open();
  });

  if (overlay) overlay.addEventListener('click', close);

  sidebar.querySelectorAll('a.sidebar-item').forEach(link => {
    link.addEventListener('click', () => {
      if (window.matchMedia('(max-width: 768px)').matches) close();
    });
  });
})();
