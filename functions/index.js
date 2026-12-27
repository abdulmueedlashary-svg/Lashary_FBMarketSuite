/**
 * Lashary FBMarketSuite — Hardened Cloud Functions Backend
 *
 * Functions:
 * 1. provisionUser: Safely provisions new customer documents under `users/{uid}` with status="pending" and seatLimit=0.
 * 2. activateDemo: Transactionally grants a one-time demo trial tied to the verified account + initial HWID.
 * 3. registerDevice: Transactionally checks seat availability and provisions device seat documents + `authorizedDeviceIds`.
 */

const functions = require("firebase-functions/v1");
const { getApps, initializeApp } = require("firebase-admin/app");
const { FieldValue, getFirestore } = require("firebase-admin/firestore");

if (!getApps().length) {
  initializeApp();
}

function readInput(data, fields) {
  if (data == null) return {};
  if (typeof data !== "object" || Array.isArray(data)) {
    throw new functions.https.HttpsError("invalid-argument", "Expected an object.");
  }
  const input = Object.create(null);
  for (const [key, value] of Object.entries(data)) {
    if (!Object.hasOwn(fields, key) || typeof value !== "string" || value.length > fields[key]) {
      throw new functions.https.HttpsError("invalid-argument", "Unexpected or oversized field.");
    }
    const normalized = value.normalize("NFKC").trim();
    if (normalized.length > fields[key]) {
      throw new functions.https.HttpsError("invalid-argument", "Field is too long after normalization.");
    }
    input[key] = normalized;
  }
  return input;
}

/**
 * Cloud Function: provisionUser
 * Creates user profile document in pending state if it does not already exist.
 * Atomic and race-safe.
 */
exports.provisionUser = functions.https.onCall(async (data, context) => {
  // 1. Require authenticated Firebase user
  if (!context.auth) {
    throw new functions.https.HttpsError(
      "unauthenticated",
      "Authentication required to provision user."
    );
  }

  const uid = context.auth.uid; // Derived strictly from auth token
  const email = context.auth.token.email || "";
  const input = readInput(data, { displayName: 100 });
  const displayName = input.displayName || "Customer";

  const db = getFirestore();
  const userRef = db.collection("users").doc(uid);

  return await db.runTransaction(async (transaction) => {
    const userDoc = await transaction.get(userRef);

    // 2. Race Safety: If profile already exists, return existing status without overwriting
    if (userDoc.exists) {
      return {
        success: true,
        message: "User profile already exists.",
        status: userDoc.data().status || "pending"
      };
    }

    // 3. Create initial pending profile document
    const newProfile = {
      uid: uid,
      email: email,
      displayName: displayName,
      emailVerified: context.auth.token.email_verified === true,
      status: "pending",
      seatLimit: 0,
      demoUsed: false,
      demo_used: false,
      authorizedDeviceIds: [],
      billingCycle: null,
      plan: null,
      subscription: null,
      createdAt: FieldValue.serverTimestamp(),
      updatedAt: FieldValue.serverTimestamp()
    };

    transaction.set(userRef, newProfile);

    return {
      success: true,
      message: "User profile provisioned in pending state.",
      status: "pending"
    };
  });
});

const DEVICE_ID_REGEX = /^(LFM|HWID)-[A-F0-9]{16}$/;
const PLACEHOLDER_DEVICE_ID = "ADD_DEVICE_ID_HERE";

function normalizeDeviceId(value) {
  const clean = String(value || "").trim().toUpperCase();
  return DEVICE_ID_REGEX.test(clean) ? clean : "";
}

function readMixedInput(data, specs) {
  if (data == null) return {};
  if (typeof data !== "object" || Array.isArray(data)) {
    throw new functions.https.HttpsError("invalid-argument", "Expected an object.");
  }
  const input = Object.create(null);
  for (const [key, value] of Object.entries(data)) {
    if (!Object.hasOwn(specs, key)) {
      throw new functions.https.HttpsError("invalid-argument", `Unexpected field: ${key}`);
    }
    const spec = specs[key];
    if (spec === "number") {
      if (typeof value !== "number" || !Number.isFinite(value)) {
        throw new functions.https.HttpsError("invalid-argument", `Invalid numeric field: ${key}`);
      }
      input[key] = value;
    } else {
      if (typeof value !== "string" || value.length > spec) {
        throw new functions.https.HttpsError("invalid-argument", `Unexpected or oversized field: ${key}`);
      }
      const normalized = value.normalize("NFKC").trim();
      if (normalized.length > spec) {
        throw new functions.https.HttpsError("invalid-argument", "Field is too long after normalization.");
      }
      input[key] = normalized;
    }
  }
  return input;
}

