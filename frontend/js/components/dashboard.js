/* ── Dashboard Component ───────────────────────────────── */
const Dashboard = {
  async render(container) {
    try {
      const stats = await api.get('/api/stats');
      container.innerHTML = `
        <h2 class="card-header">Dashboard</h2>
        <div class="stats-grid mb-16">
          <div class="card stat-card">
            <div class="stat-value">${stats.active_accounts}/${stats.total_accounts}</div>
            <div class="stat-label">Accounts (active/total)</div>
          </div>
          <div class="card stat-card">
            <div class="stat-value">${stats.total_posts}</div>
            <div class="stat-label">Total Posts</div>
          </div>
          <div class="card stat-card">
            <div class="stat-value">${stats.downloaded_posts}</div>
            <div class="stat-label">Downloaded</div>
          </div>
          <div class="card stat-card">
            <div class="stat-value">${stats.processed_posts}</div>
            <div class="stat-label">Processed</div>
          </div>
        </div>
        <div class="card">
          <div class="card-header">Recent Activity</div>
          ${stats.recent_jobs.length === 0 ? '<p class="text-dim">No jobs yet. Add an account to get started.</p>' : Dashboard.renderJobs(stats.recent_jobs)}
        </div>
      `;
    } catch (e) {
      container.innerHTML = `<div class="alert alert-error">Failed to load dashboard: ${escapeHtml(e.message)}</div>`;
    }
  },

  renderJobs(jobs) {
    return `
      <div class="table-wrap">
        <table>
          <thead><tr><th>Platform</th><th>Account</th><th>Status</th><th>Posts</th><th>Time</th></tr></thead>
          <tbody>
            ${jobs.map(j => `
              <tr>
                <td>${platformIcon(j.platform)} ${j.platform || j.job_type}</td>
                <td>${escapeHtml(j.username || j.account_id || '—')}</td>
                <td>${statusBadge(j.status)}</td>
                <td>${j.details?.new_posts_found ?? (j.post_ids ? j.post_ids.length : 0)}</td>
                <td class="text-dim">${formatDateShort(j.created_at)}</td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>`;
  }
};
