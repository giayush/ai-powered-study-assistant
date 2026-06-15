/**
 * Notifications & Toast System
 */

// ─── Toast Notifications ──────────────────────────────────────
let toastContainer = null;

function getToastContainer() {
  if (!toastContainer) {
    toastContainer = document.createElement('div');
    toastContainer.className = 'toast-container';
    toastContainer.id = 'toast-container';
    document.body.appendChild(toastContainer);
  }
  return toastContainer;
}

const TOAST_ICONS = {
  success: '✅',
  error:   '❌',
  warning: '⚠️',
  info:    'ℹ️',
};

export function showToast(message, type = 'info', duration = 4000) {
  const container = getToastContainer();
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.innerHTML = `
    <span class="toast-icon">${TOAST_ICONS[type] || 'ℹ️'}</span>
    <span class="toast-message">${message}</span>
  `;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.animation = 'slideInRight 0.3s ease reverse';
    toast.addEventListener('animationend', () => toast.remove(), { once: true });
  }, duration);
}

// ─── In-App Notifications ─────────────────────────────────────
export async function loadNotifications() {
  try {
    const { notificationsAPI } = await import('./api.js');
    const notifs = await notificationsAPI.list(20);
    renderNotificationDropdown(notifs);
    updateNotificationBadge(notifs.filter(n => !n.read).length);
  } catch (e) {
    console.warn('Failed to load notifications:', e.message);
  }
}

function updateNotificationBadge(count) {
  const dot = document.getElementById('notif-dot');
  const badge = document.getElementById('notif-badge');
  if (dot) dot.classList.toggle('hidden', count === 0);
  if (badge) badge.textContent = count > 0 ? count : '';
}

function renderNotificationDropdown(notifs) {
  const list = document.getElementById('notif-list');
  if (!list) return;

  if (notifs.length === 0) {
    list.innerHTML = `<div class="empty-state" style="padding: 32px 16px;">
      <div class="empty-icon">🔔</div>
      <p class="empty-title" style="font-size: 14px;">No notifications</p>
    </div>`;
    return;
  }

  list.innerHTML = notifs.slice(0, 10).map(n => `
    <div class="notif-item ${n.read ? '' : 'unread'}" data-id="${n.notification_id}">
      <div class="notif-icon">${getNotifIcon(n.type)}</div>
      <div class="notif-content">
        <div class="notif-title">${n.title}</div>
        <div class="notif-message">${n.message}</div>
        <div class="notif-time">${timeAgo(n.created_at)}</div>
      </div>
      ${!n.read ? '<div class="notif-unread-dot"></div>' : ''}
    </div>
  `).join('');

  list.querySelectorAll('.notif-item').forEach(item => {
    item.addEventListener('click', async () => {
      const id = item.dataset.id;
      item.classList.remove('unread');
      item.querySelector('.notif-unread-dot')?.remove();
      try {
        const { notificationsAPI } = await import('./api.js');
        await notificationsAPI.markRead(id);
        const dot = document.getElementById('notif-dot');
        const remaining = list.querySelectorAll('.notif-item.unread').length;
        updateNotificationBadge(remaining);
      } catch (_) {}
    });
  });
}

function getNotifIcon(type) {
  const icons = {
    upload: '📤', summary: '📝', quiz: '📊',
    quiz_complete: '🏆', flashcards: '🃏',
    announcement: '📢', default: '🔔'
  };
  return icons[type] || icons.default;
}

function timeAgo(isoString) {
  if (!isoString) return '';
  const date = new Date(isoString);
  const now = new Date();
  const diff = Math.floor((now - date) / 1000);
  if (diff < 60) return 'just now';
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

export { timeAgo };
