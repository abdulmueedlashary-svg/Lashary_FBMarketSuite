// -------------------------------------------------------------
// OmniSeller Admin Portal — Crash & Diagnostics Telemetry Engine
// -------------------------------------------------------------

import { db } from './firebase-config.js';
import {
  collection,
  getDocs,
  doc,
  updateDoc,
  deleteDoc
} from 'https://www.gstatic.com/firebasejs/10.8.0/firebase-firestore.js';

export async function fetchAllCrashes() {
  const crashesCol = collection(db, 'telemetry_crashes');
  const snapshot = await getDocs(crashesCol);
  const records = [];

  snapshot.forEach((docSnap) => {
    const data = docSnap.data() || {};
    records.push({
      id: docSnap.id,
      crashId: data.crashId || docSnap.id,
      timestamp: data.timestamp || null,
      errorType: data.errorType || 'Exception',
      errorMessage: data.errorMessage || '',
      stackTrace: data.stackTrace || '',
      systemSpecs: data.systemSpecs || {},
      context: data.context || {},
      appVersion: data.appVersion || '2.0.0',
      platform: data.platform || 'windows-x64',
      resolved: data.resolved === true,
      resolvedAt: data.resolvedAt || null
    });
  });

  // Sort newest first
  records.sort((a, b) => {
    const ta = a.timestamp ? new Date(a.timestamp).getTime() : 0;
    const tb = b.timestamp ? new Date(b.timestamp).getTime() : 0;
    return tb - ta;
  });

  return records;
}

export async function toggleCrashResolved(crashId, currentResolved) {
  const crashRef = doc(db, 'telemetry_crashes', crashId);
  const newResolved = !currentResolved;
  await updateDoc(crashRef, {
    resolved: newResolved,
    resolvedAt: newResolved ? new Date().toISOString() : null
  });
  return { success: true, resolved: newResolved };
}

export async function deleteCrashRecord(crashId) {
  const crashRef = doc(db, 'telemetry_crashes', crashId);
  await deleteDoc(crashRef);
  return { success: true };
}