/**
 * Cloud Function: activateDemo
 * Transactionally activates a one-time complimentary trial license (`1..=72` hours).
 */
exports.activateDemo = functions.https.onCall(async (data, context) => {
  if (!context.auth) {
    throw new functions.https.HttpsError("unauthenticated", "Sign in before activating a trial.");
  }
  if (context.auth.token.email_verified !== true) {
    throw new functions.https.HttpsError(
      "permission-denied",
      "Verify your email address first before activating a 24h trial."
    );
  }

  const uid = context.auth.uid;
  const email = context.auth.token.email || "";
  const input = readMixedInput(data, {
    hours: "number",
    deviceId: 32,
    hwid: 32,
    deviceName: 100,
    osVersion: 100
  });
  const clampedHours = Math.max(1, Math.min(72, Math.trunc(input.hours || 24)));
  const rawDeviceId = normalizeDeviceId(input.deviceId || input.hwid);
  const deviceName = input.deviceName || "Windows Workstation";
  const osVersion = input.osVersion || "Windows";

  const db = getFirestore();
  const userRef = db.collection("users").doc(uid);

  return await db.runTransaction(async (transaction) => {
    const userDoc = await transaction.get(userRef);
    const userData = userDoc.exists ? (userDoc.data() || {}) : {};

    if (userData.status === "suspended") {
      throw new functions.https.HttpsError(
        "permission-denied",
        userData.suspensionReason || "Account suspended by administrator."
      );
    }
    if (userData.demoUsed === true || userData.demo_used === true) {
      throw new functions.https.HttpsError(
        "already-exists",
        "Free demo trial has already been used on this account. Please select a plan."
      );
    }
    if (userData.status === "active" && userData.expiresAt) {
      const existingExp = new Date(userData.expiresAt).getTime();
      if (Number.isFinite(existingExp) && existingExp > Date.now()) {
        throw new functions.https.HttpsError(
          "failed-precondition",
          "An active license already exists on this account."
        );
      }
    }

    const nowMs = Date.now();
    const nowIso = new Date(nowMs).toISOString();
    const expiresAt = new Date(nowMs + clampedHours * 3600 * 1000).toISOString();
    const planName = `${clampedHours}-Hour Free Demo`;
    const billingCycle = `demo_${clampedHours}h`;
    const authorizedDeviceIds = rawDeviceId ? [rawDeviceId] : [];

    transaction.set(
      userRef,
      {
        uid,
        email: userData.email || email,
        displayName: userData.displayName || (email.split("@")[0] || "Customer"),
        emailVerified: true,
        status: "active",
        billingCycle,
        seatLimit: 1,
        demoUsed: true,
        demo_used: true,
        demo_activated_at: nowIso,
        expiresAt,
        authorizedDeviceIds,
        plan: {
          plan_id: "demo",
          plan_name: planName,
          billing_cycle: billingCycle,
          activated_at: nowIso,
          expires_at: expiresAt
        },
        updatedAt: FieldValue.serverTimestamp()
      },
      { merge: true }
    );

    if (rawDeviceId) {
      transaction.set(userRef.collection("devices").doc(rawDeviceId), {
        deviceId: rawDeviceId,
        deviceName,
        osVersion,
        registeredAt: FieldValue.serverTimestamp(),
        lastSeenAt: FieldValue.serverTimestamp()
      });
    }

    return {
      success: true,
      expiresAt,
      planId: "demo",
      status: "active",
      deviceId: rawDeviceId || null
    };
  });
});

/**
 * Cloud Function: registerDevice
 * Transactionally registers hardware seat documents under `users/{uid}/devices/{deviceId}`
 * and mirrors clean device IDs onto `users/{uid}.authorizedDeviceIds`.
 */
