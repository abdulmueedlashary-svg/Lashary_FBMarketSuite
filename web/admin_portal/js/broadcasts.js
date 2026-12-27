// -------------------------------------------------------------
// LasharyAdminPortal — In-App Broadcast Announcements Manager
// -------------------------------------------------------------

import { db } from './firebase-config.js';
import {
  doc,
  getDoc,
  setDoc,
  updateDoc,
  onSnapshot
} from 'https://www.gstatic.com/firebasejs/10.8.0/firebase-firestore.js';

export function safeDownloadUrl(value) {
  if (typeof value !== 'string' || !value.trim() || value.length > 2048) return '';
  try {
    const url = new URL(value.trim());
    return url.protocol === 'https:' && !url.username && !url.password ? url.href : '';
  } catch {
    return '';
  }
}

export async function fetchLatestBroadcast() {
  const broadcastRef = doc(db, 'broadcasts', 'latest');
  const snap = await getDoc(broadcastRef);
  if (!snap.exists()) {
    return {
      title: 'Welcome to MarketDesk v2.7.0 Atelier',
      message: 'Atelier design system, genuine Blender 5.2 cinema studio, unrestricted video duration, continuous Visual QA, Video Editor & Audio Studio are live.',
      type: 'news',
      targetVersion: '2.7.0',
      downloadUrl: 'https://lasharyfbmarketsuite.pages.dev',
      mandatory: false,
      active: false,
      updatedAt: null
    };
  }
  return snap.data();
}

export async function publishBroadcast({
  title,
  message,
  type = 'update',
  targetVersion = '2.7.0',
  downloadUrl = 'https://lasharyfbmarketsuite.pages.dev',
  mandatory = false,
  active = true,
  author = ''
}) {
  const trimmedTitle = (title || '').trim();
  const trimmedMsg = (message || '').trim();

  if (!trimmedTitle) throw new Error('Broadcast title is required.');
  if (!trimmedMsg) throw new Error('Broadcast message body is required.');

  const safeUrl = safeDownloadUrl(downloadUrl);
  if (downloadUrl.trim() && !safeUrl) throw new Error('Enter a valid HTTPS download URL.');
  const broadcastRef = doc(db, 'broadcasts', 'latest');
  const payload = {
    title: trimmedTitle,
    message: trimmedMsg,
    type,
    targetVersion: targetVersion.trim(),
    downloadUrl: safeUrl,
    mandatory: Boolean(mandatory),
    active: Boolean(active),
    author,
    updatedAt: new Date().toISOString()
  };

  await setDoc(broadcastRef, payload, { merge: true });
  return { success: true, payload };
}

export async function toggleBroadcastActive(activeState) {
  const broadcastRef = doc(db, 'broadcasts', 'latest');
  await updateDoc(broadcastRef, {
    active: Boolean(activeState),
    updatedAt: new Date().toISOString()
  });
  return { success: true, active: activeState };
}

export function subscribeToBroadcast(callback) {
  const broadcastRef = doc(db, 'broadcasts', 'latest');
  return onSnapshot(broadcastRef, (snap) => {
    if (snap.exists()) {
      callback(snap.data());
    } else {
      callback(null);
    }
  });
}
