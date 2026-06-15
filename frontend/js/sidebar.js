/**
 * Shared Sidebar Component
 * Injects the sidebar HTML and initializes navigation.
 */

export function renderSidebar(activePage = '') {
  const sidebarHTML = `
    <button class="sidebar-toggle" id="sidebar-toggle" aria-label="Toggle sidebar">
      <svg width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
        <line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/>
      </svg>
    </button>
    <div class="sidebar-overlay" id="sidebar-overlay"></div>

    <aside class="sidebar" id="sidebar">
      <a href="dashboard.html" class="sidebar-logo">
        <div class="logo-icon">🎓</div>
        <div class="logo-text">
          <span class="logo-name">StudyAI</span>
          <span class="logo-tagline">AI Learning Assistant</span>
        </div>
      </a>

      <nav class="sidebar-nav">
        <span class="nav-section-label">Main</span>
        <a href="dashboard.html" class="nav-item" data-page="dashboard">
          <span class="nav-icon">🏠</span> Dashboard
        </a>

        <span class="nav-section-label">Notes</span>
        <a href="notes.html" class="nav-item" data-page="notes">
          <span class="nav-icon">📚</span> Notes Library
        </a>
        <a href="upload.html" class="nav-item" data-page="upload">
          <span class="nav-icon">📤</span> Upload Notes
        </a>

        <span class="nav-section-label">AI Tools</span>
        <a href="summary.html" class="nav-item" data-page="summary">
          <span class="nav-icon">📝</span> AI Summary
        </a>
        <a href="quiz.html" class="nav-item" data-page="quiz">
          <span class="nav-icon">📊</span> Quiz Generator
        </a>
        <a href="flashcards.html" class="nav-item" data-page="flashcards">
          <span class="nav-icon">🃏</span> Flashcards
        </a>
        <a href="chat.html" class="nav-item" data-page="chat">
          <span class="nav-icon">💬</span> AI Chat
        </a>

        <span class="nav-section-label">Insights</span>
        <a href="analytics.html" class="nav-item" data-page="analytics">
          <span class="nav-icon">📈</span> Progress
        </a>

        <span class="nav-section-label admin-only hidden">Admin</span>
        <a href="admin.html" class="nav-item admin-only hidden" data-page="admin">
          <span class="nav-icon">⚙️</span> Admin Panel
        </a>
      </nav>

      <div class="sidebar-footer">
        <div class="theme-toggle">
          <button class="theme-btn" data-theme="dark" onclick="setTheme('dark')">🌙 Dark</button>
          <button class="theme-btn" data-theme="light" onclick="setTheme('light')">☀️ Light</button>
        </div>
        <a href="profile.html" class="user-card">
          <div class="user-avatar" id="sidebar-avatar">?</div>
          <div class="user-info">
            <div class="user-name" id="sidebar-user-name">Loading...</div>
            <div class="user-role" id="sidebar-user-role">Student</div>
          </div>
        </a>
      </div>
    </aside>
  `;

  document.body.insertAdjacentHTML('afterbegin', sidebarHTML);

  // Set active nav
  const currentPage = window.location.pathname.split('/').pop().replace('.html', '');
  document.querySelectorAll('.nav-item[data-page]').forEach(item => {
    item.classList.toggle('active', item.dataset.page === (activePage || currentPage));
  });

  // Mobile toggle
  const toggle = document.getElementById('sidebar-toggle');
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebar-overlay');

  toggle?.addEventListener('click', () => {
    sidebar.classList.toggle('open');
    overlay.classList.toggle('visible');
  });

  overlay?.addEventListener('click', () => {
    sidebar.classList.remove('open');
    overlay.classList.remove('visible');
  });
}

// Render topbar
export function renderTopbar(title = '') {
  const topbarHTML = `
    <header class="topbar">
      <h2 class="topbar-title">${title}</h2>
      <div class="topbar-actions">
        <div style="position:relative;">
          <button class="notification-btn" id="notif-btn" aria-label="Notifications">
            🔔
            <span class="notification-dot hidden" id="notif-dot"></span>
          </button>
          <div class="notif-dropdown hidden" id="notif-dropdown" style="
            position: absolute; right: 0; top: calc(100% + 8px);
            background: var(--bg-card); border: 1px solid var(--border-color);
            border-radius: var(--radius-lg); width: 320px;
            box-shadow: var(--shadow-lg); z-index: 200; overflow: hidden;">
            <div style="padding: 16px 20px; border-bottom: 1px solid var(--border-color); display: flex; justify-content: space-between; align-items: center;">
              <span style="font-weight:700;">Notifications</span>
              <button onclick="markAllRead()" style="font-size:12px; color: var(--primary-light); background:none; border:none; cursor:pointer;">Mark all read</button>
            </div>
            <div id="notif-list" style="max-height: 340px; overflow-y: auto;"></div>
          </div>
        </div>
        <a href="profile.html" class="topbar-avatar" id="topbar-avatar" title="Profile">?</a>
        <button class="btn btn-ghost btn-sm" id="logout-btn">Logout</button>
      </div>
    </header>
  `;

  const mainContent = document.querySelector('.main-content');
  if (mainContent) mainContent.insertAdjacentHTML('afterbegin', topbarHTML);

  // Notification toggle
  const notifBtn = document.getElementById('notif-btn');
  const notifDropdown = document.getElementById('notif-dropdown');
  notifBtn?.addEventListener('click', (e) => {
    e.stopPropagation();
    notifDropdown.classList.toggle('hidden');
  });
  document.addEventListener('click', () => notifDropdown?.classList.add('hidden'));

  // Logout
  document.getElementById('logout-btn')?.addEventListener('click', async () => {
    const { logout } = await import('./auth.js');
    logout();
  });
}

// Notification styles
const notifStyles = document.createElement('style');
notifStyles.textContent = `
  .notif-item { display: flex; align-items: flex-start; gap: 12px; padding: 14px 20px; cursor: pointer; transition: background 0.15s; border-bottom: 1px solid var(--border-color); }
  .notif-item:last-child { border-bottom: none; }
  .notif-item:hover { background: var(--bg-card-hover); }
  .notif-item.unread { background: rgba(99,102,241,0.05); }
  .notif-icon { font-size: 20px; flex-shrink: 0; }
  .notif-title { font-size: 13px; font-weight: 600; color: var(--text-primary); }
  .notif-message { font-size: 12px; color: var(--text-secondary); margin-top: 2px; }
  .notif-time { font-size: 11px; color: var(--text-muted); margin-top: 4px; }
  .notif-unread-dot { width: 8px; height: 8px; background: var(--primary); border-radius: 50%; flex-shrink: 0; margin-top: 4px; }
`;
document.head.appendChild(notifStyles);
