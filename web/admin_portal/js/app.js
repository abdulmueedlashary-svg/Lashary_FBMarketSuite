// -------------------------------------------------------------
// LasharyAdminPortal — Next-Gen Enterprise Admin Controller
// Integrated with Firebase Auth, Firestore, Lucide SVG Icons,
// Real-Time UTC Clock, CSV Exporter, and Client Simulator
// -------------------------------------------------------------

import {
  auth,
  loginAdmin,
  logoutAdmin,
  subscribeAuthState,
  isAuthorizedAdmin
} from './firebase-config.js';

import {
  fetchAllUsers,
  activateDemo,
  extendSubscription,
  suspendUser,
  unsuspendUser,
  approveDevice,
  removeDevice,
  updatePlanSeats,
  deleteUser
} from './users.js';

import {
  safeDownloadUrl,
  fetchLatestBroadcast,
  publishBroadcast,
  toggleBroadcastActive
} from './broadcasts.js';

import {
  fetchAllCrashes,
  toggleCrashResolved,
  deleteCrashRecord
} from './telemetry.js';

import {
  estimateMonthlyRevenuePkr,
  fetchSupportThreads,
  fetchThreadMessages,
  sendSupportAdminReply,
  fetchOffersConfigCloud,
  saveOffersConfigCloud,
  fetchSelectorsConfigCloud,
  saveSelectorsConfigCloud,
  triggerJsonDownload
} from './admin-v24-modules.js';

// Application State
const state = {
  currentUser: null,
  users: [],
  filteredUsers: [],
  currentFilter: 'all',
  searchQuery: '',
  activeTab: 'users',
  selectedUser: null,
  broadcast: null,
  broadcastFormDirty: false,
  refreshTimer: null,
  telemetryData: [],
  telemetrySearch: ''
};

// UI Element References
const el = {
  authWrapper: document.getElementById('auth-wrapper'),
  loginForm: document.getElementById('login-form'),
  loginEmail: document.getElementById('login-email'),
  loginPassword: document.getElementById('login-password'),
  loginBtn: document.getElementById('btn-login'),
  loginError: document.getElementById('login-error-banner'),
  btnTogglePwd: document.getElementById('btn-toggle-pwd'),

  appContainer: document.getElementById('app-container'),
  sidebar: document.getElementById('sidebar'),
  mobileMenuBtn: document.getElementById('mobile-menu-btn'),
  navLinks: document.querySelectorAll('.nav-link'),
  tabPanes: document.querySelectorAll('.tab-pane'),
  breadcrumbCurrent: document.getElementById('breadcrumb-current'),
  btnRefresh: document.getElementById('btn-refresh'),

  adminEmailLabel: document.getElementById('admin-email-label'),
  adminAvatarLabel: document.getElementById('admin-avatar-label'),
  btnLogout: document.getElementById('btn-logout'),

  // KPIs
  kpiTotal: document.getElementById('kpi-total'),
  kpiActive: document.getElementById('kpi-active'),
  kpiPending: document.getElementById('kpi-pending'),
  kpiSuspended: document.getElementById('kpi-suspended'),
  kpiExpired: document.getElementById('kpi-expired'),

  // Search & Filter
  searchInput: document.getElementById('search-input'),
  searchClearBtn: document.getElementById('search-clear-btn'),
  pillBtns: document.querySelectorAll('.pill-btn'),
  btnExportCsv: document.getElementById('btn-export-csv'),
  userTableBody: document.getElementById('user-table-body'),
  userCountBadge: document.getElementById('user-count-badge'),

  // Modals
  modalOverlay: document.getElementById('modal-overlay'),
  modalTitle: document.getElementById('modal-title'),
  modalBody: document.getElementById('modal-body'),
  modalFooter: document.getElementById('modal-footer'),
  modalCloseBtn: document.getElementById('modal-close-btn'),

  // Broadcast Elements
  broadcastForm: document.getElementById('broadcast-form'),
  broadcastTitle: document.getElementById('bc-title'),
  broadcastType: document.getElementById('bc-type'),
  broadcastVersion: document.getElementById('bc-version'),
  broadcastUrl: document.getElementById('bc-url'),
  broadcastMessage: document.getElementById('bc-message'),
  broadcastMandatory: document.getElementById('bc-mandatory'),
  broadcastActive: document.getElementById('bc-active'),
  btnPublishBroadcast: document.getElementById('btn-publish-broadcast'),
  btnDiscardBroadcast: document.getElementById('btn-discard-broadcast'),
  broadcastLivePreview: document.getElementById('broadcast-live-preview'),
  btnToggleBroadcastActive: document.getElementById('btn-toggle-broadcast-active'),
  telemetryBroadcastStatus: document.getElementById('telemetry-broadcast-status'),

  toastContainer: document.getElementById('toast-container')
};

// -------------------------------------------------------------
// Lucide SVG Icon Helper
// -------------------------------------------------------------
function refreshIcons() {
  if (window.lucide && typeof window.lucide.createIcons === 'function') {
    try {
      window.lucide.createIcons();
    } catch (e) {
      console.warn('Lucide icon render warning:', e);
    }
  }
}

// -------------------------------------------------------------
// Real-Time UTC Clock
// -------------------------------------------------------------
function startUtcClock() {
  const clockText = document.getElementById('utc-clock-text');
  function tick() {
    if (!clockText) return;
    const now = new Date();
    const h = String(now.getUTCHours()).padStart(2, '0');
    const m = String(now.getUTCMinutes()).padStart(2, '0');
    const s = String(now.getUTCSeconds()).padStart(2, '0');
    clockText.textContent = `${h}:${m}:${s} UTC`;
  }
  tick();
  setInterval(tick, 1000);
}

// -------------------------------------------------------------
// Toast Notification Engine
// -------------------------------------------------------------
export function showToast(message, type = 'info') {
  if (!el.toastContainer) return;
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;

  const iconName = type === 'success' ? 'check-circle-2' : type === 'error' ? 'alert-circle' : 'info';

  toast.innerHTML = `
    <i data-lucide="${iconName}" style="width: 16px; height: 16px; flex-shrink: 0;"></i>
    <span style="flex: 1; font-size: 13px; line-height: 1.4;">${escapeHtml(message)}</span>
  `;

  el.toastContainer.appendChild(toast);
  refreshIcons();

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(30px)';
    toast.style.transition = 'all 0.25s ease';
    setTimeout(() => toast.remove(), 250);
  }, 4000);
}

function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

// -------------------------------------------------------------
// Copy-to-Clipboard Utility
// -------------------------------------------------------------
async function copyToClipboard(text, label = 'Text') {
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text);
    } else {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.left = '-9999px';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
    }
    showToast(`${label} copied to clipboard!`, 'success');
  } catch (err) {
    showToast('Failed to copy to clipboard', 'error');
  }
}

// -------------------------------------------------------------
// Auth Lifecycle & Sign-in Logic
// -------------------------------------------------------------
subscribeAuthState(async (user, errorMsg) => {
  if (user?.emailVerified === true && isAuthorizedAdmin(user.email)) {
    state.currentUser = user;
    el.authWrapper.style.display = 'none';
    el.appContainer.style.display = 'flex';
    el.adminEmailLabel.textContent = user.email;
    el.adminAvatarLabel.textContent = user.email.charAt(0).toUpperCase();

    // Initialize clock and icons
    refreshIcons();
    await refreshData();
    startAutoRefresh();
  } else {
    state.currentUser = null;
    el.authWrapper.style.display = 'flex';
    el.appContainer.style.display = 'none';
    stopAutoRefresh();
    refreshIcons();
    if (errorMsg) {
      showLoginError(errorMsg);
    }
  }
});

function showLoginError(msg) {
  el.loginError.textContent = msg;
  el.loginError.style.display = 'block';
}

function hideLoginError() {
  el.loginError.style.display = 'none';
}

// Show/Hide Password Toggle
if (el.btnTogglePwd && el.loginPassword) {
  el.btnTogglePwd.addEventListener('click', () => {
    const isPassword = el.loginPassword.type === 'password';
    el.loginPassword.type = isPassword ? 'text' : 'password';
    el.btnTogglePwd.innerHTML = isPassword
      ? '<i data-lucide="eye-off" style="width: 16px; height: 16px;"></i>'
      : '<i data-lucide="eye" style="width: 16px; height: 16px;"></i>';
    refreshIcons();
  });
}

// Quick Admin Email Selection Chips
document.querySelectorAll('.admin-chip-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const email = btn.getAttribute('data-email');
    if (email && el.loginEmail) {
      el.loginEmail.value = email;
      if (el.loginPassword) el.loginPassword.focus();
    }
  });
});

if (el.loginForm) {
  el.loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    hideLoginError();

    const email = el.loginEmail.value.trim();
    const password = el.loginPassword.value;

    if (!email || !password) {
      showLoginError('Please enter both email and password.');
      return;
    }

    el.loginBtn.disabled = true;
    el.loginBtn.innerHTML = `
      <i data-lucide="loader" class="spinning" style="width: 15px; height: 15px;"></i>
      <span>Authenticating...</span>
    `;
    refreshIcons();

    try {
      await loginAdmin(email, password);
      showToast('Welcome to LasharyAdminPortal.', 'success');
    } catch (err) {
      console.error('Login error:', err);
      let msg = 'Authentication failed.';
      if (err.message && err.message.includes('not an authorized administrator')) {
        msg = 'Access Denied: This account is not an authorized administrator.';
      } else if (err.code === 'auth/invalid-credential' || (err.message && err.message.includes('INVALID_LOGIN_CREDENTIALS'))) {
        msg = 'Invalid email or master password.';
      } else if (err.code === 'auth/too-many-requests') {
        msg = 'Too many failed login attempts. Please wait a moment.';
      } else {
        msg = err.message || 'Login failed.';
      }
      showLoginError(msg);
    } finally {
      el.loginBtn.disabled = false;
      el.loginBtn.innerHTML = `
        <i data-lucide="lock" style="width: 15px; height: 15px;"></i>
        <span>Sign in to Admin Portal</span>
      `;
      refreshIcons();
    }
  });
}

