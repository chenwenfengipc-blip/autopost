/* ── Utilities ─────────────────────────────────────────── */
function formatDate(dateStr) {
  if (!dateStr) return '—';
  const d = new Date(dateStr);
  return d.toLocaleString();
}

function formatDateShort(dateStr) {
  if (!dateStr) return '—';
  const d = new Date(dateStr);
  return d.toLocaleDateString() + ' ' + d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function escapeHtml(str) {
  if (!str) return '';
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

function platformIcon(platform) {
  const icons = { instagram: '📷', facebook: '📘', tiktok: '🎵', youtube: '▶️' };
  return icons[platform] || '📎';
}

function statusBadge(status) {
  const cls = status === 'completed' ? 'badge-green' : status === 'failed' ? 'badge-red' : status === 'running' ? 'badge-yellow' : 'badge-blue';
  return `<span class="badge ${cls}">${status}</span>`;
}

function mediaTypeBadge(type) {
  const icons = { image: '🖼', video: '🎬', carousel: '📚' };
  return `${icons[type] || ''} ${type}`;
}
