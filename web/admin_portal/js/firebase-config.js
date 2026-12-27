// -------------------------------------------------------------
// LasharyAdminPortal — Firebase v10 Modular Configuration
// -------------------------------------------------------------

import { initializeApp } from 'https://www.gstatic.com/firebasejs/10.8.0/firebase-app.js';
import {
  getAuth,
  signInWithEmailAndPassword,
  signOut,
  onAuthStateChanged
} from 'https://www.gstatic.com/firebasejs/10.8.0/firebase-auth.js';
import {
  getFirestore,
  collection,
  doc,
  getDoc,
  getDocs,
  setDoc,
  updateDoc,
  deleteDoc,
  onSnapshot
} from 'https://www.gstatic.com/firebasejs/10.8.0/firebase-firestore.js';

export const firebaseConfig = {
  apiKey: 'AIzaSyD5-UwgFrkzCwJ8Y1FlSBF8iIPvk5lqWy4',
  authDomain: 'lashary-fbmarketsuite.firebaseapp.com',
  projectId: 'lashary-fbmarketsuite',
  storageBucket: 'lashary-fbmarketsuite.appspot.com',
  messagingSenderId: '783022901550',
  appId: '1:783022901550:web:48a7353b3b27b3d9cbbd37'
};

// Initialize Firebase
export const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const db = getFirestore(app);

// Authorized Administrator Emails
export const AUTHORIZED_ADMINS = [
  'errorcodelagfix@gmail.com',
  'aswadammar3029@gmail.com'
];

function normalizeEmail(email) {
  if (typeof email !== 'string' || email.length > 254) return '';
  return email.trim().normalize('NFKC').toLowerCase();
}

export function isAuthorizedAdmin(email) {
  return AUTHORIZED_ADMINS.includes(normalizeEmail(email));
}

// Authentication Wrappers
export async function loginAdmin(email, password) {
  const normEmail = normalizeEmail(email);
  if (!isAuthorizedAdmin(normEmail)) {
    throw new Error('Access Denied: This email is not an authorized administrator.');
  }
  const userCredential = await signInWithEmailAndPassword(auth, normEmail, password);
  if (userCredential.user.emailVerified !== true) {
    await signOut(auth);
    throw new Error('Verify the administrator email before signing in.');
  }
  return userCredential.user;
}

export async function logoutAdmin() {
  await signOut(auth);
}

export function subscribeAuthState(callback) {
  return onAuthStateChanged(auth, async (user) => {
    if (user) {
      if (user.emailVerified === true && isAuthorizedAdmin(user.email)) {
        callback(user);
      } else {
        await signOut(auth);
        callback(null, 'Unauthorized administrator account.');
      }
    } else {
      callback(null);
    }
  });
}
