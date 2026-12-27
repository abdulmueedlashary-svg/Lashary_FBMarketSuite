# Firestore Schema Specification — Lashary FBMarketSuite (Spark Mode)

## Collection: `users`
**Document Path:** `users/{uid}`

---

### Field Schema:

| Field Name | Type | Description | Client Mutable? |
| :--- | :--- | :--- | :--- |
| `uid` | string | Unique Firebase User ID | Initial create only |
| `email` | string | User's registered email address | Initial create only |
| `displayName` | string | Customer display name | Yes (allowlist update) |
| `status` | string | Lifecycle enum: `pending`, `active`, `suspended`, `expired` | **NO (Admin Only)** |
| `seatLimit` | integer | Number of allowed device seats (Default: `0` for pending) | **NO (Admin Only)** |
| `billingCycle` | string / null | Billing cycle string: `monthly`, `annual`, or `null` | **NO (Admin Only)** |
| `plan` | map / null | Active plan details (`id`, `name`, `price`) or `null` | **NO (Admin Only)** |
| `subscription` | map / null | Activation timestamps (`activatedAt`, `expiresAt`) or `null` | **NO (Admin Only)** |
| `authorizedDeviceIds` | array<string> | List of authorized device IDs. Default: `["ADD_DEVICE_ID_HERE"]` | **NO (Admin Only)** |
| `createdAt` | timestamp | Account creation server timestamp | Initial create only |
| `updatedAt` | timestamp | Last document update timestamp | Yes (via allowlist update) |

---

### Reserved Device Placeholder: `ADD_DEVICE_ID_HERE`
- **Initial State:** Brand-new pending accounts are created with `authorizedDeviceIds: ["ADD_DEVICE_ID_HERE"]`.
- **Purpose:** Serves as a visual placeholder in Firebase Console so the owner immediately sees where approved device IDs must be entered.
- **Rules:**
  - `ADD_DEVICE_ID_HERE` is a reserved string.
  - NEVER authorizes a PC.
  - NEVER matches a real hardware device ID (`LFM-[A-F0-9]{16}`).
  - NEVER counts toward used device seats (`get_valid_authorized_device_ids()` filters it out).

---

### Example Initial Pending Account:
```json
{
  "uid": "USER_FIREBASE_UID",
  "email": "customer@example.com",
  "displayName": "Customer Name",
  "emailVerified": true,
  "status": "pending",
  "seatLimit": 0,
  "billingCycle": null,
  "plan": null,
  "subscription": null,
  "authorizedDeviceIds": [
    "ADD_DEVICE_ID_HERE"
  ],
  "createdAt": "2026-08-08T12:00:00Z",
  "updatedAt": "2026-08-08T12:00:00Z"
}
```

### Example Activated Solo Account (1 Seat):
```json
{
  "uid": "USER_FIREBASE_UID",
  "email": "customer@example.com",
  "displayName": "Customer Name",
  "status": "active",
  "seatLimit": 1,
  "billingCycle": "monthly",
  "plan": { "id": "solo", "name": "Solo", "monthlyPrice": 1600 },
  "subscription": { "activatedAt": "2026-08-08T12:00:00Z", "expiresAt": "2026-09-08T12:00:00Z" },
  "authorizedDeviceIds": [
    "LFM-8F2A9C1D4E5F6A7B"
  ]
}
```
