/* ── Account Form Component (modal) ────────────────────── */
const AccountForm = {
  async show(accountId) {
    const isEdit = !!accountId;
    const account = isEdit ? await api.get(`/api/accounts/${accountId}`) : null;

    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.innerHTML = `
      <div class="modal">
        <h3 style="margin-bottom:16px">${isEdit ? 'Edit' : 'Add'} Account</h3>
        <form id="account-form">
          <div class="form-group">
            <label class="form-label">Platform</label>
            <select name="platform" class="form-select" ${isEdit ? 'disabled' : ''}>
              <option value="instagram" ${account?.platform === 'instagram' ? 'selected' : ''}>📷 Instagram</option>
              <option value="tiktok" ${account?.platform === 'tiktok' ? 'selected' : ''}>🎵 TikTok</option>
              <option value="facebook" ${account?.platform === 'facebook' ? 'selected' : ''}>📘 Facebook</option>
              <option value="youtube" ${account?.platform === 'youtube' ? 'selected' : ''}>▶️ YouTube</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">Username</label>
            <input type="text" name="username" class="form-input" value="${escapeHtml(account?.username || '')}" placeholder="e.g. natgeo" required ${isEdit ? 'disabled' : ''}>
          </div>
          <div class="form-group">
            <label class="form-label">Display Name</label>
            <input type="text" name="display_name" class="form-input" value="${escapeHtml(account?.display_name || '')}" placeholder="e.g. Nat Geo">
          </div>
          <div class="form-group">
            <label class="form-label">Check Interval (minutes)</label>
            <input type="number" name="check_interval_mins" class="form-input" value="${account?.check_interval_mins || 60}" min="1" max="1440">
          </div>
          <div class="form-group">
            <label class="form-label">Max Posts per Scan</label>
            <input type="number" name="max_posts" class="form-input" value="${account?.max_posts || 30}" min="1" max="200">
            <span class="text-dim" style="font-size:0.85em">Limit how many posts to scan each time (1-200)</span>
          </div>
          ${isEdit ? `
          <div class="form-group">
            <label class="form-label">
              <input type="checkbox" name="is_active" ${account?.is_active !== false ? 'checked' : ''}> Active
            </label>
          </div>` : ''}
          <div class="btn-group" style="justify-content:flex-end">
            <button type="button" class="btn" style="background:var(--surface2)" onclick="this.closest('.modal-overlay').remove()">Cancel</button>
            <button type="submit" class="btn btn-primary">${isEdit ? 'Save' : 'Create'}</button>
          </div>
        </form>
      </div>
    `;

    overlay.addEventListener('click', (e) => { if (e.target === overlay) overlay.remove(); });

    overlay.querySelector('#account-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      const form = e.target;
      const data = {
        platform: form.platform.value,
        username: form.username.value.trim(),
        display_name: form.display_name.value.trim() || form.username.value.trim(),
        check_interval_mins: parseInt(form.check_interval_mins.value) || 60,
        max_posts: parseInt(form.max_posts.value) || 30,
      };
      if (isEdit) {
        data.is_active = form.is_active?.checked ?? true;
      }
      try {
        if (isEdit) {
          await api.put(`/api/accounts/${accountId}`, data);
        } else {
          await api.post('/api/accounts', data);
        }
        overlay.remove();
        App.navigate('#/accounts');
      } catch (err) {
        alert('Error: ' + err.message);
      }
    });

    document.body.appendChild(overlay);
  }
};