if (el.btnLogout) {
  el.btnLogout.addEventListener('click', async () => {
    try {
      await logoutAdmin();
      showToast('Signed out of admin session.', 'info');
    } catch (err) {
      showToast('Error signing out: ' + err.message, 'error');
    }
  });
}

// -------------------------------------------------------------
// Tab Switching & Navigation
// -------------------------------------------------------------
el.navLinks.forEach((link) => {
  link.addEventListener('click', (e) => {
    e.preventDefault();
    const tabName = link.getAttribute('data-tab');
    switchTab(tabName);
    if (window.innerWidth <= 768 && el.sidebar) {
      el.sidebar.classList.remove('mobile-open');
    }
  });
});

if (el.mobileMenuBtn && el.sidebar) {
  el.mobileMenuBtn.addEventListener('click', () => {
    el.sidebar.classList.toggle('mobile-open');
  });
}

function switchTab(tabName) {
  state.activeTab = tabName;
  el.navLinks.forEach((l) => {
    if (l.getAttribute('data-tab') === tabName) {
      l.classList.add('active');
    } else {
      l.classList.remove('active');
    }
  });

  el.tabPanes.forEach((p) => {
    if (p.id === `tab-${tabName}`) {
      p.classList.add('active');
    } else {
      p.classList.remove('active');
    }
  });

  const titles = {
    overview: 'Executive Overview',
    users: 'Users & Subscriptions',
    broadcasts: 'In-App Broadcasts',
    telemetry: 'Live Crash & Diagnostics Radar',
    settings: 'System & Security'
  };

  if (el.breadcrumbCurrent) {
    el.breadcrumbCurrent.textContent = titles[tabName] || 'Admin Portal';
  }

  if (tabName === 'broadcasts') {
    loadBroadcastData();
  } else if (tabName === 'telemetry') {
    loadTelemetryData();
  }

  refreshIcons();
}

// Quick navigation from Overview cards
const btnQuickUsers = document.getElementById('btn-quick-manage-users');
if (btnQuickUsers) btnQuickUsers.addEventListener('click', () => switchTab('users'));
const btnQuickBroadcasts = document.getElementById('btn-quick-manage-broadcasts');
if (btnQuickBroadcasts) btnQuickBroadcasts.addEventListener('click', () => switchTab('broadcasts'));

// -------------------------------------------------------------
// Data Fetch & Sync
// -------------------------------------------------------------
async function refreshData() {
  if (el.btnRefresh) el.btnRefresh.classList.add('spinning');
  try {
    const users = await fetchAllUsers();
    state.users = users;
    applyFilterAndSearch();
    updateKPIs();
    await loadBroadcastData();
  } catch (err) {
    console.error('Fetch error:', err);
    showToast('Failed to sync data: ' + err.message, 'error');
  } finally {
    if (el.btnRefresh) el.btnRefresh.classList.remove('spinning');
    refreshIcons();
  }
}

if (el.btnRefresh) {
  el.btnRefresh.addEventListener('click', () => {
    refreshData();
    showToast('Syncing latest records from Firebase...', 'info');
  });
}

function startAutoRefresh() {
  stopAutoRefresh();
  state.refreshTimer = setInterval(() => {
    refreshData();
  }, 30000);
}

function stopAutoRefresh() {
  if (state.refreshTimer) {
    clearInterval(state.refreshTimer);
    state.refreshTimer = null;
  }
}

// -------------------------------------------------------------
// KPIs, Counters & Badges
// -------------------------------------------------------------
function updateKPIs() {
  const total = state.users.length;
  let active = 0;
  let pending = 0;
  let suspended = 0;
  let expired = 0;

  const now = Date.now();

  state.users.forEach((u) => {
    if (u.status === 'suspended') {
      suspended++;
    } else if (u.status === 'pending') {
      pending++;
    } else if (u.expiresAt && new Date(u.expiresAt).getTime() < now) {
      expired++;
    } else {
      active++;
    }
  });

  if (el.kpiTotal) el.kpiTotal.textContent = total;
  if (el.kpiActive) el.kpiActive.textContent = active;
  if (el.kpiPending) el.kpiPending.textContent = pending;
  if (el.kpiSuspended) el.kpiSuspended.textContent = suspended;
  if (el.kpiExpired) el.kpiExpired.textContent = expired;
  if (el.userCountBadge) el.userCountBadge.textContent = `${total} accounts`;

  const totalSub = document.getElementById('kpi-total-sub');
  const activeSub = document.getElementById('kpi-active-sub');
  const pendingSub = document.getElementById('kpi-pending-sub');
  const suspendedSub = document.getElementById('kpi-suspended-sub');
  if (totalSub) totalSub.textContent = total;
  if (activeSub) activeSub.textContent = active;
  if (pendingSub) pendingSub.textContent = pending;
  if (suspendedSub) suspendedSub.textContent = suspended;

  // Update Filter Pill Counters
  const pillCntAll = document.getElementById('pill-cnt-all');
  const pillCntActive = document.getElementById('pill-cnt-active');
  const pillCntPending = document.getElementById('pill-cnt-pending');
  const pillCntSuspended = document.getElementById('pill-cnt-suspended');
  const pillCntExpired = document.getElementById('pill-cnt-expired');
  if (pillCntAll) pillCntAll.textContent = total;
  if (pillCntActive) pillCntActive.textContent = active;
  if (pillCntPending) pillCntPending.textContent = pending;
  if (pillCntSuspended) pillCntSuspended.textContent = suspended;
  if (pillCntExpired) pillCntExpired.textContent = expired;
}

// -------------------------------------------------------------
// Filter & Search Logic
// -------------------------------------------------------------
el.pillBtns.forEach((btn) => {
  btn.addEventListener('click', () => {
    el.pillBtns.forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    state.currentFilter = btn.getAttribute('data-filter');
    applyFilterAndSearch();
  });
});

if (el.searchInput) {
  el.searchInput.addEventListener('input', (e) => {
    state.searchQuery = e.target.value.toLowerCase().trim();
    if (el.searchClearBtn) {
      el.searchClearBtn.style.display = state.searchQuery ? 'block' : 'none';
    }
    applyFilterAndSearch();
  });
}

if (el.searchClearBtn && el.searchInput) {
  el.searchClearBtn.addEventListener('click', () => {
    el.searchInput.value = '';
    state.searchQuery = '';
    el.searchClearBtn.style.display = 'none';
    applyFilterAndSearch();
    el.searchInput.focus();
  });
}

// Global Keyboard Shortcuts (Ctrl+K to search, Esc to close modal)
window.addEventListener('keydown', (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
    if (state.activeTab !== 'users') {
      switchTab('users');
    }
    if (el.searchInput) {
      e.preventDefault();
      el.searchInput.focus();
      el.searchInput.select();
    }
  }
  if (e.key === 'Escape' && el.modalOverlay && el.modalOverlay.classList.contains('active')) {
    closeModal();
  }
});

function applyFilterAndSearch() {
  const query = state.searchQuery;
  const filter = state.currentFilter;
  const now = Date.now();

  state.filteredUsers = state.users.filter((user) => {
    const isSusp = user.status === 'suspended';
    const isPend = user.status === 'pending';
    const isExp = Boolean(user.expiresAt && new Date(user.expiresAt).getTime() < now);
    const isAct = !isSusp && !isPend && !isExp;

    if (filter === 'active' && !isAct) return false;
    if (filter === 'pending' && !isPend) return false;
    if (filter === 'suspended' && !isSusp) return false;
    if (filter === 'expired' && !isExp) return false;

    if (query) {
      const emailMatch = (user.email || '').toLowerCase().includes(query);
      const nameMatch = (user.displayName || '').toLowerCase().includes(query);
      const uidMatch = (user.uid || '').toLowerCase().includes(query);
      const hwidMatch = (user.authorizedDeviceIds || []).some(h => h.toLowerCase().includes(query));
      if (!emailMatch && !nameMatch && !uidMatch && !hwidMatch) {
        return false;
      }
    }

    return true;
  });

  renderUserTable();
}

// -------------------------------------------------------------
// Relative Expiry Formatter
// -------------------------------------------------------------
function getRelativeExpiry(expiresAt) {
  if (!expiresAt) return { display: 'No Expiry (Lifetime)', sub: 'Never expires' };
  try {
    const expTime = new Date(expiresAt).getTime();
    if (isNaN(expTime)) return { display: expiresAt, sub: '' };
    const dateFormatted = new Date(expiresAt).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric'
    });

    const diffMs = expTime - Date.now();
    const diffDays = Math.round(diffMs / (1000 * 60 * 60 * 24));
    const diffHours = Math.round(diffMs / (1000 * 60 * 60));

    if (diffMs < 0) {
      const absDays = Math.abs(diffDays);
      return {
        display: dateFormatted,
        sub: absDays === 0 ? 'Expired today' : `Expired ${absDays}d ago`,
        isExpired: true
      };
    }

    if (diffHours < 48) {
      return {
        display: dateFormatted,
        sub: `${diffHours}h remaining`,
        isUrgent: true
      };
    }

    return {
      display: dateFormatted,
      sub: `${diffDays} days left`
    };
  } catch (e) {
    return { display: expiresAt, sub: '' };
  }
}

