// -------------------------------------------------------------
// LasharyAdminPortal — Users & Subscriptions Engine
// -------------------------------------------------------------

import { db } from './firebase-config.js';
import {
  collection,
  doc,
  getDocs,
  getDoc,
  updateDoc,
  deleteDoc,
  setDoc
} from 'https://www.gstatic.com/firebasejs/10.8.0/firebase-firestore.js';

export async function fetchAllUsers() {
  const usersCol = collection(db, 'users');
  const snapshot = await getDocs(usersCol);
  const users = [];
  snapshot.forEach((docSnap) => {
    const data = docSnap.data() || {};
    users.push({
      uid: docSnap.id,
      email: data.email || 'No email',
      displayName: data.displayName || data.name || '',
      status: (data.status || 'pending').toLowerCase(),
      plan: typeof data.plan === 'object' && data.plan !== null ? (data.plan.name || data.plan.id || 'Solo') : (data.plan || 'Free Trial'),
      seatLimit: data.seatLimit ?? 1,
      billingCycle: data.billingCycle || 'monthly',
      expiresAt: data.expiresAt || null,
      createdAt: data.createdAt || null,
      lastLoginAt: data.lastLoginAt || data.updatedAt || null,
      suspensionReason: data.suspensionReason || data.suspension_reason || data.reason || null,
      authorizedDeviceIds: Array.isArray(data.authorizedDeviceIds) ? data.authorizedDeviceIds : [],
      pendingDeviceId: data.pendingDeviceId || data.currentDeviceId || null
    });
  });

  // Sort by createdAt descending or email
  users.sort((a, b) => {
    const ta = a.createdAt ? new Date(a.createdAt).getTime() : 0;
    const tb = b.createdAt ? new Date(b.createdAt).getTime() : 0;
    return tb - ta;
  });

  return users;
}

export async function activateDemo(uid, hours = 24) {
  const userRef = doc(db, 'users', uid);
  const expiryDate = new Date(Date.now() + hours * 3600 * 1000).toISOString();
  await updateDoc(userRef, {
    status: 'active',
    plan: `${hours}-Hour Free Demo`,
    seatLimit: 1,
    expiresAt: expiryDate,
    suspensionReason: null,
    updatedAt: new Date().toISOString()
  });
  return { success: true, expiresAt: expiryDate };
}

export async function extendSubscription(uid, days = 30) {
  const userRef = doc(db, 'users', uid);
  const snap = await getDoc(userRef);
  if (!snap.exists()) throw new Error('User document does not exist.');

  const currentData = snap.data();
  let baseTime = Date.now();
  if (currentData.expiresAt) {
    const existing = new Date(currentData.expiresAt).getTime();
    if (!isNaN(existing) && existing > baseTime) {
      baseTime = existing;
    }
  }

  const newExpiry = new Date(baseTime + days * 86400 * 1000).toISOString();
  await updateDoc(userRef, {
    status: 'active',
    expiresAt: newExpiry,
    suspensionReason: null,
    updatedAt: new Date().toISOString()
  });
  return { success: true, expiresAt: newExpiry };
}

export async function suspendUser(uid, cause) {
  const reason = (cause || '').trim();
  if (!reason) {
    throw new Error('A specific cause/reason is required to suspend an account.');
  }

  const userRef = doc(db, 'users', uid);
  await updateDoc(userRef, {
    status: 'suspended',
    suspensionReason: reason,
    suspendedAt: new Date().toISOString(),
    updatedAt: new Date().toISOString()
  });
  return { success: true, reason };
}

export async function unsuspendUser(uid) {
  const userRef = doc(db, 'users', uid);
  await updateDoc(userRef, {
    status: 'active',
    suspensionReason: null,
    unsuspendedAt: new Date().toISOString(),
    updatedAt: new Date().toISOString()
  });
  return { success: true };
}

export async function approveDevice(uid, hwid) {
  if (!hwid) throw new Error('Invalid HWID.');
  const userRef = doc(db, 'users', uid);
  const snap = await getDoc(userRef);
  if (!snap.exists()) throw new Error('User not found.');

  const current = snap.data();
  const existingList = Array.isArray(current.authorizedDeviceIds) ? current.authorizedDeviceIds : [];
  if (!existingList.includes(hwid)) {
    existingList.push(hwid);
  }

  await updateDoc(userRef, {
    authorizedDeviceIds: existingList,
    pendingDeviceId: null,
    updatedAt: new Date().toISOString()
  });
  return { success: true, devices: existingList };
}

export async function removeDevice(uid, hwid) {
  const userRef = doc(db, 'users', uid);
  const snap = await getDoc(userRef);
  if (!snap.exists()) throw new Error('User not found.');

  const current = snap.data();
  const existingList = (Array.isArray(current.authorizedDeviceIds) ? current.authorizedDeviceIds : []).filter(d => d !== hwid);

  await updateDoc(userRef, {
    authorizedDeviceIds: existingList,
    updatedAt: new Date().toISOString()
  });
  try {
    await deleteDoc(doc(db, 'users', uid, 'devices', hwid));
  } catch {
    // Subcollection doc may not exist for legacy device records
  }
  return { success: true, devices: existingList };
}

export async function updatePlanSeats(uid, plan, seats) {
  const userRef = doc(db, 'users', uid);
  await updateDoc(userRef, {
    plan: plan || 'Solo',
    seatLimit: Math.max(1, parseInt(seats, 10) || 1),
    updatedAt: new Date().toISOString()
  });
  return { success: true };
}

export async function deleteUser(uid) {
  const userRef = doc(db, 'users', uid);
  await deleteDoc(userRef);
  return { success: true };
}
