/* ── Hash Router + App Shell ───────────────────────────── */
const routes = {
  dashboard: { render: Dashboard.render, label: 'Dashboard' },
  accounts:  { render: AccountList.render, label: 'Accounts' },
  posts:     { render: PostGallery.render, label: 'Posts' },
  jobs:      { render: JobLog.render, label: 'Jobs' },
  settings:  { render: SettingsPanel.render, label: 'Settings' },
};

let currentRoute = null;

function navigate(hash) {
  const page = hash.replace(/^#\//, '').split('/')[0] || 'dashboard';
  const route = routes[page];
  const container = document.getElementById('app-content');

  if (!route) {
    container.innerHTML = '<p class="loading">Page not found.</p>';
    return;
  }

  // Highlight nav
  document.querySelectorAll('.nav-link').forEach(a => {
    a.classList.toggle('active', a.getAttribute('href') === `#/${page}`);
  });

  // Render page
  currentRoute = page;
  container.innerHTML = '<p class="loading">Loading...</p>';
  try {
    route.render(container, hash);
  } catch (e) {
    container.innerHTML = `<div class="alert alert-error">Error: ${escapeHtml(e.message)}</div>`;
    console.error(e);
  }
}

// ── Theme System ────────────────────────────────────────

function getPreferredTheme() {
  const saved = localStorage.getItem('autopost-theme');
  if (saved === 'light' || saved === 'dark') return saved;
  // Respect OS preference
  if (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches) return 'light';
  return 'dark';
}

function applyTheme(theme) {
  if (theme === 'light') {
    document.documentElement.setAttribute('data-theme', 'light');
  } else {
    document.documentElement.removeAttribute('data-theme');
  }
  // Update toggle button icon
  const btn = document.getElementById('theme-toggle');
  if (btn) btn.textContent = theme === 'light' ? '☀️' : '🌙';
}

function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme') === 'light' ? 'light' : 'dark';
  const next = current === 'light' ? 'dark' : 'light';
  localStorage.setItem('autopost-theme', next);
  applyTheme(next);
}

// ── Init ─────────────────────────────────────────────────
applyTheme(getPreferredTheme());

// Listen for hash changes
window.addEventListener('hashchange', () => navigate(location.hash));
window.addEventListener('DOMContentLoaded', () => navigate(location.hash || '#/dashboard'));

// Make navigator globally available for component use
window.App = { navigate, api, formatDate, formatDateShort, escapeHtml, platformIcon, statusBadge, mediaTypeBadge, toggleTheme };
