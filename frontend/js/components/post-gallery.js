/* ── Post Gallery Component ────────────────────────────── */
const PostGallery = {
  PER_PAGE: 35,  // 7 cols × 5 rows

  async render(container, hash) {
    // Parse hash for post detail: #/posts/{id}
    const parts = hash.replace(/^#\//, '').split('/');
    if (parts.length >= 2 && parts[1]) {
      return PostDetail.render(container, parts[1]);
    }

    try {
      const urlParams = new URLSearchParams(window.location.search || '');
      const platform = urlParams.get('platform') || '';
      const status = urlParams.get('status') || '';
      const dateRange = urlParams.get('date') || '';
      const page = parseInt(urlParams.get('page')) || 1;

      // Fetch all posts (client-side filtering for flexible combos)
      const posts = await api.get('/api/posts?limit=10000');

      // ── Apply filters ──
      let filtered = [...posts];

      if (platform) {
        filtered = filtered.filter(p => p.platform === platform);
      }
      if (status === 'processed') {
        filtered = filtered.filter(p => p.is_processed);
      } else if (status === 'not_processed') {
        filtered = filtered.filter(p => !p.is_processed);
      } else if (status === 'uploaded') {
        filtered = filtered.filter(p => p.is_uploaded);
      }

      if (dateRange) {
        const now = new Date();
        let cutoff;
        if (dateRange === 'week') {
          cutoff = new Date(now);
          cutoff.setDate(cutoff.getDate() - 7);
        } else if (dateRange === 'month') {
          cutoff = new Date(now);
          cutoff.setMonth(cutoff.getMonth() - 1);
        } else if (dateRange === 'year') {
          cutoff = new Date(now);
          cutoff.setFullYear(cutoff.getFullYear() - 1);
        }
        if (cutoff) {
          filtered = filtered.filter(p => new Date(p.created_at) >= cutoff);
        }
      }

      // ── Pagination ──
      const totalPages = Math.max(1, Math.ceil(filtered.length / PostGallery.PER_PAGE));
      const currentPage = Math.min(Math.max(1, page), totalPages);
      const start = (currentPage - 1) * PostGallery.PER_PAGE;
      const pagePosts = filtered.slice(start, start + PostGallery.PER_PAGE);

      // Build query string helper
      const qs = (overrides) => {
        const p = { platform, status, date: dateRange, page: 1, ...overrides };
        const parts = [];
        if (p.platform) parts.push('platform=' + p.platform);
        if (p.status) parts.push('status=' + p.status);
        if (p.date) parts.push('date=' + p.date);
        if (p.page > 1) parts.push('page=' + p.page);
        return parts.join('&');
      };

      container.innerHTML = `
        <div class="posts-layout">
          <!-- Left Sidebar: Filters -->
          <div class="posts-sidebar">
            <div class="card">
              <div class="card-header" style="margin-bottom:12px;font-size:14px">🔍 Filters</div>

              <div class="form-group">
                <label class="form-label">Platform</label>
                <select id="filter-platform" class="form-select" onchange="PostGallery.applyFilters()">
                  <option value="">All Platforms</option>
                  <option value="instagram" ${platform === 'instagram' ? 'selected' : ''}>📷 Instagram</option>
                  <option value="tiktok" ${platform === 'tiktok' ? 'selected' : ''}>🎵 TikTok</option>
                  <option value="facebook" ${platform === 'facebook' ? 'selected' : ''}>📘 Facebook</option>
                  <option value="youtube" ${platform === 'youtube' ? 'selected' : ''}>▶️ YouTube</option>
                </select>
              </div>

              <div class="form-group">
                <label class="form-label">Status</label>
                <select id="filter-status" class="form-select" onchange="PostGallery.applyFilters()">
                  <option value="">All</option>
                  <option value="processed" ${status === 'processed' ? 'selected' : ''}>Processed</option>
                  <option value="not_processed" ${status === 'not_processed' ? 'selected' : ''}>Not Processed</option>
                  <option value="uploaded" ${status === 'uploaded' ? 'selected' : ''}>Uploaded</option>
                </select>
              </div>

              <div class="form-group">
                <label class="form-label">Date</label>
                <select id="filter-date" class="form-select" onchange="PostGallery.applyFilters()">
                  <option value="">All Time</option>
                  <option value="week" ${dateRange === 'week' ? 'selected' : ''}>Past Week</option>
                  <option value="month" ${dateRange === 'month' ? 'selected' : ''}>Past Month</option>
                  <option value="year" ${dateRange === 'year' ? 'selected' : ''}>Past Year</option>
                </select>
              </div>

              <button class="btn btn-primary btn-sm" onclick="PostGallery.applyFilters()">Apply</button>
              <button class="btn btn-sm" style="background:var(--surface2);margin-top:6px;width:100%;justify-content:center" onclick="PostGallery.clearFilters()">Clear Filters</button>
            </div>
          </div>

          <!-- Right: Gallery -->
          <div>
            <div class="posts-header">
              <span class="posts-count">📸 ${filtered.length} post${filtered.length !== 1 ? 's' : ''}</span>
              <div class="posts-pagination">
                <button class="pagination-btn" onclick="PostGallery.goToPage(${currentPage - 1})" ${currentPage <= 1 ? 'disabled' : ''}>← Prev</button>
                <span class="pagination-info">Page ${currentPage} of ${totalPages}</span>
                <button class="pagination-btn" onclick="PostGallery.goToPage(${currentPage + 1})" ${currentPage >= totalPages ? 'disabled' : ''}>Next →</button>
              </div>
            </div>

            ${pagePosts.length === 0
              ? '<div class="empty-state"><p>No posts match your filters.</p></div>'
              : `<div class="gallery">
                  ${pagePosts.map(p => `
                    <div class="gallery-item" onclick="App.navigate('#/posts/${p.id}')">
                      ${p.media_type === 'video' && p.is_downloaded
                        ? `<img src="/api/posts/${p.id}/thumbnail" class="gallery-thumb" loading="lazy" onerror="this.parentElement.innerHTML='<div class=\\'gallery-thumb gallery-thumb-fallback\\'>🎬</div>'">`
                        : p.thumbnail_url
                          ? `<img src="${p.thumbnail_url}" class="gallery-thumb" loading="lazy" onerror="this.parentElement.innerHTML='<div class=\\'gallery-thumb gallery-thumb-fallback\\'>${mediaTypeBadge(p.media_type)}</div>'">`
                          : `<div class="gallery-thumb gallery-thumb-fallback">${mediaTypeBadge(p.media_type)}</div>`
                      }
                      <div class="gallery-info">
                        <div class="gallery-platform">${platformIcon(p.platform)} ${p.platform}</div>
                        <div class="gallery-date">${formatDateShort(p.created_at)}</div>
                        <div class="gallery-caption">${escapeHtml(p.caption || 'No caption')}</div>
                        <div class="gallery-badges">
                          ${p.is_downloaded ? '<span class="badge badge-green">DL</span>' : '<span class="badge badge-yellow">--</span>'}
                          ${p.is_processed ? '<span class="badge badge-blue">PR</span>' : ''}
                          ${p.is_uploaded ? '<span class="badge badge-green">UP</span>' : ''}
                        </div>
                      </div>
                    </div>
                  `).join('')}
                </div>`
            }

            ${totalPages > 1 ? `
              <div class="posts-header" style="margin-top:14px">
                <span></span>
                <div class="posts-pagination">
                  <button class="pagination-btn" onclick="PostGallery.goToPage(${currentPage - 1})" ${currentPage <= 1 ? 'disabled' : ''}>← Prev</button>
                  <span class="pagination-info">Page ${currentPage} of ${totalPages}</span>
                  <button class="pagination-btn" onclick="PostGallery.goToPage(${currentPage + 1})" ${currentPage >= totalPages ? 'disabled' : ''}>Next →</button>
                </div>
              </div>
            ` : ''}
          </div>
        </div>
      `;
    } catch (e) {
      container.innerHTML = `<div class="alert alert-error">${escapeHtml(e.message)}</div>`;
    }
  },

  applyFilters() {
    const platform = document.getElementById('filter-platform')?.value || '';
    const status = document.getElementById('filter-status')?.value || '';
    const date = document.getElementById('filter-date')?.value || '';
    const params = new URLSearchParams();
    if (platform) params.set('platform', platform);
    if (status) params.set('status', status);
    if (date) params.set('date', date);
    const qs = params.toString();
    history.replaceState(null, '', qs ? '#/posts?' + qs : '#/posts');
    App.navigate(location.hash);
  },

  clearFilters() {
    history.replaceState(null, '', '#/posts');
    App.navigate('#/posts');
  },

  goToPage(page) {
    const urlParams = new URLSearchParams(window.location.search || '');
    const platform = urlParams.get('platform') || '';
    const status = urlParams.get('status') || '';
    const date = urlParams.get('date') || '';
    const params = new URLSearchParams();
    if (platform) params.set('platform', platform);
    if (status) params.set('status', status);
    if (date) params.set('date', date);
    if (page > 1) params.set('page', page.toString());
    const qs = params.toString();
    history.replaceState(null, '', qs ? '#/posts?' + qs : '#/posts');
    App.navigate(location.hash);
  }
};
