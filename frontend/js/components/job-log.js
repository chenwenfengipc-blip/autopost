/* ── Job Log Component ─────────────────────────────────── */
const JobLog = {
  async render(container) {
    try {
      const jobs = await api.get('/api/jobs?limit=100');
      container.innerHTML = `
        <h2 class="card-header">Job History</h2>
        <div class="filters">
          <div class="form-group">
            <label class="form-label">Filter by Status</label>
            <select class="form-select" onchange="JobLog.filterStatus(this.value)">
              <option value="">All</option>
              <option value="completed">Completed</option>
              <option value="failed">Failed</option>
              <option value="running">Running</option>
              <option value="pending">Pending</option>
            </select>
          </div>
        </div>
        ${jobs.length === 0
          ? '<div class="empty-state"><p>No jobs yet. Scans and downloads will appear here.</p></div>'
          : `
            <div class="table-wrap card">
              <table>
                <thead><tr><th>Time</th><th>Platform</th><th>Account</th><th>Status</th><th>Posts Found</th><th>Duration</th><th>Error</th></tr></thead>
                <tbody>
                  ${jobs.map(j => {
                    let duration = '—';
                    if (j.started_at && j.completed_at) {
                      const ms = new Date(j.completed_at) - new Date(j.started_at);
                      duration = (ms / 1000).toFixed(1) + 's';
                    }
                    return `
                      <tr>
                        <td class="text-dim">${formatDateShort(j.created_at)}</td>
                        <td>${platformIcon(j.platform)} ${j.platform || j.job_type}</td>
                        <td>${escapeHtml(j.username || j.account_id?.slice(0, 8) || '—')}</td>
                        <td>${statusBadge(j.status)}</td>
                        <td>${j.details?.new_posts_found ?? (j.post_ids || []).length}</td>
                        <td class="text-dim">${duration}</td>
                        <td class="text-dim" style="max-width:300px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${escapeHtml(j.error || '')}</td>
                      </tr>
                    `;
                  }).join('')}
                </tbody>
              </table>
            </div>
          `
        }
      `;
    } catch (e) {
      container.innerHTML = `<div class="alert alert-error">${escapeHtml(e.message)}</div>`;
    }
  },

  filterStatus(status) {
    const qs = status ? `?status=${status}` : '';
    history.replaceState(null, '', `#/jobs${qs}`);
    // Re-render with filter (client-side re-filter via API)
    (async () => {
      const jobs = await api.get(`/api/jobs?limit=100${status ? `&status=${status}` : ''}`);
      const tbody = document.querySelector('tbody');
      if (tbody) {
        tbody.innerHTML = jobs.map(j => {
          let duration = '—';
          if (j.started_at && j.completed_at) {
            const ms = new Date(j.completed_at) - new Date(j.started_at);
            duration = (ms / 1000).toFixed(1) + 's';
          }
          return `
            <tr>
              <td class="text-dim">${formatDateShort(j.created_at)}</td>
              <td>${platformIcon(j.platform)} ${j.platform || j.job_type}</td>
              <td>${escapeHtml(j.username || j.account_id?.slice(0, 8) || '—')}</td>
              <td>${statusBadge(j.status)}</td>
              <td>${j.details?.new_posts_found ?? (j.post_ids || []).length}</td>
              <td class="text-dim">${duration}</td>
              <td class="text-dim">${escapeHtml(j.error || '')}</td>
            </tr>`;
        }).join('');
      }
    })();
  }
};
