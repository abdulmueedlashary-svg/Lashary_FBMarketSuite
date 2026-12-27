// -------------------------------------------------------------
// MarketDesk v2.5.0 Admin Portal — Support Inbox, Offers & Pricing,
// Selector Hot-Patches & Live MRR Analytics Module
// -------------------------------------------------------------

import { db } from './firebase-config.js';
import {
  collection,
  doc,
  getDoc,
  getDocs,
  setDoc,
  addDoc,
  orderBy,
  query
} from 'https://www.gstatic.com/firebasejs/10.8.0/firebase-firestore.js';

const DEFAULT_OFFERS_JSON = {
  version: '2026.5',
  campaignId: 'marketdesk-v25-launch',
  bannerBadge: 'FLASH DROP • 20% OFF — Go Rs. 999/mo',
  headline: '24-Hour Launch Drop — Go, Pro, Pro+ & Max Up to 50% OFF',
  subheadline: 'Start on Go at Rs. 999/mo today, or unlock Creator Studio, 24/7 Auto-Inbox & 6-Platform Autopilot.',
  defaultDiscountPercent: 20,
  maxDiscountPercent: 50,
  starterFlashPricePkr: 999,
  starterFlashPriceUsd: 5,
  durationHours: 24,
  promos: [
    { code: 'FLASH20', discountPercent: 20, label: '24h Launch Flash Drop (Go Rs. 999/mo)', starterMonthlyOverridePkr: 999 },
    { code: 'VIP35', discountPercent: 35, label: 'Creator VIP 35% OFF', starterMonthlyOverridePkr: 849 },
    { code: 'AGENCY40', discountPercent: 40, label: 'Studio & Agency 40% OFF', starterMonthlyOverridePkr: 799 },
    { code: 'SWITCH50', discountPercent: 50, label: 'Competitor Switcher 50% OFF', starterMonthlyOverridePkr: 699 }
  ],
  emailCohorts: [
    { emailSha256: '', domain: 'lasharysoftwares.online', discountPercent: 50, label: 'Lashary Partner Tier (50% OFF)', tierTag: 'PARTNER-50' }
  ],
  planOverridesPkr: {}
};

const DEFAULT_SELECTORS_JSON = {
  version: '2.5.0',
  updatedAt: new Date().toISOString(),
  facebook_marketplace: {
    titleInput: "label[aria-label='Title'] input, input[placeholder*='Title']",
    priceInput: "label[aria-label='Price'] input",
    publishButton: "div[aria-label='Publish'], button[aria-label='Publish']"
  },
  instagram: {
    fileInput: "input[type='file']",
    captionBox: "div[aria-label*='Write a caption'][contenteditable='true']"
  },
  youtube_shorts: {
    fileInput: "input[type='file']",
    titleBox: "#textbox[aria-label*='title' i]"
  },
  tiktok: {
    fileInput: "input[type='file']",
    captionBox: "div[contenteditable='true']"
  },
  x: {
    fileInput: "input[type='file']",
    captionBox: "[data-testid='tweetTextarea_0']"
  }
};

export function normalizeTierName(rawPlan) {
  const s = String(rawPlan || '').toLowerCase();
  if (s.includes('max') || s.includes('scale') || s.includes('enterprise') || s.includes('fleet')) return 'Max';
  if (s.includes('pro+') || s.includes('pro_plus') || s.includes('pro plus') || s.includes('elite') || s.includes('agency')) return 'Pro+';
  if (s.includes('pro') || s.includes('growth')) return 'Pro';
  if (s.includes('demo') || s.includes('trial')) return '24h Trial';
  return 'Go';
}