// -------------------------------------------------------------
// User Table Rendering
// -------------------------------------------------------------
function renderUserTable() {
  if (!el.userTableBody) return;
  el.userTableBody.innerHTML = '';

  if (state.filteredUsers.length === 0) {
    el.userTableBody.innerHTML = `
      <tr>
        <td colspan="6" style="text-align: center; padding: 48px 20px;">
          <div style="display: flex; flex-direction: column; align-items: center; gap: 10px; color: var(--text-muted);">
            <i data-lucide="user-x" style="width: 36px; height: 36px; color: var(--text-dim);"></i>
            <span style="font-size: 14px; font-weight: 600; color: var(--text-secondary);">No accounts found</span>
            <span style="font-size: 12px; max-width: 320px;">No registered accounts match "${escapeHtml(state.searchQuery)}" with filter "${escapeHtml(state.currentFilter)}".</span>
          </div>
        </td>
      </tr>
    `;
    refreshIcons();
    return;
  }

  const now = Date.now();

  state.filteredUsers.forEach((user) => {
    const isSusp = user.status === 'suspended';
    const isPend = user.status === 'pending';
    const isExp = Boolean(user.expiresAt && new Date(user.expiresAt).getTime() < now);

    let statusKey = 'active';
    let badgeClass = 'badge-active';
    let badgeText = 'Active';
    if (isSusp) {
      statusKey = 'suspended';
      badgeClass = 'badge-suspended';
      badgeText = 'Suspended';
    } else if (isPend) {
      statusKey = 'pending';
      badgeClass = 'badge-pending';
      badgeText = 'Pending';
    } else if (isExp) {
      statusKey = 'expired';
      badgeClass = 'badge-expired';
      badgeText = 'Expired';
    }

    const expiryInfo = getRelativeExpiry(user.expiresAt);
    const initial = (user.displayName || user.email || 'U').charAt(0).toUpperCase();
    const deviceCount = (user.authorizedDeviceIds || []).length;
    const planText = typeof user.plan === 'object' ? (user.plan.name || user.plan.id || 'Standard') : (user.plan || 'Standard');

    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>
        <div class="user-info-row">
          <div class="user-avatar-circle">
            ${escapeHtml(initial)}
            <span class="user-status-dot-inline ${statusKey}"></span>
          </div>
          <div class="user-text-meta">
            <span class="user-name-line">${escapeHtml(user.displayName || user.email.split('@')[0])}</span>
            <span class="user-email-line">${escapeHtml(user.email)}</span>
            <span class="user-uid-chip copy-chip" data-copy="${escapeHtml(user.uid)}" title="Click to copy UID">
              <i data-lucide="copy" style="width: 10px; height: 10px;"></i>
              <span>${escapeHtml(user.uid.substring(0, 16))}...</span>
            </span>
          </div>
        </div>
      </td>
      <td>
        <span class="badge ${badgeClass}">
          <span class="badge-dot"></span>
          ${badgeText}
        </span>
        ${isSusp && user.suspensionReason
          ? `<div class="suspension-preview-box" title="${escapeHtml(user.suspensionReason)}">
               <i data-lucide="alert-triangle" style="width: 12px; height: 12px; flex-shrink: 0;"></i>
               <span>${escapeHtml(user.suspensionReason)}</span>
             </div>`
          : ''
        }
      </td>
      <td>
        <span class="plan-pill">
          <span>${escapeHtml(planText)}</span>
          <span class="seat-pill-count">${user.seatLimit || 1} seat${(user.seatLimit || 1) > 1 ? 's' : ''}</span>
        </span>
      </td>
      <td>
        <div class="expiry-wrap">
          <span class="expiry-date-text num">${escapeHtml(expiryInfo.display)}</span>
          <span class="expiry-relative-text" style="${expiryInfo.isExpired ? 'color: var(--accent-rose);' : expiryInfo.isUrgent ? 'color: var(--accent-amber);' : ''}">
            ${escapeHtml(expiryInfo.sub)}
          </span>
        </div>
      </td>
      <td>
        <button class="btn-hwid-chip" data-action="hwid" data-uid="${escapeHtml(user.uid)}" title="Inspect &amp; manage authorized devices">
          <i data-lucide="laptop" style="width: 12px; height: 12px;"></i>
          <span>${deviceCount} device${deviceCount !== 1 ? 's' : ''}</span>
        </button>
      </td>
      <td>
        <div class="actions-cell">
          <button class="btn-action demo" title="Activate 24h Free Demo License" data-action="demo" data-uid="${escapeHtml(user.uid)}">
            <i data-lucide="zap"></i>
            <span>Demo</span>
          </button>
          <button class="btn-action extend" title="Extend Subscription Validity" data-action="extend" data-uid="${escapeHtml(user.uid)}">
            <i data-lucide="calendar-plus"></i>
            <span>Extend</span>
          </button>
          ${isSusp
            ? `<button class="btn-action unsuspend" title="Lift Suspension &amp; Restore Access" data-action="unsuspend" data-uid="${escapeHtml(user.uid)}">
                 <i data-lucide="shield-check"></i>
                 <span>Restore</span>
               </button>`
            : `<button class="btn-action suspend" title="Lock Account with Mandatory Suspension Cause" data-action="suspend" data-uid="${escapeHtml(user.uid)}">
                 <i data-lucide="shield-ban"></i>
                 <span>Suspend</span>
               </button>`
          }
          <button class="btn-action" title="Configure Plan &amp; Device Seat Limits" data-action="plan" data-uid="${escapeHtml(user.uid)}">
            <i data-lucide="sliders"></i>
            <span>Plan</span>
          </button>
          <button class="btn-action delete" title="Permanently Delete Account Document" data-action="delete" data-uid="${escapeHtml(user.uid)}">
            <i data-lucide="trash-2"></i>
          </button>
        </div>
      </td>
    `;

    el.userTableBody.appendChild(tr);
  });

  // Attach Action Button Handlers
  el.userTableBody.querySelectorAll('[data-action]').forEach((btn) => {
    btn.addEventListener('click', (e) => {
      e.stopPropagation();
      const action = btn.getAttribute('data-action');
      const uid = btn.getAttribute('data-uid');
      handleUserAction(action, uid);
    });
  });

  // Attach Copy Handlers
  el.userTableBody.querySelectorAll('.copy-chip').forEach((chip) => {
    chip.addEventListener('click', (e) => {
      e.stopPropagation();
      const text = chip.getAttribute('data-copy');
      if (text) copyToClipboard(text, 'User UID');
    });
  });

  refreshIcons();
}

// -------------------------------------------------------------
// CSV Export Handler
// -------------------------------------------------------------
function exportUsersToCSV() {
  const dataset = state.filteredUsers.length > 0 ? state.filteredUsers : state.users;
  if (dataset.length === 0) {
    showToast('No user records to export.', 'info');
    return;
  }

  const headers = [
    'UID',
    'Email',
    'DisplayName',
    'Status',
    'SuspensionReason',
    'Plan',
    'SeatLimit',
    'ExpiresAt',
    'CreatedAt',
    'DevicesCount',
    'AuthorizedDeviceIds'
  ];

  const rows = dataset.map((u) => {
    const planName = typeof u.plan === 'object' ? (u.plan.name || u.plan.id || '') : (u.plan || '');
    const devices = (u.authorizedDeviceIds || []).join('; ');

    return [
      u.uid || '',
      u.email || '',
      u.displayName || '',
      u.status || 'active',
      u.suspensionReason || '',
      planName,
      u.seatLimit || 1,
      u.expiresAt || '',
      u.createdAt || '',
      (u.authorizedDeviceIds || []).length,
      devices
    ].map((val) => {
      const sanitized = String(val).replace(/"/g, '""');
      return `"${sanitized}"`;
    }).join(',');
  });

  const csvContent = '\uFEFF' + [headers.join(','), ...rows].join('\r\n');
  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  const today = new Date().toISOString().split('T')[0];
  link.href = url;
  link.setAttribute('download', `Lashary_Accounts_${today}.csv`);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);

  showToast(`Exported ${dataset.length} user records to CSV.`, 'success');
}

if (el.btnExportCsv) {
  el.btnExportCsv.addEventListener('click', exportUsersToCSV);
}

// -------------------------------------------------------------
// User Modal Actions
// -------------------------------------------------------------
function handleUserAction(action, uid) {
  const user = state.users.find(u => u.uid === uid);
  if (!user) return;
  state.selectedUser = user;

  switch (action) {
    case 'demo':
      openDemoModal(user);
      break;
    case 'extend':
      openExtendModal(user);
      break;
    case 'suspend':
      openSuspendModal(user);
      break;
    case 'unsuspend':
      openUnsuspendModal(user);
      break;
    case 'hwid':
      openHwidModal(user);
      break;
    case 'plan':
      openPlanModal(user);
      break;
    case 'delete':
      openDeleteModal(user);
      break;
  }
}

function openModal(title, bodyHtml, footerHtml) {
  el.modalTitle.innerHTML = title;
  el.modalBody.innerHTML = bodyHtml;
  el.modalFooter.innerHTML = footerHtml;
  el.modalOverlay.classList.add('active');
  refreshIcons();
}

function closeModal() {
  el.modalOverlay.classList.remove('active');
}

if (el.modalCloseBtn) el.modalCloseBtn.addEventListener('click', closeModal);
if (el.modalOverlay) {
  el.modalOverlay.addEventListener('click', (e) => {
    if (e.target === el.modalOverlay) {
      closeModal();
    }
  });
}

// 1. Demo Modal
function openDemoModal(user) {
  const body = `
    <p style="color:var(--text-secondary); margin-bottom:16px; font-size:13px;">
      Instantly activate a complimentary trial license for <strong>${escapeHtml(user.email)}</strong>.
    </p>
    <div class="form-group">
      <label class="form-label">Select Demo Duration:</label>
      <select id="modal-demo-hours" class="form-select">
        <option value="12">12 Hours</option>
        <option value="24" selected>24 Hours (Standard Free Trial)</option>
        <option value="48">48 Hours (2 Days Extended)</option>
        <option value="72">72 Hours (3 Days)</option>
      </select>
    </div>
  `;

  const footer = `
    <button class="btn-secondary" id="modal-btn-cancel">Cancel</button>
    <button class="btn-primary" id="modal-btn-confirm-demo">
      <i data-lucide="zap" style="width: 14px; height: 14px;"></i>
      <span>Activate Demo</span>
    </button>
  `;

  openModal(`
    <div style="display:flex; align-items:center; gap:8px;">
      <i data-lucide="zap" style="width: 18px; height: 18px; color: var(--accent-amber);"></i>
      <span>Quick Demo Activation</span>
    </div>
  `, body, footer);

  document.getElementById('modal-btn-cancel').addEventListener('click', closeModal);
  document.getElementById('modal-btn-confirm-demo').addEventListener('click', async () => {
    const hours = parseInt(document.getElementById('modal-demo-hours').value, 10);
    closeModal();
    try {
      await activateDemo(user.uid, hours);
      showToast(`Activated ${hours}h trial for ${user.email}`, 'success');
      await refreshData();
    } catch (err) {
      showToast('Error activating demo: ' + err.message, 'error');
    }
  });
}

// 2. Extend Modal
function openExtendModal(user) {
  const body = `
    <p style="color:var(--text-secondary); margin-bottom:16px; font-size:13px;">
      Extend subscription validity for <strong>${escapeHtml(user.email)}</strong>.
    </p>
    <div class="form-group">
      <label class="form-label">Select Period to Add:</label>
      <select id="modal-extend-days" class="form-select">
        <option value="7">+7 Days (1 Week)</option>
        <option value="14">+14 Days (2 Weeks)</option>
        <option value="30" selected>+30 Days (1 Month Standard)</option>
        <option value="60">+60 Days (2 Months)</option>
        <option value="90">+90 Days (Quarterly)</option>
        <option value="180">+180 Days (Half Year)</option>
        <option value="365">+365 Days (1 Year Full)</option>
      </select>
    </div>
  `;

  const footer = `
    <button class="btn-secondary" id="modal-btn-cancel">Cancel</button>
    <button class="btn-primary" id="modal-btn-confirm-extend">
      <i data-lucide="calendar-plus" style="width: 14px; height: 14px;"></i>
      <span>Save Extension</span>
    </button>
  `;

  openModal(`
    <div style="display:flex; align-items:center; gap:8px;">
      <i data-lucide="calendar-plus" style="width: 18px; height: 18px; color: var(--accent-emerald);"></i>
      <span>Extend Subscription</span>
    </div>
  `, body, footer);

  document.getElementById('modal-btn-cancel').addEventListener('click', closeModal);
  document.getElementById('modal-btn-confirm-extend').addEventListener('click', async () => {
    const days = parseInt(document.getElementById('modal-extend-days').value, 10);
    closeModal();
    try {
      const res = await extendSubscription(user.uid, days);
      showToast(`Added ${days} days to ${user.email}. New expiry: ${res.expiresAt.split('T')[0]}`, 'success');
      await refreshData();
    } catch (err) {
      showToast('Error extending subscription: ' + err.message, 'error');
    }
  });
}

// 3. Suspend Modal (MANDATORY CAUSE MODAL)
function openSuspendModal(user) {
  const body = `
    <div style="padding:12px 14px; background:rgba(225,29,72,0.08); border:1px solid rgba(225,29,72,0.25); border-radius:var(--radius-sm); margin-bottom:16px;">
      <p style="font-size:12px; color:#FB7185; line-height:1.45; display:flex; align-items:flex-start; gap:8px;">
        <i data-lucide="alert-triangle" style="width:16px; height:16px; flex-shrink:0; margin-top:2px;"></i>
        <span><strong>Desktop Enforcement Notice:</strong> When suspended, the Lashary FBMarketSuite desktop client locks access immediately and displays this exact reason prominently inside the red suspension dialog.</span>
      </p>
    </div>
    <div class="form-group">
      <label class="form-label">Target Account:</label>
      <input type="text" class="form-input" value="${escapeHtml(user.email)}" disabled />
    </div>
    <div class="form-group">
      <label class="form-label">Mandatory Suspension Cause: <span style="color:#FB7185;">*</span></label>
      <textarea id="modal-suspend-reason" class="form-textarea" placeholder="e.g. Disputed transaction, Terms of service violation, Unrecognized hardware device activity, or Expired subscription payment."></textarea>
      <div class="form-help">Be clear and descriptive. The customer will read this message when launching the application.</div>
    </div>
  `;

  const footer = `
    <button class="btn-secondary" id="modal-btn-cancel">Cancel</button>
    <button class="btn-danger" id="modal-btn-confirm-suspend">
      <i data-lucide="shield-ban" style="width: 14px; height: 14px;"></i>
      <span>Confirm Suspension</span>
    </button>
  `;

  openModal(`
    <div style="display:flex; align-items:center; gap:8px;">
      <i data-lucide="shield-alert" style="width: 18px; height: 18px; color: var(--accent-rose);"></i>
      <span>Suspend Account with Mandatory Cause</span>
    </div>
  `, body, footer);

  document.getElementById('modal-btn-cancel').addEventListener('click', closeModal);
  document.getElementById('modal-btn-confirm-suspend').addEventListener('click', async () => {
    const reason = document.getElementById('modal-suspend-reason').value.trim();
    if (!reason) {
      alert('You must enter a suspension cause/reason for this account.');
      return;
    }
    closeModal();
    try {
      await suspendUser(user.uid, reason);
      showToast(`Account suspended. Cause: "${reason}"`, 'success');
      await refreshData();
    } catch (err) {
      showToast('Error suspending account: ' + err.message, 'error');
    }
  });
}

// 4. Unsuspend Modal
function openUnsuspendModal(user) {
  const body = `
    <p style="color:var(--text-secondary); margin-bottom:16px; font-size:13px;">
      Are you sure you want to lift the suspension for <strong>${escapeHtml(user.email)}</strong>?
    </p>
    <div style="padding:12px; background:var(--bg-surface); border:1px solid var(--border-card); border-radius:var(--radius-sm); font-size:12px; color:var(--text-muted);">
      Previous suspension cause: <em style="color:var(--text-primary); font-weight:600;">${escapeHtml(user.suspensionReason || 'None specified')}</em>
    </div>
  `;

  const footer = `
    <button class="btn-secondary" id="modal-btn-cancel">Cancel</button>
    <button class="btn-primary" id="modal-btn-confirm-unsuspend">
      <i data-lucide="shield-check" style="width: 14px; height: 14px;"></i>
      <span>Reactivate Account</span>
    </button>
  `;

  openModal(`
    <div style="display:flex; align-items:center; gap:8px;">
      <i data-lucide="shield-check" style="width: 18px; height: 18px; color: var(--accent-emerald);"></i>
      <span>Unsuspend &amp; Reactivate Account</span>
    </div>
  `, body, footer);

  document.getElementById('modal-btn-cancel').addEventListener('click', closeModal);
  document.getElementById('modal-btn-confirm-unsuspend').addEventListener('click', async () => {
    closeModal();
    try {
      await unsuspendUser(user.uid);
      showToast(`Account reactivated for ${user.email}.`, 'success');
      await refreshData();
    } catch (err) {
      showToast('Error reactivating account: ' + err.message, 'error');
    }
  });
}

// 5. HWID Management Modal
function openHwidModal(user) {
  const devices = user.authorizedDeviceIds || [];
  const listHtml = devices.length === 0
    ? '<p style="color:var(--text-muted); font-size:12px; padding:12px; text-align:center;">No authorized hardware devices registered yet.</p>'
    : devices.map((hwid) => `
        <div style="display:flex; align-items:center; justify-content:space-between; padding:9px 12px; background:var(--bg-surface); border:1px solid var(--border-card); border-radius:var(--radius-sm); margin-bottom:8px;">
          <div style="display:flex; align-items:center; gap:8px;">
            <i data-lucide="laptop" style="width:14px; height:14px; color:var(--accent-sky-light);"></i>
            <code style="font-size:12px; color:var(--accent-sky-light); font-family:var(--font-mono);">${escapeHtml(hwid)}</code>
          </div>
          <div style="display:flex; align-items:center; gap:6px;">
            <button class="btn-action copy-hwid-btn" data-copy-hwid="${escapeHtml(hwid)}" title="Copy HWID" style="padding:4px 8px;">
              <i data-lucide="copy" style="width:12px; height:12px;"></i>
            </button>
            <button class="btn-action delete" data-rm-hwid="${escapeHtml(hwid)}" title="Revoke Device" style="padding:4px 8px;">
              <i data-lucide="trash-2" style="width:12px; height:12px;"></i>
            </button>
          </div>
        </div>
      `).join('');

  const body = `
    <div style="margin-bottom:16px;">
      <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:8px;">
        <label class="form-label" style="margin-bottom:0;">Authorized Devices for ${escapeHtml(user.email)}:</label>
        <span style="font-size:11px; color:var(--text-muted);">${devices.length} registered</span>
      </div>
      <div id="hwid-list-box" style="max-height:180px; overflow-y:auto;">
        ${listHtml}
      </div>
    </div>
    <div class="form-group" style="margin-top:16px; padding-top:14px; border-top:1px solid var(--border-divider);">
      <label class="form-label">Authorize HWID Manually:</label>
      <div style="display:flex; gap:8px;">
        <input type="text" id="modal-new-hwid" class="form-input" placeholder="LFM-XXXXXXXXXXXXXXXX" />
        <button class="btn-secondary" id="modal-btn-add-hwid" style="white-space:nowrap; display:flex; align-items:center; gap:5px;">
          <i data-lucide="plus" style="width:14px; height:14px;"></i>
          <span>Add</span>
        </button>
      </div>
    </div>
  `;

  const footer = `
    <button class="btn-primary" id="modal-btn-done">Done</button>
  `;

  openModal(`
    <div style="display:flex; align-items:center; gap:8px;">
      <i data-lucide="laptop" style="width: 18px; height: 18px; color: var(--accent-sky-light);"></i>
      <span>Hardware Device Management (HWID)</span>
    </div>
  `, body, footer);

  document.getElementById('modal-btn-done').addEventListener('click', closeModal);

  // Add HWID button
  document.getElementById('modal-btn-add-hwid').addEventListener('click', async () => {
    const newHwid = document.getElementById('modal-new-hwid').value.trim();
    if (!newHwid) return;
    try {
      await approveDevice(user.uid, newHwid);
      showToast(`Added device ${newHwid}`, 'success');
      await refreshData();
      const updated = state.users.find(u => u.uid === user.uid);
      if (updated) openHwidModal(updated);
    } catch (err) {
      showToast('Error adding device: ' + err.message, 'error');
    }
  });

  // Remove HWID buttons
  document.querySelectorAll('[data-rm-hwid]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const hwid = btn.getAttribute('data-rm-hwid');
      if (confirm(`Remove hardware device ${hwid}?`)) {
        try {
          await removeDevice(user.uid, hwid);
          showToast(`Revoked device ${hwid}`, 'info');
          await refreshData();
          const updated = state.users.find(u => u.uid === user.uid);
          if (updated) openHwidModal(updated);
        } catch (err) {
          showToast('Error removing device: ' + err.message, 'error');
        }
      }
    });
  });

  // Copy HWID buttons
  document.querySelectorAll('[data-copy-hwid]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const hwid = btn.getAttribute('data-copy-hwid');
      if (hwid) copyToClipboard(hwid, 'HWID');
    });
  });
}

// 6. Plan & Seats Modal
function openPlanModal(user) {
  const planVal = typeof user.plan === 'object' ? (user.plan.name || user.plan.id || 'Starter') : (user.plan || 'Starter');
  const body = `
    <p style="color:var(--text-secondary); margin-bottom:16px; font-size:13px;">
      Adjust plan tier and allowed device seat limit for <strong>${escapeHtml(user.email)}</strong>. All tiers grant <strong>Unlimited Facebook Accounts</strong>.
    </p>
    <div class="form-group">
      <label class="form-label">Plan Tier (MarketDesk v2.5.0 Ladder):</label>
      <select id="modal-plan-select" class="form-select">
        <option value="Go" ${planVal.toLowerCase() === 'go' || planVal.includes('Starter') || planVal.includes('Solo') ? 'selected' : ''}>Go — Rs. 999/mo · $5 (1 PC Seat, 2 Workers)</option>
        <option value="Pro" ${planVal.toLowerCase() === 'pro' || planVal.includes('Growth') ? 'selected' : ''}>Pro (Most Popular) — Rs. 2,499/mo · $14 (2 PC Seats, 5 Workers)</option>
        <option value="Pro+" ${planVal.includes('Pro+') || planVal.includes('pro_plus') || planVal.includes('Professional') || planVal.includes('Elite') ? 'selected' : ''}>Pro+ — Rs. 4,999/mo · $29 (5 PC Seats, 12 Workers)</option>
        <option value="Max" ${planVal.toLowerCase() === 'max' || planVal.includes('Scale') || planVal.includes('Agency') || planVal.includes('Enterprise') ? 'selected' : ''}>Max (Agency Fleet) — Rs. 9,999/mo · $59 (15 PC Seats, 30 Workers)</option>
      </select>
    </div>
    <div class="form-group">
      <label class="form-label">Device Seat Limit (Cryptographic HWID):</label>
      <input type="number" id="modal-seats-input" class="form-input" value="${user.seatLimit || 1}" min="1" max="100" />
      <div class="form-help">Maximum number of concurrent computer hardware IDs this user can authorize.</div>
    </div>
  `;

  const footer = `
    <button class="btn-secondary" id="modal-btn-cancel">Cancel</button>
    <button class="btn-primary" id="modal-btn-save-plan">
      <i data-lucide="check" style="width: 14px; height: 14px;"></i>
      <span>Save Changes</span>
    </button>
  `;

  openModal(`
    <div style="display:flex; align-items:center; gap:8px;">
      <i data-lucide="sliders" style="width: 18px; height: 18px; color: var(--accent-purple);"></i>
      <span>Plan &amp; Seat Configuration</span>
    </div>
  `, body, footer);

  const planSelect = document.getElementById('modal-plan-select');
  const seatsInput = document.getElementById('modal-seats-input');
  if (planSelect && seatsInput) {
    planSelect.addEventListener('change', () => {
      const val = planSelect.value;
      if (val === 'Go') seatsInput.value = 1;
      else if (val === 'Pro') seatsInput.value = 2;
      else if (val === 'Pro+') seatsInput.value = 5;
      else if (val === 'Max') seatsInput.value = 15;
    });
  }

  document.getElementById('modal-btn-cancel').addEventListener('click', closeModal);
  document.getElementById('modal-btn-save-plan').addEventListener('click', async () => {
    const plan = document.getElementById('modal-plan-select').value;
    const seats = parseInt(document.getElementById('modal-seats-input').value, 10) || 1;
    closeModal();
    try {
      await updatePlanSeats(user.uid, plan, seats);
      showToast(`Updated plan to ${plan} (${seats} seats).`, 'success');
      await refreshData();
    } catch (err) {
      showToast('Error updating plan: ' + err.message, 'error');
    }
  });
}

// 7. Delete User Modal
function openDeleteModal(user) {
  const body = `
    <div style="padding:12px 14px; background:rgba(225,29,72,0.08); border:1px solid rgba(225,29,72,0.25); border-radius:var(--radius-sm); margin-bottom:16px;">
      <p style="font-size:12px; color:#FB7185; line-height:1.45; display:flex; align-items:flex-start; gap:8px;">
        <i data-lucide="alert-triangle" style="width:16px; height:16px; flex-shrink:0; margin-top:2px;"></i>
        <span><strong>Permanent Action:</strong> This will delete the user profile document for <strong>${escapeHtml(user.email)}</strong> from Firestore. This cannot be undone.</span>
      </p>
    </div>
    <p style="font-size:13px; color:var(--text-secondary);">
      Are you completely sure you want to purge this record?
    </p>
  `;

  const footer = `
    <button class="btn-secondary" id="modal-btn-cancel">Cancel</button>
    <button class="btn-danger" id="modal-btn-confirm-delete">
      <i data-lucide="trash-2" style="width: 14px; height: 14px;"></i>
      <span>Delete User Document</span>
    </button>
  `;

  openModal(`
    <div style="display:flex; align-items:center; gap:8px;">
      <i data-lucide="trash-2" style="width: 18px; height: 18px; color: var(--accent-rose);"></i>
      <span>Delete Account Document</span>
    </div>
  `, body, footer);

  document.getElementById('modal-btn-cancel').addEventListener('click', closeModal);
  document.getElementById('modal-btn-confirm-delete').addEventListener('click', async () => {
    closeModal();
    try {
      await deleteUser(user.uid);
      showToast(`Account document deleted for ${user.email}.`, 'info');
      await refreshData();
    } catch (err) {
      showToast('Error deleting document: ' + err.message, 'error');
    }
  });
}

// -------------------------------------------------------------
// Broadcast Announcements Logic
// -------------------------------------------------------------
async function loadBroadcastData(force = false) {
  try {
    const bc = await fetchLatestBroadcast();
    state.broadcast = bc;

    const isFormFocused = el.broadcastForm && el.broadcastForm.contains(document.activeElement);
    const isFormDirty = Boolean(state.broadcastFormDirty);

    // If the admin is actively typing or editing the form, DO NOT overwrite their inputs!
    if (force || (!isFormFocused && !isFormDirty)) {
      if (el.broadcastTitle) el.broadcastTitle.value = bc.title || '';
      if (el.broadcastType) el.broadcastType.value = bc.type || 'update';
      if (el.broadcastVersion) el.broadcastVersion.value = bc.targetVersion || '1.1.0';
      if (el.broadcastUrl) el.broadcastUrl.value = bc.downloadUrl || 'https://lasharyfbmarketsuite.pages.dev';
      if (el.broadcastMessage) el.broadcastMessage.value = bc.message || '';
      if (el.broadcastMandatory) el.broadcastMandatory.checked = Boolean(bc.mandatory);
      if (el.broadcastActive) el.broadcastActive.checked = Boolean(bc.active);
      state.broadcastFormDirty = false;
      renderBroadcastPreview(bc);
    } else {
      // User is actively editing: update live preview from current input values
      updateLiveBroadcastPreviewFromInputs();
    }

    if (el.telemetryBroadcastStatus) {
      const isLive = Boolean(bc && bc.active);
      el.telemetryBroadcastStatus.innerHTML = `
        <span class="badge-dot" style="background: ${isLive ? 'var(--accent-emerald)' : 'var(--text-muted)'};"></span>
        ${isLive ? 'Live On Clients' : 'Inactive'}
      `;
      el.telemetryBroadcastStatus.style.color = isLive ? 'var(--accent-emerald)' : 'var(--text-muted)';
    }
  } catch (err) {
    console.error('Error loading broadcast:', err);
  }
}

function updateLiveBroadcastPreviewFromInputs() {
  if (!el.broadcastLivePreview) return;
  const active = el.broadcastActive ? el.broadcastActive.checked : (state.broadcast ? state.broadcast.active : false);
  const previewData = {
    title: el.broadcastTitle ? el.broadcastTitle.value : '',
    message: el.broadcastMessage ? el.broadcastMessage.value : '',
    type: el.broadcastType ? el.broadcastType.value : 'update',
    targetVersion: el.broadcastVersion ? el.broadcastVersion.value : '1.1.0',
    downloadUrl: el.broadcastUrl ? el.broadcastUrl.value : '',
    mandatory: el.broadcastMandatory ? el.broadcastMandatory.checked : false,
    active: active,
    updatedAt: state.broadcast && state.broadcast.updatedAt ? state.broadcast.updatedAt : new Date().toISOString()
  };
  renderBroadcastPreview(previewData);
}

function renderBroadcastPreview(bc) {
  if (!el.broadcastLivePreview) return;
  if (!bc) {
    el.broadcastLivePreview.innerHTML = '<p style="color:var(--text-muted); font-size:13px;">No announcement active.</p>';
    return;
  }

  const isActive = Boolean(bc.active);
  const typeClass = `type-${bc.type || 'update'}`;
  const iconMap = {
    update: 'rocket',
    maintenance: 'wrench',
    alert: 'alert-triangle',
    news: 'newspaper'
  };
  const iconName = iconMap[bc.type] || 'info';

  el.broadcastLivePreview.innerHTML = `
    <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:12px;">
      <span class="broadcast-status-badge ${isActive ? 'live' : 'inactive'}">
        <span class="pulse-dot" style="display:${isActive ? 'inline-block' : 'none'};"></span>
        ${isActive ? 'Active on Desktop Clients' : 'Inactive / Hidden'}
      </span>
      <span style="font-size:11px; color:var(--text-muted); font-family:var(--font-mono);">
        Updated: ${bc.updatedAt ? new Date(bc.updatedAt).toLocaleTimeString() : 'Never'}
      </span>
    </div>

    <div class="broadcast-live-banner ${typeClass}">
      <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:6px;">
        <div style="display:flex; align-items:center; gap:8px;">
          <i data-lucide="${iconName}" style="width: 16px; height: 16px; color: var(--accent-sky-light);"></i>
          <h4 style="font-size:14px; font-weight:700; color:var(--text-primary);">${escapeHtml(bc.title || 'Untitled Notice')}</h4>
        </div>
        <span style="font-size:10.5px; font-weight:700; text-transform:uppercase; color:var(--accent-sky-light); background:rgba(56,189,248,0.1); padding:2px 8px; border-radius:10px;">
          ${escapeHtml(bc.type || 'Notice')}
        </span>
      </div>

      <p style="font-size:12.5px; color:var(--text-secondary); line-height:1.45; white-space:pre-wrap; margin-top:8px;">${escapeHtml(bc.message || 'No description provided.')}</p>

      <div style="margin-top:12px; padding-top:10px; border-top:1px solid var(--border-subtle); display:flex; align-items:center; justify-content:space-between; font-size:11.5px;">
        <span style="color:var(--text-muted);">Target: <strong style="color:var(--text-primary);">${escapeHtml(bc.targetVersion || 'All Versions')}</strong></span>
        <div style="display:flex; align-items:center; gap:10px;">
          ${bc.mandatory ? '<span style="color:#FB7185; font-weight:700; display:flex; align-items:center; gap:4px;"><i data-lucide="shield-alert" style="width:12px;height:12px;"></i> Mandatory</span>' : ''}
          ${safeDownloadUrl(bc.downloadUrl) ? `<a href="${escapeHtml(safeDownloadUrl(bc.downloadUrl))}" target="_blank" rel="noopener" style="color:var(--accent-sky-light); text-decoration:none; display:flex; align-items:center; gap:3px;"><span>Download Link</span> <i data-lucide="external-link" style="width:12px;height:12px;"></i></a>` : ''}
        </div>
      </div>
    </div>
  `;

  refreshIcons();
}

if (el.broadcastForm) {
  const onBroadcastInput = () => {
    state.broadcastFormDirty = true;
    updateLiveBroadcastPreviewFromInputs();
  };
  el.broadcastForm.addEventListener('input', onBroadcastInput);
  el.broadcastForm.addEventListener('change', onBroadcastInput);

  el.broadcastForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const title = el.broadcastTitle.value.trim();
    const message = el.broadcastMessage.value.trim();
    const type = el.broadcastType.value;
    const targetVersion = el.broadcastVersion.value.trim();
    const downloadUrl = el.broadcastUrl.value.trim();
    const mandatory = el.broadcastMandatory.checked;
    const active = el.broadcastActive.checked;

    if (!title || !message) {
      alert('Please fill out both title and message body.');
      return;
    }

    el.btnPublishBroadcast.disabled = true;
    el.btnPublishBroadcast.innerHTML = `
      <i data-lucide="loader" class="spinning" style="width: 15px; height: 15px;"></i>
      <span>Publishing to Cloud...</span>
    `;
    refreshIcons();

    try {
      await publishBroadcast({
        title,
        message,
        type,
        targetVersion,
        downloadUrl,
        mandatory,
        active,
        author: state.currentUser ? state.currentUser.email : 'Admin'
      });
      state.broadcastFormDirty = false;
      showToast('Broadcast published to all desktop tools!', 'success');
      await loadBroadcastData(true);
    } catch (err) {
      showToast('Failed to publish broadcast: ' + err.message, 'error');
    } finally {
      el.btnPublishBroadcast.disabled = false;
      el.btnPublishBroadcast.innerHTML = `
        <i data-lucide="send" style="width: 15px; height: 15px;"></i>
        <span>Publish Announcement</span>
      `;
      refreshIcons();
    }
  });
}

if (el.btnDiscardBroadcast) {
  el.btnDiscardBroadcast.addEventListener('click', async () => {
    state.broadcastFormDirty = false;
    await loadBroadcastData(true);
    showToast('Discarded unsaved broadcast edits.', 'info');
  });
}

if (el.btnToggleBroadcastActive) {
  el.btnToggleBroadcastActive.addEventListener('click', async () => {
    if (!state.broadcast) return;
    const newState = !state.broadcast.active;
    try {
      await toggleBroadcastActive(newState);
      showToast(`Broadcast set to ${newState ? 'ACTIVE' : 'INACTIVE'}`, 'info');
      await loadBroadcastData(true);
    } catch (err) {
      showToast('Error toggling broadcast: ' + err.message, 'error');
    }
  });
}

// =============================================================
// Live Crash Diagnostics & Telemetry Radar Engine
// =============================================================

async function loadTelemetryData() {
  const tableBody = document.getElementById('telemetry-table-body');
  if (!tableBody) return;

  tableBody.innerHTML = `
    <tr>
      <td colspan="7" style="text-align: center; padding: 48px; color: var(--text-muted);">
        <i data-lucide="loader" class="spin" style="width: 24px; height: 24px; margin-bottom: 12px; display: inline-block;"></i>
        <div>Connecting to live telemetry cluster...</div>
      </td>
    </tr>
  `;
  refreshIcons();

  try {
    const crashes = await fetchAllCrashes();
    state.telemetryData = crashes;
    updateTelemetryKPIs(crashes);
    renderTelemetryTable();
  } catch (err) {
    console.error('Failed to load telemetry crashes:', err);
    tableBody.innerHTML = `
      <tr>
        <td colspan="7" style="text-align: center; padding: 36px; color: var(--accent-rose);">
          <i data-lucide="alert-triangle" style="width: 26px; height: 26px; margin-bottom: 8px;"></i>
          <div style="font-weight: 700;">Telemetry Stream Offline</div>
          <div style="font-size: 12px; color: var(--text-muted); margin-top: 4px;">${escapeHtml(err.message)}</div>
        </td>
      </tr>
    `;
    refreshIcons();
  }
}

function updateTelemetryKPIs(crashes) {
  const totalEl = document.getElementById('kpi-total-crashes');
  const pcsEl = document.getElementById('kpi-unique-pcs');
  const unresolvedEl = document.getElementById('kpi-unresolved-crashes');
  const healthEl = document.getElementById('kpi-health-score');
  const badgeEl = document.getElementById('telemetry-count-badge');

  const total = crashes.length;
  const uniquePcs = new Set();
  let unresolved = 0;

  crashes.forEach((c) => {
    const devId = (c.systemSpecs && (c.systemSpecs.short_device_id || c.systemSpecs.machine_guid)) || c.crashId;
    if (devId) uniquePcs.add(devId);
    if (!c.resolved) unresolved++;
  });

  if (totalEl) totalEl.textContent = total.toLocaleString();
  if (pcsEl) pcsEl.textContent = uniquePcs.size.toLocaleString();
  if (unresolvedEl) unresolvedEl.textContent = unresolved.toLocaleString();
  if (badgeEl) badgeEl.textContent = unresolved.toString();

  if (healthEl) {
    if (total === 0) {
      healthEl.textContent = '100%';
      healthEl.style.color = 'var(--accent-emerald)';
    } else {
      const score = Math.max(90, 100 - unresolved * 0.4).toFixed(1);
      healthEl.textContent = `${score}%`;
      healthEl.style.color = score > 98 ? 'var(--accent-emerald)' : 'var(--accent-amber)';
    }
  }
}

function renderTelemetryTable() {
  const tableBody = document.getElementById('telemetry-table-body');
  if (!tableBody) return;

  let dataset = state.telemetryData;
  const q = (state.telemetrySearch || '').toLowerCase().trim();
  if (q) {
    dataset = dataset.filter((c) => {
      const type = (c.errorType || '').toLowerCase();
      const msg = (c.errorMessage || '').toLowerCase();
      const os = ((c.systemSpecs && c.systemSpecs.os_name) || '').toLowerCase();
      const dev = ((c.systemSpecs && c.systemSpecs.short_device_id) || c.crashId || '').toLowerCase();
      return type.includes(q) || msg.includes(q) || os.includes(q) || dev.includes(q);
    });
  }

  tableBody.innerHTML = '';

  if (dataset.length === 0) {
    tableBody.innerHTML = `
      <tr>
        <td colspan="7" style="text-align: center; padding: 48px; color: var(--text-muted);">
          <i data-lucide="shield-check" style="width: 32px; height: 32px; color: var(--accent-emerald); margin-bottom: 12px; display: inline-block;"></i>
          <div style="font-size: 14px; font-weight: 700; color: var(--text-primary);">Zero Crashes Detected</div>
          <div style="font-size: 12px; margin-top: 4px;">${q ? 'No records match search filter.' : 'All deployed MarketDesk desktop instances are running healthy.'}</div>
        </td>
      </tr>
    `;
    refreshIcons();
    return;
  }

  dataset.forEach((c) => {
    const tr = document.createElement('tr');
    const ts = c.timestamp ? new Date(c.timestamp).toLocaleString() : 'Just now';
    const specs = c.systemSpecs || {};
    const devId = specs.short_device_id || c.crashId.substring(0, 8);
    const osDisplay = specs.os_name ? `${specs.os_name} ${specs.os_release || ''}`.trim() : 'Windows 11 x64';
    const ramDisplay = specs.ram_total_gb ? `${specs.ram_total_gb}GB RAM` : '';
    const cpuDisplay = specs.cpu_cores ? `${specs.cpu_cores} Cores` : '';

    tr.innerHTML = `
      <td>
        <div style="font-size: 12px; font-weight: 600; color: var(--text-primary);">${escapeHtml(ts)}</div>
        <div style="font-size: 10.5px; color: var(--text-muted); font-family: var(--font-mono); margin-top: 2px;">${escapeHtml(c.crashId.substring(0, 16))}</div>
      </td>
      <td>
        <div style="display: flex; flex-direction: column; gap: 4px;">
          <div style="display: flex; align-items: center; gap: 6px;">
            <i data-lucide="laptop" style="width: 13px; height: 13px; color: var(--accent-purple);"></i>
            <span class="hwid-code copy-chip" data-copy="${escapeHtml(devId)}" style="cursor: pointer; font-size: 11px;">${escapeHtml(devId)}</span>
          </div>
          <div style="font-size: 10.5px; color: var(--text-secondary); display: flex; gap: 6px; flex-wrap: wrap;">
            <span>${escapeHtml(osDisplay)}</span>
            ${ramDisplay ? `<span>&bull;</span><span>${escapeHtml(ramDisplay)}</span>` : ''}
            ${cpuDisplay ? `<span>&bull;</span><span>${escapeHtml(cpuDisplay)}</span>` : ''}
          </div>
        </div>
      </td>
      <td>
        <span class="badge" style="background: rgba(244, 63, 94, 0.15); color: var(--accent-rose); border: 1px solid rgba(244, 63, 94, 0.3); font-family: var(--font-mono); font-size: 11px;">
          ${escapeHtml(c.errorType)}
        </span>
      </td>
      <td style="max-width: 280px;">
        <div style="font-size: 12px; color: var(--text-primary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${escapeHtml(c.errorMessage)}">
          ${escapeHtml(c.errorMessage || 'No message provided')}
        </div>
        ${c.context && c.context.module ? `
          <div style="font-size: 10.5px; color: var(--accent-purple); margin-top: 3px; font-family: var(--font-mono);">
            Module: ${escapeHtml(c.context.module)}${c.context.action ? ` &bull; Action: ${escapeHtml(c.context.action)}` : ''}
          </div>
        ` : ''}
      </td>
      <td>
        <span class="badge" style="background: rgba(136, 85, 255, 0.12); color: var(--accent-purple); font-family: var(--font-mono); font-size: 11px;">
          v${escapeHtml(c.appVersion)}
        </span>
      </td>
      <td>
        <span class="badge ${c.resolved ? 'badge-active' : 'badge-suspended'}">
          <span class="badge-dot"></span>
          ${c.resolved ? 'Resolved' : 'Active'}
        </span>
      </td>
      <td>
        <button class="btn-action" data-action="inspect-crash" data-id="${escapeHtml(c.id)}" title="Inspect Crash Diagnostics &amp; Stack Trace">
          <i data-lucide="eye" style="width: 13px; height: 13px;"></i>
          <span>Inspect</span>
        </button>
      </td>
    `;

    tableBody.appendChild(tr);
  });

  // Attach action handlers
  tableBody.querySelectorAll('[data-action="inspect-crash"]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const crashId = btn.getAttribute('data-id');
      const crash = state.telemetryData.find((item) => item.id === crashId);
      if (crash) openCrashInspectModal(crash);
    });
  });

  tableBody.querySelectorAll('.copy-chip').forEach((chip) => {
    chip.addEventListener('click', (e) => {
      e.stopPropagation();
      const val = chip.getAttribute('data-copy');
      if (val) copyToClipboard(val, 'Device ID');
    });
  });

  refreshIcons();
}

function openCrashInspectModal(crash) {
  const specs = crash.systemSpecs || {};
  const body = `
    <div style="display: flex; flex-direction: column; gap: 16px;">
      <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; background: var(--bg-surface); border: 1px solid var(--border-card); border-radius: var(--radius-sm); padding: 14px;">
        <div>
          <div style="font-size: 10px; color: var(--text-muted); text-transform: uppercase;">Error Type</div>
          <div style="font-size: 13px; font-weight: 700; color: var(--accent-rose); font-family: var(--font-mono); margin-top: 2px;">${escapeHtml(crash.errorType)}</div>
        </div>
        <div>
          <div style="font-size: 10px; color: var(--text-muted); text-transform: uppercase;">Timestamp</div>
          <div style="font-size: 12.5px; font-weight: 600; color: var(--text-primary); margin-top: 2px;">${escapeHtml(crash.timestamp || 'Unknown')}</div>
        </div>
        <div>
          <div style="font-size: 10px; color: var(--text-muted); text-transform: uppercase;">Device HWID</div>
          <div style="font-size: 12px; font-family: var(--font-mono); color: var(--accent-purple); margin-top: 2px;">${escapeHtml(specs.short_device_id || crash.crashId)}</div>
        </div>
        <div>
          <div style="font-size: 10px; color: var(--text-muted); text-transform: uppercase;">App Version</div>
          <div style="font-size: 12.5px; font-weight: 600; color: var(--text-primary); margin-top: 2px;">MarketDesk v${escapeHtml(crash.appVersion)}</div>
        </div>
      </div>

      <div class="form-group">
        <label class="form-label">Error Message</label>
        <div style="padding: 12px 14px; background: var(--bg-input); border: 1px solid var(--border-card); border-radius: var(--radius-sm); font-size: 12.5px; color: var(--text-primary); line-height: 1.5; font-family: var(--font-mono); word-break: break-word;">
          ${escapeHtml(crash.errorMessage)}
        </div>
      </div>

      <div>
        <label class="form-label" style="display: flex; justify-content: space-between; align-items: center;">
          <span>Hardware &amp; System Diagnostics</span>
          <span style="font-size: 11px; color: var(--text-muted);">Anonymous Spec Fingerprint</span>
        </label>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 8px; font-size: 11.5px; background: var(--bg-surface); padding: 12px; border-radius: var(--radius-sm); border: 1px solid var(--border-card);">
          <div><span style="color:var(--text-muted);">OS:</span> <strong>${escapeHtml(specs.os_name || 'Windows')} ${escapeHtml(specs.os_release || '')}</strong></div>
          <div><span style="color:var(--text-muted);">Arch:</span> <strong>${escapeHtml(specs.architecture || 'x64')}</strong></div>
          <div><span style="color:var(--text-muted);">CPU:</span> <strong>${escapeHtml(specs.cpu_cores || 'N/A')} Cores</strong></div>
          <div><span style="color:var(--text-muted);">RAM:</span> <strong>${escapeHtml(specs.ram_total_gb || 'N/A')} GB</strong></div>
          <div><span style="color:var(--text-muted);">GPU:</span> <strong>${escapeHtml((specs.gpu || 'Generic').substring(0, 24))}</strong></div>
          <div><span style="color:var(--text-muted);">Display:</span> <strong>${escapeHtml(specs.screen_resolution || '1920x1080')}</strong></div>
        </div>
      </div>

      <div class="form-group">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
          <label class="form-label" style="margin-bottom: 0;">Exception Call Stack</label>
          <button id="modal-btn-copy-stack" class="btn-secondary" style="font-size: 11px; padding: 4px 10px;">
            <i data-lucide="copy" style="width: 12px; height: 12px;"></i>
            <span>Copy Stack Trace</span>
          </button>
        </div>
        <pre style="max-height: 220px; overflow-y: auto; background: #000000; border: 1px solid var(--border-card); border-radius: var(--radius-sm); padding: 12px; font-size: 11px; line-height: 1.5; color: #E4E4E7; font-family: var(--font-mono); white-space: pre-wrap; word-break: break-all;">${escapeHtml(crash.stackTrace || 'No stack trace captured for this event.')}</pre>
      </div>
    </div>
  `;

  const footer = `
    <button class="btn-secondary" id="modal-btn-close">Close</button>
    <button class="btn-action delete" id="modal-btn-delete-crash" style="margin-right: auto;">
      <i data-lucide="trash-2" style="width: 13px; height: 13px;"></i>
      <span>Delete Report</span>
    </button>
    <button class="btn-primary" id="modal-btn-toggle-resolve">
      <i data-lucide="${crash.resolved ? 'rotate-ccw' : 'check'}" style="width: 14px; height: 14px;"></i>
      <span>${crash.resolved ? 'Reopen Issue' : 'Mark as Resolved'}</span>
    </button>
  `;

  openModal(`
    <div style="display:flex; align-items:center; gap:8px;">
      <i data-lucide="activity" style="width: 18px; height: 18px; color: var(--accent-purple);"></i>
      <span>Crash Telemetry &bull; ${escapeHtml(crash.errorType)}</span>
    </div>
  `, body, footer);

  document.getElementById('modal-btn-close').addEventListener('click', closeModal);

  const btnCopyStack = document.getElementById('modal-btn-copy-stack');
  if (btnCopyStack) {
    btnCopyStack.addEventListener('click', () => {
      copyToClipboard(crash.stackTrace || crash.errorMessage, 'Stack trace');
    });
  }

  const btnToggleResolve = document.getElementById('modal-btn-toggle-resolve');
  if (btnToggleResolve) {
    btnToggleResolve.addEventListener('click', async () => {
      closeModal();
      try {
        await toggleCrashResolved(crash.id, crash.resolved);
        showToast(`Crash report marked as ${crash.resolved ? 'ACTIVE' : 'RESOLVED'}.`, 'success');
        await loadTelemetryData();
      } catch (err) {
        showToast('Error updating crash status: ' + err.message, 'error');
      }
    });
  }

  const btnDeleteCrash = document.getElementById('modal-btn-delete-crash');
  if (btnDeleteCrash) {
    btnDeleteCrash.addEventListener('click', async () => {
      if (!confirm(`Are you sure you want to permanently delete crash report ${crash.crashId}?`)) return;
      closeModal();
      try {
        await deleteCrashRecord(crash.id);
        showToast('Crash report deleted.', 'info');
        await loadTelemetryData();
      } catch (err) {
        showToast('Error deleting crash: ' + err.message, 'error');
      }
    });
  }
}

// Telemetry Search & Controls Wireup
const telemetrySearchInput = document.getElementById('telemetry-search-input');
if (telemetrySearchInput) {
  telemetrySearchInput.addEventListener('input', (e) => {
    state.telemetrySearch = e.target.value;
    renderTelemetryTable();
  });
}

const telemetrySearchClear = document.getElementById('telemetry-search-clear');
if (telemetrySearchClear) {
  telemetrySearchClear.addEventListener('click', () => {
    if (telemetrySearchInput) telemetrySearchInput.value = '';
    state.telemetrySearch = '';
    renderTelemetryTable();
  });
}

const btnRefreshTelemetry = document.getElementById('btn-refresh-telemetry');
if (btnRefreshTelemetry) {
  btnRefreshTelemetry.addEventListener('click', () => {
    loadTelemetryData();
    showToast('Refreshing telemetry stream...', 'info');
  });
}

// -------------------------------------------------------------
// MarketDesk v2.5.0 Modules Wiring: Support Inbox, Offers, Selectors & MRR
// -------------------------------------------------------------
let activeSupportUid = null;

function syncMrrCard() {
  const mrrEl = document.getElementById('kpi-mrr-pkr');
  if (!mrrEl) return;
  const { totalPkr } = estimateMonthlyRevenuePkr(state.users);
  mrrEl.textContent = `Rs. ${totalPkr.toLocaleString()}`;
}

async function loadSupportThreadsPanel() {
  const listEl = document.getElementById('support-threads-list');
  const badgeEl = document.getElementById('support-count-badge');
  if (!listEl) return;
  try {
    const threads = await fetchSupportThreads();
    if (badgeEl) badgeEl.textContent = String(threads.length);
    if (threads.length === 0) {
      listEl.innerHTML = `<p style="color:var(--text-muted); font-size:13px;">No support threads yet.</p>`;
      return;
    }
    listEl.innerHTML = threads.map((t) => `
      <button type="button" class="btn-secondary support-thread-item" data-uid="${escapeHtml(t.uid)}" style="width:100%; justify-content:space-between; text-align:left; padding:12px 14px;">
        <div style="min-width:0;">
          <div style="font-weight:700; font-size:13px; color:var(--text-primary);">${escapeHtml(t.customerName)}</div>
          <div style="font-size:11.5px; color:var(--text-secondary); margin-top:3px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; max-width:260px;">${escapeHtml(t.lastMessage || 'Open conversation')}</div>
        </div>
        <span class="badge badge-active" style="font-size:10.5px;">Open</span>
      </button>
    `).join('');

    listEl.querySelectorAll('.support-thread-item').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const uid = btn.getAttribute('data-uid');
        activeSupportUid = uid;
        const thread = threads.find((x) => x.uid === uid);
        const titleEl = document.getElementById('support-active-title');
        const subEl = document.getElementById('support-active-sub');
        const msgBox = document.getElementById('support-messages-box');
        if (titleEl) titleEl.textContent = thread ? thread.customerName : uid;
        if (subEl) subEl.textContent = thread?.email || `UID: ${uid}`;
        if (msgBox) {
          msgBox.innerHTML = `<p style="color:var(--text-muted); font-size:12px;">Loading messages...</p>`;
          try {
            const msgs = await fetchThreadMessages(uid);
            msgBox.innerHTML = msgs.length === 0
              ? `<p style="color:var(--text-muted); font-size:12px;">No messages yet.</p>`
              : msgs.map((m) => `
                <div style="align-self:${m.sender === 'admin' ? 'flex-end' : 'flex-start'}; max-width:82%; padding:10px 12px; border-radius:10px; background:${m.sender === 'admin' ? 'rgba(16,185,129,0.16)' : 'rgba(255,255,255,0.04)'}; border:1px solid var(--border-card);">
                  <div style="font-size:10.5px; color:var(--text-muted); margin-bottom:4px;">${escapeHtml(m.senderName)}</div>
                  <div style="font-size:13px; color:var(--text-primary);">${escapeHtml(m.text)}</div>
                </div>
              `).join('');
            msgBox.scrollTop = msgBox.scrollHeight;
          } catch (err) {
            msgBox.innerHTML = `<p style="color:var(--accent-rose); font-size:12px;">${escapeHtml(err.message)}</p>`;
          }
        }
      });
    });
  } catch (err) {
    listEl.innerHTML = `<p style="color:var(--accent-rose); font-size:12.5px;">Could not load threads: ${escapeHtml(err.message)}</p>`;
  }
}

async function loadOffersAndSelectorsPanels() {
  const offEd = document.getElementById('off-json-editor');
  const selEd = document.getElementById('sel-json-editor');
  if (offEd) {
    const cfg = await fetchOffersConfigCloud();
    const b = document.getElementById('off-banner');
    const d = document.getElementById('off-discount');
    const g = document.getElementById('off-go-pkr');
    const h = document.getElementById('off-hours');
    if (b) b.value = cfg.bannerBadge || '';
    if (d) d.value = String(cfg.defaultDiscountPercent ?? 20);
    if (g) g.value = String(cfg.starterFlashPricePkr ?? 999);
    if (h) h.value = String(cfg.durationHours ?? 24);
    offEd.value = JSON.stringify(cfg, null, 2);
  }
  if (selEd) {
    const sel = await fetchSelectorsConfigCloud();
    selEd.value = JSON.stringify(sel, null, 2);
  }
}

document.getElementById('btn-refresh-support')?.addEventListener('click', () => loadSupportThreadsPanel());
document.getElementById('support-reply-form')?.addEventListener('submit', async (e) => {
  e.preventDefault();
  const inp = document.getElementById('support-reply-input');
  if (!activeSupportUid) {
    showToast('Select a customer thread first.', 'error');
    return;
  }
  try {
    await sendSupportAdminReply(activeSupportUid, inp.value, state.currentUser?.email);
    inp.value = '';
    showToast('Reply sent to customer desktop app.', 'success');
    await loadSupportThreadsPanel();
  } catch (err) {
    showToast(err.message, 'error');
  }
});

document.getElementById('btn-save-offers-cloud')?.addEventListener('click', async () => {
  try {
    const parsed = JSON.parse(document.getElementById('off-json-editor').value);
    parsed.bannerBadge = document.getElementById('off-banner').value.trim();
    parsed.defaultDiscountPercent = parseInt(document.getElementById('off-discount').value, 10) || 20;
    parsed.starterFlashPricePkr = parseInt(document.getElementById('off-go-pkr').value, 10) || 999;
    parsed.durationHours = parseInt(document.getElementById('off-hours').value, 10) || 24;
    await saveOffersConfigCloud(parsed, state.currentUser?.email);
    document.getElementById('off-json-editor').value = JSON.stringify(parsed, null, 2);
    showToast('Pricing & offers published to cloud!', 'success');
  } catch (err) {
    showToast('Invalid JSON or cloud error: ' + err.message, 'error');
  }
});

document.getElementById('btn-download-offers-json')?.addEventListener('click', () => {
  try {
    const parsed = JSON.parse(document.getElementById('off-json-editor').value);
    triggerJsonDownload('pricing_offers.json', parsed);
    showToast('Downloaded pricing_offers.json', 'success');
  } catch (err) {
    showToast('Invalid JSON: ' + err.message, 'error');
  }
});

document.getElementById('btn-save-selectors-cloud')?.addEventListener('click', async () => {
  try {
    const parsed = JSON.parse(document.getElementById('sel-json-editor').value);
    await saveSelectorsConfigCloud(parsed, state.currentUser?.email);
    showToast('Emergency selector hot-patch published!', 'success');
  } catch (err) {
    showToast('Selector save failed: ' + err.message, 'error');
  }
});

document.getElementById('btn-download-selectors-json')?.addEventListener('click', () => {
  try {
    const parsed = JSON.parse(document.getElementById('sel-json-editor').value);
    triggerJsonDownload('manifest.json', parsed);
    showToast('Downloaded selector manifest.json', 'success');
  } catch (err) {
    showToast('Invalid JSON: ' + err.message, 'error');
  }
});

document.querySelectorAll('.nav-link').forEach((link) => {
  link.addEventListener('click', () => {
    const t = link.getAttribute('data-tab');
    if (t === 'support') loadSupportThreadsPanel();
    if (t === 'offers' || t === 'selectors') loadOffersAndSelectorsPanels();
    if (t === 'overview') syncMrrCard();
  });
});

setInterval(syncMrrCard, 4000);

// Start UTC clock on boot
startUtcClock();
refreshIcons();