exports.registerDevice = functions.https.onCall(async (data, context) => {
  // 1. Require authenticated user
  if (!context.auth) {
    throw new functions.https.HttpsError(
      "unauthenticated",
      "Authentication required to register device."
    );
  }

  const uid = context.auth.uid;
  if (context.auth.token.email_verified !== true) {
    throw new functions.https.HttpsError("permission-denied", "Verify your email before registering a device.");
  }
  const input = readInput(data, { deviceId: 32, hwid: 32, deviceName: 100, osVersion: 100 });
  const rawDeviceId = normalizeDeviceId(input.deviceId || input.hwid);

  // 2. Format & Length Validations
  if (!rawDeviceId) {
    throw new functions.https.HttpsError(
      "invalid-argument",
      "Valid device ID format (LFM-XXXXXXXXXXXXXXXX or HWID-XXXXXXXXXXXXXXXX) is required."
    );
  }

  const deviceName = input.deviceName || "Windows Workstation";
  const osVersion = input.osVersion || "Windows";

  const db = getFirestore();
  const userRef = db.collection("users").doc(uid);
  const devicesRef = userRef.collection("devices");

  return await db.runTransaction(async (transaction) => {
    // 3. Read parent user doc
    const userDoc = await transaction.get(userRef);
    if (!userDoc.exists) {
      throw new functions.https.HttpsError(
        "not-found",
        "User profile not found."
      );
    }

    const userData = userDoc.data();

    // 4. Require status === "active"
    if (userData.status !== "active") {
      throw new functions.https.HttpsError(
        "permission-denied",
        "Account is pending activation or subscription is inactive."
      );
    }

    // 5. Subscription Timestamp Expiration Check
    const expiresObj = userData.expiresAt ?? userData.subscription?.expiresAt;
    if (expiresObj != null && expiresObj !== "") {
      let expiresMs = 0;

      if (typeof expiresObj.toMillis === "function") {
        expiresMs = expiresObj.toMillis();
      } else if (typeof expiresObj === "string") {
        expiresMs = new Date(expiresObj).getTime();
      } else if (typeof expiresObj === "number") {
        expiresMs = expiresObj;
      }

      if (!Number.isFinite(expiresMs) || expiresMs <= Date.now()) {
        throw new functions.https.HttpsError(
          "permission-denied",
          "Subscription has expired."
        );
      }
    }

    const seatLimit = Number.isSafeInteger(userData.seatLimit) ? userData.seatLimit : 0;
    const deviceDocRef = devicesRef.doc(rawDeviceId);
    const targetDeviceDoc = await transaction.get(deviceDocRef);
    const existingIds = (Array.isArray(userData.authorizedDeviceIds) ? userData.authorizedDeviceIds : [])
      .map((d) => normalizeDeviceId(d))
      .filter((d) => d && d !== PLACEHOLDER_DEVICE_ID);

    // 6. Existing device: ensure authorizedDeviceIds includes it and refresh session timestamp
    if (targetDeviceDoc.exists || existingIds.includes(rawDeviceId)) {
      if (targetDeviceDoc.exists) {
        const lastSeen = targetDeviceDoc.get("lastSeenAt")?.toMillis?.() ?? 0;
        if (Date.now() - lastSeen >= 30_000) {
          transaction.update(deviceDocRef, {
            lastSeenAt: FieldValue.serverTimestamp()
          });
        }
      } else {
        transaction.set(deviceDocRef, {
          deviceId: rawDeviceId,
          deviceName,
          osVersion,
          registeredAt: FieldValue.serverTimestamp(),
          lastSeenAt: FieldValue.serverTimestamp()
        });
      }
      if (!existingIds.includes(rawDeviceId)) {
        transaction.update(userRef, {
          authorizedDeviceIds: [...existingIds, rawDeviceId],
          updatedAt: FieldValue.serverTimestamp()
        });
      }
      return {
        success: true,
        message: "Device session verified."
      };
    }

    // 7. New device registration: Check transactional seat limit across subcollection + array
    const allDevicesSnap = await transaction.get(devicesRef);
    const mergedSet = new Set(existingIds);
    allDevicesSnap.forEach((docSnap) => {
      const id = normalizeDeviceId(docSnap.id);
      if (id) mergedSet.add(id);
    });
    const currentDeviceCount = mergedSet.size;

    if (currentDeviceCount >= seatLimit) {
      throw new functions.https.HttpsError(
        "resource-exhausted",
        `Seat limit reached (${currentDeviceCount}/${seatLimit}). Contact support to add seats or reset devices.`
      );
    }

    // 8. Register hardware seat document and synchronize authorizedDeviceIds for Admin Portal
    transaction.set(deviceDocRef, {
      deviceId: rawDeviceId,
      deviceName: deviceName,
      osVersion: osVersion,
      registeredAt: FieldValue.serverTimestamp(),
      lastSeenAt: FieldValue.serverTimestamp()
    });
    transaction.update(userRef, {
      authorizedDeviceIds: [...mergedSet, rawDeviceId],
      updatedAt: FieldValue.serverTimestamp()
    });

    return {
      success: true,
      message: `Device registered successfully (${currentDeviceCount + 1}/${seatLimit}).`
    };
  });
});
