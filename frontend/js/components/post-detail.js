/* ── Post Detail Component ─────────────────────────────── */
const PostDetail = {
  async render(container, postId) {
    try {
      const post = await api.get(`/api/posts/${postId}`);
      const isImage = post.media_type === 'image';
      const caption = post.caption || '';

      container.innerHTML = `
        <div style="margin-bottom:16px">
          <button class="btn" style="background:var(--surface2)" onclick="App.navigate('#/posts')">← Back to Posts</button>
        </div>
        <div class="post-detail-layout">
          <!-- Left Column: Media + Info -->
          <div class="post-detail-main">
            <div class="card mb-16">
              <div class="card-header" style="margin-bottom:8px">
                ${platformIcon(post.platform)} ${post.platform}
                <span class="text-dim" style="font-weight:400;font-size:13px"> — ${formatDate(post.downloaded_at || post.created_at)}</span>
              </div>
              <div class="media-compact">
                <div class="media-compact-item">
                  <div class="media-label">Original</div>
                  ${isImage
                    ? `<img src="/api/posts/${post.id}/original" alt="Original" onerror="this.parentElement.innerHTML+='<div class=\\'alert alert-error\\' style=\\'font-size:12px;padding:8px\\'>File missing</div>'">`
                    : `<video controls src="/api/posts/${post.id}/original" onerror="this.parentElement.innerHTML+='<div class=\\'alert alert-error\\' style=\\'font-size:12px;padding:8px\\'>File missing</div>'"></video>`
                  }
                </div>
                <div class="media-compact-item">
                  <div class="media-label">Processed</div>
                  ${post.is_processed
                    ? (isImage
                        ? `<img src="/api/posts/${post.id}/processed" alt="Processed" onerror="this.parentElement.innerHTML+='<div class=\\'alert alert-error\\' style=\\'font-size:12px;padding:8px\\'>File missing</div>'">`
                        : `<video controls src="/api/posts/${post.id}/processed" onerror="this.parentElement.innerHTML+='<div class=\\'alert alert-error\\' style=\\'font-size:12px;padding:8px\\'>File missing</div>'"></video>`)
                    : '<div class="alert" style="background:var(--surface2);text-align:center;padding:24px">Not processed yet</div>'
                  }
                </div>
              </div>
              <div class="btn-group mt-16">
                <button class="btn btn-primary" onclick="PostDetail.reprocess('${post.id}')">🔄 Reprocess</button>
                <button class="btn btn-danger" onclick="PostDetail.deletePost('${post.id}')">🗑 Delete</button>
              </div>
            </div>

            <div class="card">
              <div class="card-header">Metadata</div>
              <table>
                <tr><td width="130" class="text-dim">Platform Post ID</td><td><span class="inline-code">${escapeHtml(post.platform_post_id)}</span></td></tr>
                <tr><td class="text-dim">URL</td><td><a href="${escapeHtml(post.url)}" target="_blank" style="color:var(--accent)">${escapeHtml(post.url)}</a></td></tr>
                <tr><td class="text-dim">Media Type</td><td>${post.media_type}</td></tr>
                <tr><td class="text-dim">Upload Status</td><td>${post.is_uploaded ? `<span class="badge badge-green">Uploaded to ${post.uploaded_platform}</span> ${formatDate(post.uploaded_at)}` : '<span class="text-dim">Not uploaded</span>'}</td></tr>
              </table>
            </div>
          </div>

          <!-- Right Column: Caption Editor -->
          <div class="post-detail-side">
            <div class="card">
              <div class="card-header">📝 Caption Editor</div>

              <div class="form-group">
                <label class="form-label">Title / First Line</label>
                <input type="text" id="caption-title" class="form-input"
                       placeholder="Enter a catchy title..."
                       value="${escapeHtml(caption.split('\n')[0] || '')}"
                       maxlength="300">
              </div>

              <div class="form-group">
                <label class="form-label">Caption / Comments</label>
                <textarea id="caption-body" class="form-textarea" rows="6"
                          placeholder="Write your caption here...">${escapeHtml(caption)}</textarea>
                <div class="text-dim" style="font-size:11px;margin-top:4px">
                  <span id="caption-char-count">${caption.length}</span>/2000 characters
                </div>
              </div>

              <div class="form-group">
                <label class="form-label">Hashtags</label>
                <input type="text" id="caption-hashtags" class="form-input"
                       placeholder="#travel #nature #photography"
                       maxlength="500">
                <div class="text-dim" style="font-size:11px;margin-top:4px">
                  Separate with spaces — will be appended to your caption
                </div>
              </div>

              <div class="form-group" id="caption-ai-section">
                <button class="btn btn-upload btn-ai" onclick="PostDetail.generateCaption('${post.id}')">
                  🤖 Generate AI Caption
                </button>
                <div id="caption-gen-status" class="mt-16" style="display:none"></div>
              </div>

              <hr style="border-color:var(--border);margin:16px 0">

              <div class="form-group">
                <label class="form-label">Upload to...</label>
                <div class="btn-group" style="flex-direction:column;gap:8px">
                  <button class="btn btn-upload btn-ig" onclick="PostDetail.uploadWithCaption('${post.id}', 'instagram')">
                    📷 Upload to Instagram
                  </button>
                  <button class="btn btn-upload btn-tt" onclick="PostDetail.uploadWithCaption('${post.id}', 'tiktok')">
                    🎵 Upload to TikTok
                  </button>
                  <button class="btn btn-upload btn-fb" onclick="PostDetail.uploadWithCaption('${post.id}', 'facebook')">
                    📘 Upload to Facebook
                  </button>
                  <button class="btn btn-upload btn-yt" onclick="PostDetail.uploadWithCaption('${post.id}', 'youtube')">
                    ▶️ Upload to YouTube
                  </button>
                </div>
              </div>

              <div id="upload-status-side" class="mt-16" style="display:none"></div>
            </div>
          </div>
        </div>
      `;

      // Wire up character counter
      const bodyEl = document.getElementById('caption-body');
      if (bodyEl) {
        bodyEl.addEventListener('input', () => {
          const count = document.getElementById('caption-char-count');
          if (count) {
            const len = bodyEl.value.length;
            count.textContent = len;
            count.style.color = len > 2000 ? 'var(--red)' : '';
          }
        });
      }

    } catch (e) {
      container.innerHTML = `<div class="alert alert-error">${escapeHtml(e.message)}</div>`;
    }
  },

  getCaption() {
    const title = document.getElementById('caption-title')?.value?.trim() || '';
    const body = document.getElementById('caption-body')?.value?.trim() || '';
    const hashtags = document.getElementById('caption-hashtags')?.value?.trim() || '';

    // Build main caption from title + body
    let caption = '';
    if (title && !body) caption = title;
    else if (body && !title) caption = body;
    else if (title && body) {
      const firstLine = body.split('\n')[0].trim();
      if (firstLine === title) caption = body;
      else caption = title + '\n\n' + body;
    }

    // Append hashtags
    if (hashtags) {
      // Ensure hashtags have # prefix
      const formatted = hashtags.split(/\s+/).map(t => {
        t = t.trim();
        if (!t) return '';
        return t.startsWith('#') ? t : '#' + t;
      }).filter(Boolean).join(' ');
      if (formatted) {
        caption = caption ? caption + '\n\n' + formatted : formatted;
      }
    }

    return caption;
  },

  async generateCaption(postId) {
    const btn = document.querySelector('.btn-ai');
    const statusDiv = document.getElementById('caption-gen-status');
    if (!statusDiv) return;

    btn.disabled = true;
    btn.textContent = '🤖 Generating...';
    statusDiv.style.display = 'block';
    statusDiv.innerHTML = '<p class="text-dim">Calling AI... ⏳</p>';

    try {
      const result = await api.post(`/api/posts/${postId}/generate-caption`, {});
      if (result.success && result.caption) {
        const lines = result.caption.split('\n').filter(l => l.trim());
        const firstLine = lines[0] || '';

        // Separate hashtags (lines starting with #) from body
        const bodyLines = [];
        const tagLines = [];
        for (const line of lines) {
          const words = line.trim().split(/\s+/);
          const allTags = words.every(w => w.startsWith('#'));
          if (allTags && words.length > 0) tagLines.push(line.trim());
          else bodyLines.push(line.trim());
        }

        const titleEl = document.getElementById('caption-title');
        const bodyEl = document.getElementById('caption-body');
        const tagEl = document.getElementById('caption-hashtags');

        if (titleEl) titleEl.value = firstLine.replace(/^["*]+|["*]+$/g, '').trim();
        if (bodyEl) {
          bodyEl.value = bodyLines.join('\n');
          const count = document.getElementById('caption-char-count');
          if (count) count.textContent = bodyEl.value.length;
        }
        if (tagEl) {
          tagEl.value = tagLines.join(' ').replace(/\s+/g, ' ').trim();
        }
        statusDiv.innerHTML = '<div class="alert alert-success" style="font-size:13px">✅ Caption generated!</div>';
        setTimeout(() => { statusDiv.style.display = 'none'; }, 3000);
      } else {
        statusDiv.innerHTML = `<div class="alert alert-error" style="font-size:13px">❌ ${escapeHtml(result.error || 'Generation failed')}</div>`;
      }
    } catch (e) {
      statusDiv.innerHTML = `<div class="alert alert-error" style="font-size:13px">❌ ${escapeHtml(e.message)}</div>`;
    } finally {
      btn.disabled = false;
      btn.textContent = '🤖 Generate AI Caption';
    }
  },

  async uploadWithCaption(postId, platform) {
    const statusDiv = document.getElementById('upload-status-side');
    if (!statusDiv) return;
    statusDiv.style.display = 'block';
    statusDiv.innerHTML = '<p class="text-dim">Uploading... ⏳</p>';

    const caption = PostDetail.getCaption();

    try {
      const result = await api.post(`/api/posts/${postId}/upload`, { platform, caption });
      if (result.success) {
        statusDiv.innerHTML = `<div class="alert alert-success" style="font-size:13px">✅ Uploaded! ${result.url ? `<a href="${result.url}" target="_blank">View</a>` : ''}</div>`;
        setTimeout(() => App.navigate(`#/posts/${postId}`), 2000);
      } else {
        statusDiv.innerHTML = `<div class="alert alert-error" style="font-size:13px">❌ ${escapeHtml(result.error || 'Unknown error')}</div>`;
      }
    } catch (e) {
      statusDiv.innerHTML = `<div class="alert alert-error" style="font-size:13px">❌ ${escapeHtml(e.message)}</div>`;
    }
  },

  async reprocess(postId) {
    try {
      await api.post(`/api/posts/${postId}/reprocess`);
      App.navigate(`#/posts/${postId}`);
    } catch (e) {
      alert('Reprocess failed: ' + e.message);
    }
  },

  async deletePost(postId) {
    if (!confirm('Delete this post and its files?')) return;
    try {
      await api.del(`/api/posts/${postId}`);
      App.navigate('#/posts');
    } catch (e) {
      alert('Delete failed: ' + e.message);
    }
  }
};
