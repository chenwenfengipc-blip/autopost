/* ── Settings Panel Component ──────────────────────────── */
const SettingsPanel = {
  async render(container) {
    try {
      const config = await api.get('/api/settings');
      const tracks = await api.get('/api/audio');
      const igStatus = await api.get('/api/settings/instagram/status');
      const fbStatus = await api.get('/api/settings/facebook/status');
      const ttStatus = await api.get('/api/settings/tiktok/status');
      const ytStatus = await api.get('/api/settings/youtube/status');

      container.innerHTML = `
        <h2 class="card-header">Settings</h2>

        <div class="card mb-16">
          <div class="card-header">Image Processing</div>
          <form id="img-settings">
            ${SettingsPanel.slider('brightness_variance', 'Brightness Variance', config.brightness_variance, 0, 0.5, 0.01)}
            ${SettingsPanel.slider('contrast_variance', 'Contrast Variance', config.contrast_variance, 0, 0.5, 0.01)}
            ${SettingsPanel.slider('saturation_variance', 'Saturation Variance', config.saturation_variance, 0, 0.5, 0.01)}
            ${SettingsPanel.slider('hue_variance', 'Hue Variance', config.hue_variance, 0, 0.3, 0.01)}
          </form>
        </div>

        <div class="card mb-16">
          <div class="card-header">Video Processing</div>
          <form id="vid-settings">
            ${SettingsPanel.slider('audio_volume_ratio', 'Background Music Volume', config.audio_volume_ratio, 0, 1, 0.05)}
            <div class="form-group">
              <label class="form-label">Default Audio Track</label>
              <select name="default_audio_track" class="form-select">
                <option value="">None</option>
                ${tracks.map(t => `
                  <option value="${t.path}" ${config.default_audio_track === t.path ? 'selected' : ''}>
                    ${t.source === 'builtin' ? '🎵' : '📁'} ${t.name}
                  </option>
                `).join('')}
              </select>
            </div>
          </form>
        </div>

        <div class="card mb-16">
          <div class="card-header">Automation</div>
          <div class="form-group">
            <label class="form-label">
              <input type="checkbox" id="auto-process" ${config.auto_process ? 'checked' : ''}> Auto-process after download
            </label>
          </div>
        </div>

        <div class="card mb-16">
          <div class="card-header">📤 Auto-Upload (Cross-Post)</div>
          <p class="text-dim mb-16">
            Automatically upload processed posts to another platform.
            Requires login for the target platform (e.g. Instagram Login).
          </p>
          <div class="form-group">
            <label class="form-label">
              <input type="checkbox" id="auto-upload-enabled" ${config.auto_upload_enabled ? 'checked' : ''}> Enable auto-upload
            </label>
          </div>
          ${[
            {key:'tiktok', label:'TikTok'},
            {key:'instagram', label:'Instagram'},
            {key:'facebook', label:'Facebook'},
            {key:'youtube', label:'YouTube'}
          ].map(s => `
            <div class="form-group">
              <label class="form-label">Download from ${s.label} → upload to</label>
              <select id="rule-${s.key}" class="form-select">
                <option value="">None</option>
                ${['instagram','tiktok','facebook','youtube'].filter(p => p !== s.key).map(p => {
                  const icon = {instagram:'📷', tiktok:'🎵', facebook:'📘', youtube:'▶️'}[p] || '';
                  const name = p.charAt(0).toUpperCase() + p.slice(1);
                  return `<option value="${p}" ${config.auto_upload_rules?.[s.key] === p ? 'selected' : ''}>${icon} ${name}</option>`;
                }).join('')}
              </select>
            </div>
          `).join('')}
        </div>

        <div class="card mb-16">
          <div class="card-header">🔗 Platform Accounts</div>
          <p class="text-dim mb-16">
            Configure login credentials for each platform. Required for uploading processed posts.
          </p>

          <div class="platform-grid">
            <!-- Instagram -->
            <div class="platform-card platform-card-ig">
              <div class="platform-card-header">
                <span class="platform-icon" style="background:linear-gradient(135deg,#f58529,#dd2a7b,#515bd4)">📷</span>
                <span>Instagram</span>
                ${igStatus.logged_in ? '<span class="badge badge-green">Connected</span>' : '<span class="badge badge-yellow">Not connected</span>'}
              </div>
              <div id="ig-login-section">
                ${igStatus.logged_in
                  ? `<div class="alert alert-success">✅ Logged in as <strong>${escapeHtml(igStatus.username)}</strong></div>
                     <button class="btn btn-danger btn-sm" onclick="SettingsPanel.instagramLogout()">Log Out</button>`
                  : `
                    <div class="alert" style="background:var(--bg);font-size:12px;padding:8px 12px">
                      Required for uploading to Instagram.
                    </div>
                    <form id="ig-login-form" class="form-inline" style="flex-wrap:wrap">
                      <div class="form-group" style="flex:1;min-width:140px">
                        <label class="form-label">Username</label>
                        <input type="text" name="ig_username" class="form-input" placeholder="your_username" required>
                      </div>
                      <div class="form-group" style="flex:1;min-width:140px">
                        <label class="form-label">Password</label>
                        <input type="password" name="ig_password" class="form-input" placeholder="password" required>
                      </div>
                      <button type="submit" class="btn btn-upload btn-ig" style="padding:10px 20px;margin-bottom:16px">Login</button>
                    </form>`
                }
              </div>
            </div>

            <!-- Facebook -->
            <div class="platform-card platform-card-fb">
              <div class="platform-card-header">
                <span class="platform-icon" style="background:#1877f2">📘</span>
                <span>Facebook</span>
                ${fbStatus.configured ? '<span class="badge badge-green">Configured</span>' : '<span class="badge badge-yellow">Not configured</span>'}
              </div>
              <div id="fb-login-section">
                ${fbStatus.configured
                  ? `<div class="alert alert-success">✅ Page ID: <strong>${escapeHtml(fbStatus.page_id)}</strong></div>
                     <button class="btn btn-danger btn-sm" onclick="SettingsPanel.facebookLogout()">Remove Credentials</button>`
                  : `
                    <div class="alert" style="background:var(--bg);font-size:12px;padding:8px 12px">
                      Required for uploading to Facebook Page.
                    </div>
                    <form id="fb-login-form" style="display:flex;flex-direction:column;gap:8px">
                      <div class="form-group" style="margin:0">
                        <label class="form-label">Page ID</label>
                        <input type="text" name="fb_page_id" class="form-input" placeholder="123456789" required>
                      </div>
                      <div class="form-group" style="margin:0">
                        <label class="form-label">Page Access Token</label>
                        <input type="password" name="fb_token" class="form-input" placeholder="EAAx..." required>
                      </div>
                      <button type="submit" class="btn btn-upload btn-fb" style="padding:10px 20px;align-self:flex-start">Save</button>
                    </form>`
                }
              </div>
            </div>

            <!-- TikTok -->
            <div class="platform-card platform-card-tt">
              <div class="platform-card-header">
                <span class="platform-icon" style="background:#111;border:1px solid #333">🎵</span>
                <span>TikTok</span>
                ${ttStatus.logged_in ? '<span class="badge badge-green">Logged in</span>' : '<span class="badge badge-yellow">Not logged in</span>'}
              </div>
              <div id="tt-login-section">
                ${ttStatus.logged_in
                  ? `<div class="alert alert-success">✅ ${ttStatus.cookie_count} session cookies saved</div>
                     <button class="btn btn-danger btn-sm" onclick="SettingsPanel.tiktokLogout()">Log Out</button>`
                  : `
                    <div class="alert" style="background:var(--bg);font-size:12px;padding:8px 12px">
                      Required for uploading to TikTok.
                    </div>
                    <button class="btn btn-upload btn-tt" style="padding:10px 20px" onclick="SettingsPanel.tiktokLogin()">🔑 Open TikTok Login</button>
                    <details style="margin-top:10px">
                      <summary style="cursor:pointer;font-size:12px;color:var(--text-dim)">Or paste cookies manually</summary>
                      <p class="text-dim" style="font-size:11px;margin:8px 0">
                        Export cookies from your browser using <a href="https://chrome.google.com/webstore/detail/get-cookiestxt/bgaddhkoddajcdgocldbbfleckgcbcid" target="_blank" style="color:var(--accent)">Get cookies.txt</a> extension, or Cookie-Editor, then paste the JSON here.
                      </p>
                      <textarea id="tt-cookie-input" class="form-textarea" rows="4" placeholder='[{"name":"sessionid","value":"...","domain":".tiktok.com"}]'></textarea>
                      <button class="btn btn-sm" style="background:var(--surface2);margin-top:6px" onclick="SettingsPanel.importCookies('tt')">Import Cookies</button>
                      <div id="tt-import-status" class="mt-16" style="display:none"></div>
                    </details>`
                }
              </div>
            </div>

            <!-- YouTube -->
            <div class="platform-card platform-card-yt">
              <div class="platform-card-header">
                <span class="platform-icon" style="background:#ff0000">▶️</span>
                <span>YouTube</span>
                ${ytStatus.logged_in ? '<span class="badge badge-green">Logged in</span>' : '<span class="badge badge-yellow">Not logged in</span>'}
              </div>
              <div id="yt-login-section">
                ${ytStatus.logged_in
                  ? `<div class="alert alert-success">✅ ${ytStatus.cookie_count} session cookies saved</div>
                     <button class="btn btn-danger btn-sm" onclick="SettingsPanel.youtubeLogout()">Log Out</button>`
                  : `
                    <div class="alert" style="background:var(--bg);font-size:12px;padding:8px 12px">
                      Required for uploading to YouTube.
                    </div>
                    <button class="btn btn-upload btn-yt" style="padding:10px 20px" onclick="SettingsPanel.youtubeLogin()">🔑 Open YouTube Login</button>
                    <details style="margin-top:10px">
                      <summary style="cursor:pointer;font-size:12px;color:var(--text-dim)">Or paste cookies manually</summary>
                      <p class="text-dim" style="font-size:11px;margin:8px 0">
                        Export cookies from your browser (while logged into YouTube) using a cookie extension, then paste the JSON here.
                      </p>
                      <textarea id="yt-cookie-input" class="form-textarea" rows="4" placeholder='[{"name":"SESSION","value":"...","domain":".youtube.com"}]'></textarea>
                      <button class="btn btn-sm" style="background:var(--surface2);margin-top:6px" onclick="SettingsPanel.importCookies('yt')">Import Cookies</button>
                      <div id="yt-import-status" class="mt-16" style="display:none"></div>
                    </details>`
                }
              </div>
            </div>
          </div>
        </div>

        <button class="btn btn-primary" onclick="SettingsPanel.save()">💾 Save Settings</button>

        <div class="card mt-16">
          <div class="card-header">🤖 AI Caption Generation</div>
          <p class="text-dim mb-16">
            Connect a free AI account to automatically generate engaging captions
            for your posts. Your API key is stored locally and never sent anywhere else.
          </p>
          <div class="form-group">
            <label class="form-label">AI Provider</label>
            <select name="ai_provider" class="form-select">
              <option value="">None (Disabled)</option>
              <option value="openai" ${config.ai_provider === 'openai' ? 'selected' : ''}>OpenAI (GPT-3.5)</option>
              <option value="gemini" ${config.ai_provider === 'gemini' ? 'selected' : ''}>Google Gemini (Free)</option>
              <option value="claude" ${config.ai_provider === 'claude' ? 'selected' : ''}>Anthropic Claude</option>
              <option value="deepseek" ${config.ai_provider === 'deepseek' ? 'selected' : ''}>DeepSeek (Cheap)</option>
              <option value="openrouter" ${config.ai_provider === 'openrouter' ? 'selected' : ''}>OpenRouter (Multi-Model)</option>
              <option value="groq" ${config.ai_provider === 'groq' ? 'selected' : ''}>Groq (Fast & Free)</option>
            </select>
          </div>
          <div class="ai-api-keys">
            <div class="form-group" data-provider="openai">
              <label class="form-label">OpenAI API Key</label>
              <input type="password" name="openai_api_key" class="form-input" placeholder="sk-..." value="${escapeHtml(config.openai_api_key || '')}">
            </div>
            <div class="form-group" data-provider="gemini">
              <label class="form-label">Google Gemini API Key</label>
              <input type="password" name="gemini_api_key" class="form-input" placeholder="AIza..." value="${escapeHtml(config.gemini_api_key || '')}">
            </div>
            <div class="form-group" data-provider="claude">
              <label class="form-label">Anthropic Claude API Key</label>
              <input type="password" name="claude_api_key" class="form-input" placeholder="sk-ant-..." value="${escapeHtml(config.claude_api_key || '')}">
            </div>
            <div class="form-group" data-provider="deepseek">
              <label class="form-label">DeepSeek API Key</label>
              <input type="password" name="deepseek_api_key" class="form-input" placeholder="sk-..." value="${escapeHtml(config.deepseek_api_key || '')}">
              <span class="text-dim" style="font-size:11px">Get at <a href="https://platform.deepseek.com" target="_blank" style="color:var(--accent)">platform.deepseek.com</a></span>
            </div>
            <div class="form-group" data-provider="openrouter">
              <label class="form-label">OpenRouter API Key</label>
              <input type="password" name="openrouter_api_key" class="form-input" placeholder="sk-or-..." value="${escapeHtml(config.openrouter_api_key || '')}">
              <span class="text-dim" style="font-size:11px">Get at <a href="https://openrouter.ai/keys" target="_blank" style="color:var(--accent)">openrouter.ai/keys</a></span>
            </div>
            <div class="form-group" data-provider="groq">
              <label class="form-label">Groq API Key</label>
              <input type="password" name="groq_api_key" class="form-input" placeholder="gsk_..." value="${escapeHtml(config.groq_api_key || '')}">
              <span class="text-dim" style="font-size:11px">Get at <a href="https://console.groq.com/keys" target="_blank" style="color:var(--accent)">console.groq.com/keys</a></span>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">Custom Prompt (optional)</label>
            <textarea name="ai_caption_prompt" class="form-textarea" rows="3" placeholder="Leave empty for default. Use {caption}, {platform}, {media_type} as variables.">${escapeHtml(config.ai_caption_prompt || '')}</textarea>
          </div>
        </div>

        <div class="card mt-16">
          <div class="card-header">Audio Library (${tracks.length} tracks)</div>
          ${tracks.length === 0
            ? '<p class="text-dim">No audio tracks. Upload background music for videos.</p>'
            : `
              <div class="table-wrap">
                <table>
                  <thead><tr><th>Name</th><th>Source</th><th>Size</th><th>Action</th></tr></thead>
                  <tbody>
                    ${tracks.map(t => `
                      <tr>
                        <td>${escapeHtml(t.name)}</td>
                        <td>${t.source}</td>
                        <td class="text-dim">${(t.size_bytes / 1024).toFixed(1)} KB</td>
                        <td>
                          ${t.source === 'uploaded'
                            ? `<button class="btn btn-danger btn-sm" onclick="SettingsPanel.deleteTrack('${escapeHtml(t.name)}')">Delete</button>`
                            : '<span class="text-dim">Built-in</span>'}
                        </td>
                      </tr>
                    `).join('')}
                  </tbody>
                </table>
              </div>
            `}
          <div class="mt-16">
            <label class="btn btn-primary" style="cursor:pointer">
              📤 Upload Audio
              <input type="file" accept=".mp3,.wav,.ogg,.m4a,.flac" style="display:none" onchange="SettingsPanel.uploadTrack(this)">
            </label>
          </div>
        </div>
      `;

      // Hook up Instagram login form
      const igForm = document.getElementById('ig-login-form');
      if (igForm) {
        igForm.addEventListener('submit', async (e) => {
          e.preventDefault();
          const username = igForm.ig_username.value.trim();
          const password = igForm.ig_password.value;
          if (!username || !password) return;
          try {
            await api.post('/api/settings/instagram/login', { username, password });
            App.navigate('#/settings');
          } catch (err) {
            document.getElementById('ig-login-section').innerHTML =
              `<div class="alert alert-error">Login failed: ${escapeHtml(err.message)}</div>
               <button class="btn" style="background:var(--surface2)" onclick="App.navigate('#/settings')">Try Again</button>`;
          }
        });
      }

      // Hook up Facebook login form
      const fbForm = document.getElementById('fb-login-form');
      if (fbForm) {
        fbForm.addEventListener('submit', async (e) => {
          e.preventDefault();
          const pageId = fbForm.fb_page_id.value.trim();
          const token = fbForm.fb_token.value.trim();
          if (!pageId || !token) return;
          try {
            await api.post('/api/settings/facebook/login', { page_id: pageId, access_token: token });
            App.navigate('#/settings');
          } catch (err) {
            document.getElementById('fb-login-section').innerHTML =
              `<div class="alert alert-error">Facebook setup failed: ${escapeHtml(err.message)}</div>
               <button class="btn" style="background:var(--surface2)" onclick="App.navigate('#/settings')">Try Again</button>`;
          }
        });
      }
    } catch (e) {
      container.innerHTML = `<div class="alert alert-error">${escapeHtml(e.message)}</div>`;
    }
  },

  slider(name, label, value, min, max, step) {
    return `
      <div class="form-group">
        <label class="form-label">${label}: <strong id="val-${name}">${value}</strong></label>
        <input type="range" name="${name}" class="form-range" min="${min}" max="${max}" step="${step}" value="${value}" oninput="document.getElementById('val-${name}').textContent=this.value">
      </div>`;
  },

  async save() {
    const rules = {};
    const tiktokRule = document.getElementById('rule-tiktok')?.value;
    const instagramRule = document.getElementById('rule-instagram')?.value;
    const facebookRule = document.getElementById('rule-facebook')?.value;
    const youtubeRule = document.getElementById('rule-youtube')?.value;
    if (tiktokRule) rules.tiktok = tiktokRule;
    if (instagramRule) rules.instagram = instagramRule;
    if (facebookRule) rules.facebook = facebookRule;
    if (youtubeRule) rules.youtube = youtubeRule;

    const data = {
      brightness_variance: parseFloat(document.querySelector('input[name="brightness_variance"]')?.value) || 0.15,
      contrast_variance: parseFloat(document.querySelector('input[name="contrast_variance"]')?.value) || 0.15,
      saturation_variance: parseFloat(document.querySelector('input[name="saturation_variance"]')?.value) || 0.15,
      hue_variance: parseFloat(document.querySelector('input[name="hue_variance"]')?.value) || 0.05,
      audio_volume_ratio: parseFloat(document.querySelector('input[name="audio_volume_ratio"]')?.value) || 0.3,
      default_audio_track: document.querySelector('select[name="default_audio_track"]')?.value || null,
      auto_process: document.getElementById('auto-process')?.checked ?? true,
      auto_upload_enabled: document.getElementById('auto-upload-enabled')?.checked ?? false,
      auto_upload_rules: rules,
      // AI Caption
      ai_provider: document.querySelector('select[name="ai_provider"]')?.value || null,
      openai_api_key: document.querySelector('input[name="openai_api_key"]')?.value || '',
      gemini_api_key: document.querySelector('input[name="gemini_api_key"]')?.value || '',
      claude_api_key: document.querySelector('input[name="claude_api_key"]')?.value || '',
      deepseek_api_key: document.querySelector('input[name="deepseek_api_key"]')?.value || '',
      openrouter_api_key: document.querySelector('input[name="openrouter_api_key"]')?.value || '',
      groq_api_key: document.querySelector('input[name="groq_api_key"]')?.value || '',
      ai_caption_prompt: document.querySelector('textarea[name="ai_caption_prompt"]')?.value || '',
    };
    try {
      await api.put('/api/settings', data);
      alert('Settings saved!');
    } catch (e) {
      alert('Save failed: ' + e.message);
    }
  },

  async instagramLogout() {
    if (!confirm('Clear cached Instagram session?')) return;
    try {
      await api.del('/api/settings/instagram/login');
      App.navigate('#/settings');
    } catch (e) {
      alert('Logout failed: ' + e.message);
    }
  },

  async facebookLogout() {
    if (!confirm('Remove Facebook credentials?')) return;
    try {
      await api.del('/api/settings/facebook/login');
      App.navigate('#/settings');
    } catch (e) {
      alert('Logout failed: ' + e.message);
    }
  },

  async tiktokLogin() {
    const section = document.getElementById('tt-login-section');
    if (section) {
      section.innerHTML = '<p class="text-dim">Opening TikTok login in your browser... ⏳</p><p class="text-dim">Log in there, then wait — this page will refresh automatically.</p>';
    }
    try {
      await api.post('/api/settings/tiktok/login');
      App.navigate('#/settings');
    } catch (e) {
      if (section) {
        section.innerHTML =
          `<div class="alert alert-error">TikTok login failed: ${escapeHtml(e.message)}</div>
           <button class="btn" style="background:var(--surface2)" onclick="App.navigate('#/settings')">Try Again</button>`;
      }
    }
  },

  async tiktokLogout() {
    if (!confirm('Clear TikTok session cookies?')) return;
    try {
      await api.del('/api/settings/tiktok/login');
      App.navigate('#/settings');
    } catch (e) {
      alert('Logout failed: ' + e.message);
    }
  },

  async youtubeLogin() {
    const section = document.getElementById('yt-login-section');
    if (section) {
      section.innerHTML = '<p class="text-dim">Opening YouTube login in your browser... ⏳</p><p class="text-dim">Log in there, then wait — this page will refresh automatically.</p>';
    }
    try {
      await api.post('/api/settings/youtube/login');
      App.navigate('#/settings');
    } catch (e) {
      if (section) {
        section.innerHTML =
          `<div class="alert alert-error">YouTube login failed: ${escapeHtml(e.message)}</div>
           <button class="btn" style="background:var(--surface2)" onclick="App.navigate('#/settings')">Try Again</button>`;
      }
    }
  },

  async youtubeLogout() {
    if (!confirm('Clear YouTube session cookies?')) return;
    try {
      await api.del('/api/settings/youtube/login');
      App.navigate('#/settings');
    } catch (e) {
      alert('Logout failed: ' + e.message);
    }
  },

  async uploadTrack(input) {
    const file = input.files[0];
    if (!file) return;
    const form = new FormData();
    form.append('file', file);
    try {
      await api.upload('/api/audio/upload', form);
      App.navigate('#/settings');
    } catch (e) {
      alert('Upload failed: ' + e.message);
    }
  },

  async importCookies(prefix) {
    const textarea = document.getElementById(prefix + '-cookie-input');
    const statusDiv = document.getElementById(prefix + '-import-status');
    if (!textarea || !statusDiv) return;
    const cookiesJson = textarea.value.trim();
    if (!cookiesJson) { alert('Paste cookie JSON first'); return; }
    statusDiv.style.display = 'block';
    statusDiv.innerHTML = '<p class="text-dim">Importing... ⏳</p>';
    const platform = prefix === 'tt' ? 'tiktok' : 'youtube';
    try {
      const result = await api.post(`/api/settings/${platform}/cookies`, { cookies: cookiesJson });
      statusDiv.innerHTML = `<div class="alert alert-success" style="font-size:13px">✅ ${result.count} cookies imported!</div>`;
      setTimeout(() => App.navigate('#/settings'), 1500);
    } catch (e) {
      statusDiv.innerHTML = `<div class="alert alert-error" style="font-size:13px">❌ ${escapeHtml(e.message)}</div>`;
    }
  },

  async deleteTrack(filename) {
    if (!confirm(`Delete "${filename}"?`)) return;
    try {
      await api.del(`/api/audio/${encodeURIComponent(filename)}`);
      App.navigate('#/settings');
    } catch (e) {
      alert('Delete failed: ' + e.message);
    }
  }
};
