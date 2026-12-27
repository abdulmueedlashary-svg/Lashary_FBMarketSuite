# Hardened Firebase Cloud Functions Design

This document details the architecture and implementation for trusted backend Cloud Functions: `provisionUser` and `registerDevice`.

---

## 1. Cloud Function: `provisionUser`

### Purpose:
Safely provisions new customer profile documents under `users/{uid}` immediately after user sign-up or first login. Client SDKs cannot set their own `status`, `seatLimit`, `plan`, or `subscription`.

```javascript
const functions = require("firebase-functions");
const admin = require("firebase-admin");
if (!admin.apps.length) admin.initializeApp();

exports.provisionUser = functions.https.onCall(async (data, context) => {
  // 1. Require authenticated user
  if (!context.auth) {
    throw new functions.https.HttpsError("unauthenticated", "Authentication required.");
  }

  const uid = context.auth.uid; // Derived strictly from auth token
  const email = context.auth.token.email || "";
  const displayName = (data && data.displayName) ? String(data.displayName).substring(0, 100) : (email.split("@")[0] || "Customer");

  const db = admin.firestore();
  const userRef = db.collection("users").doc(uid);

  const doc = await userRef.get();
  if (doc.exists) {
    return { success: true, message: "Profile already exists." };
  }

  // 2. Initial pending profile with seatLimit = 0
  const newProfile = {
    uid: uid,
    email: email,
    displayName: displayName,
    emailVerified: context.auth.token.email_verified || false,
    status: "pending",
    seatLimit: 0,
    billingCycle: null,
    plan: null,
    subscription: null,
    createdAt: admin.firestore.FieldValue.serverTimestamp(),
    updatedAt: admin.firestore.FieldValue.serverTimestamp()
  };

  await userRef.set(newProfile);
  return { success: true, message: "User profile provisioned in pending state." };
});
```

---

## 2. Cloud Function: `registerDevice`

### Purpose:
Transactionally validates seat availability and provisions device seat documents under `users/{uid}/devices/{deviceId}`.

```javascript
exports.registerDevice = functions.https.onCall(async (data, context) => {
  // 1. Verify authenticated token
  if (!context.auth) {
    throw new functions.https.HttpsError("unauthenticated", "Authentication required.");
  }

  const uid = context.auth.uid; // Derived strictly from token
  const rawDeviceId = data ? String(data.deviceId || "") : "";
  const rawDeviceName = data ? String(data.deviceName || "") : "";
  const rawOsVersion = data ? String(data.osVersion || "") : "";

  // 2. Strict Input Validation
  const deviceIdRegex = /^LFM-[A-F0-9]{16}$/;
  if (!deviceIdRegex.test(rawDeviceId) || rawDeviceId.length !== 20) {
    throw new functions.https.HttpsError("invalid-argument", "Invalid device ID format.");
  }

  const deviceName = rawDeviceName.substring(0, 100) || "Windows Workstation";
  const osVersion = rawOsVersion.substring(0, 100) || "Windows";

  const db = admin.firestore();
  const userRef = db.collection("users").doc(uid);
  const devicesRef = userRef.collection("devices");

  return await db.runTransaction(async (transaction) => {
    // 3. Read parent user doc
    const userDoc = await transaction.get(userRef);
    if (!userDoc.exists) {
      throw new functions.https.HttpsError("not-found", "User profile not found.");
    }

    const userData = userDoc.data();

    // 4. Require status == "active"
    if (userData.status !== "active") {
      throw new functions.https.HttpsError(
        "permission-denied",
        "Account is pending activation or subscription is inactive."
      );
    }

    // 5. Subscription Expiration Check
    if (userData.subscription && userData.subscription.expiresAt) {
      const expiresAtMs = new Date(userData.subscription.expiresAt).getTime();
      if (!isNaN(expiresAtMs) && expiresAtMs < Date.now()) {
        throw new functions.https.HttpsError("permission-denied", "Subscription has expired.");
      }
    }

    const seatLimit = userData.seatLimit || 0;
    const deviceDocRef = devicesRef.doc(rawDeviceId);
    const targetDeviceDoc = await transaction.get(deviceDocRef);

    if (targetDeviceDoc.exists) {
      // Update session lastSeenAt using Server Timestamp
      transaction.update(deviceDocRef, {
        lastSeenAt: admin.firestore.FieldValue.serverTimestamp()
      });
      return { success: true, message: "Device session updated." };
    }

    // 6. Transactional Seat Count Check
    const allDevicesSnap = await transaction.get(devicesRef);
    const currentDeviceCount = allDevicesSnap.size;

    if (currentDeviceCount >= seatLimit) {
      throw new functions.https.HttpsError(
        "resource-exhausted",
        `Seat limit reached (${currentDeviceCount}/${seatLimit}).`
      );
    }

    // 7. Register Hardware Seat Document
    transaction.set(deviceDocRef, {
      deviceId: rawDeviceId,
      deviceName: deviceName,
      osVersion: osVersion,
      registeredAt: admin.firestore.FieldValue.serverTimestamp(),
      lastSeenAt: admin.firestore.FieldValue.serverTimestamp()
    });

    return {
      success: true,
      message: `Device registered successfully (${currentDeviceCount + 1}/${seatLimit}).`
    };
  });
});
```

---

## 3. Firebase Deployment Prerequisites
- Cloud Functions deployment requires the **Firebase Blaze (Pay-as-you-go)** billing plan.
- Command to deploy: `firebase deploy --only functions`
