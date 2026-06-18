/* ── Account List Component ────────────────────────────── */
const AccountList = {
  async render(container) {
    try {
      const accounts = await api.get('/api/accounts');
      container.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px;">
          <h2 class="card-header" style="margin:0">Accounts (${accounts.length})</h2>
          <button class="btn btn-primary" onclick="AccountForm.show()">+ Add Account</button>
        </div>
        ${accounts.length === 0
          ? '<div class="empty-state"><p>No accounts configured yet.</p><button class="btn btn-primary" onclick="AccountForm.show()">+ Add Your First Account</button></div>'
          : `
            <div class="table-wrap card">
              <table>
                <thead><tr><th>Platform</th><th>Username</th><th>Interval</th><th>Last Checked</th><th>Posts</th><th>Active</th><th>Actions</th></tr></thead>
                <tbody>
                  ${accounts.map(a => `
                    <tr>
                      <td>${platformIcon(a.platform)} ${a.platform}</td>
                      <td><strong>${escapeHtml(a.display_name || a.username)}</strong></td>
                      <td>${a.check_interval_mins}m</td>
                      <td class="text-dim">${formatDateShort(a.last_checked_at)}</td>
                      <td>${a.post_count}</td>
                      <td>${a.is_active ? '<span class="badge badge-green">Active</span>' : '<span class="badge badge-red">Paused</span>'}</td>
                      <td class="btn-group">
                        <button class="btn btn-primary btn-sm" onclick="AccountList.scanNow('${a.id}')" title="Scan now">🔍</button>
                        <button class="btn btn-sm" style="background:var(--surface2);color:var(--text)" onclick="AccountForm.show('${a.id}')">✏️</button>
                        <button class="btn btn-danger btn-sm" onclick="AccountList.deleteAccount('${a.id}')">🗑</button>
                      </td>
                    </tr>
                  `).join('')}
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

  async scanNow(accountId) {
    try {
      await api.post(`/api/accounts/${accountId}/scan`);
      alert('Scan started! Check the Jobs page for progress.');
      App.navigate('#/jobs');
    } catch (e) {
      alert('Scan failed: ' + e.message);
    }
  },

  async deleteAccount(accountId) {
    if (!confirm('Delete this account and all its downloaded posts?')) return;
    try {
      await api.del(`/api/accounts/${accountId}`);
      App.navigate('#/accounts');
    } catch (e) {
      alert('Delete failed: ' + e.message);
    }
  }
};