export function estimateMonthlyRevenuePkr(users) {
  const rates = { Go: 999, Pro: 2499, 'Pro+': 4999, Max: 9999 };
  const breakdown = { Go: 0, Pro: 0, 'Pro+': 0, Max: 0, Trial: 0 };
  let totalPkr = 0;

  for (const u of users || []) {
    if ((u.status || '').toLowerCase() !== 'active') continue;
    const tier = normalizeTierName(u.plan);
    if (tier === '24h Trial') {
      breakdown.Trial += 1;
      continue;
    }
    breakdown[tier] = (breakdown[tier] || 0) + 1;
    totalPkr += rates[tier] || 0;
  }
  return { totalPkr, breakdown };
}

export async function fetchSupportThreads() {
  const threadsCol = collection(db, 'supportThreads');
  const snap = await getDocs(threadsCol);
  const items = [];
  snap.forEach((d) => {
    const data = d.data() || {};
    const email = data.email || data.customerEmail || '';
    items.push({
      uid: d.id,
      customerName: data.customerName || data.displayName || email || d.id,
      email,
      lastMessage: data.lastMessage || '',
      updatedAt: data.updatedAt || null,
      unreadCount: data.unreadByAdmin || 0
    });
  });
  items.sort((a, b) => {
    const ta = a.updatedAt ? new Date(a.updatedAt).getTime() : 0;
    const tb = b.updatedAt ? new Date(b.updatedAt).getTime() : 0;
    return tb - ta;
  });
  return items;
}

export async function fetchThreadMessages(uid) {
  const msgCol = collection(db, 'supportThreads', uid, 'messages');
  const snap = await getDocs(msgCol);
  const list = [];
  snap.forEach((d) => {
    const data = d.data() || {};
    const ts = data.timestamp || data.createdAt || '';
    list.push({
      id: d.id,
      text: data.text || '',
      sender: data.sender || 'customer',
      senderName: data.senderName || 'Customer',
      timestamp: ts
    });
  });
  list.sort((a, b) => String(a.timestamp).localeCompare(String(b.timestamp)));
  return list;
}

export async function sendSupportAdminReply(uid, text, adminEmail) {
  const clean = (text || '').trim();
  if (!clean) throw new Error('Reply text cannot be empty.');
  const now = new Date().toISOString();
  const msgCol = collection(db, 'supportThreads', uid, 'messages');
  await addDoc(msgCol, {
    text: clean,
    sender: 'admin',
    senderName: 'Lashary Support',
    adminEmail: adminEmail || 'admin',
    timestamp: now,
    createdAt: now
  });
  await setDoc(
    doc(db, 'supportThreads', uid),
    { lastMessage: clean, updatedAt: now, unreadByAdmin: 0 },
    { merge: true }
  );
  return { ok: true, timestamp: now };
}

export async function fetchOffersConfigCloud() {
  try {
    const snap = await getDoc(doc(db, 'remoteConfig', 'offers'));
    if (snap.exists()) {
      return { ...DEFAULT_OFFERS_JSON, ...snap.data() };
    }
  } catch {
    // fallback cleanly
  }
  return { ...DEFAULT_OFFERS_JSON };
}

export async function saveOffersConfigCloud(payload, author) {
  const next = {
    ...payload,
    updatedAt: new Date().toISOString(),
    updatedBy: author || 'admin'
  };
  await setDoc(doc(db, 'remoteConfig', 'offers'), next, { merge: true });
  return next;
}

export async function fetchSelectorsConfigCloud() {
  try {
    const snap = await getDoc(doc(db, 'remoteConfig', 'selectors'));
    if (snap.exists()) {
      return snap.data();
    }
  } catch {
    // fallback cleanly
  }
  return { ...DEFAULT_SELECTORS_JSON };
}

export async function saveSelectorsConfigCloud(payload, author) {
  const next = {
    ...payload,
    updatedAt: new Date().toISOString(),
    updatedBy: author || 'admin'
  };
  await setDoc(doc(db, 'remoteConfig', 'selectors'), next, { merge: true });
  return next;
}

export function triggerJsonDownload(filename, obj) {
  const blob = new Blob([JSON.stringify(obj, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
