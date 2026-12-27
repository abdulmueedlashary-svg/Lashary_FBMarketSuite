# OmniSeller Firebase Security Hardening Bundle

The canonical Firebase configuration lives at the repository root (`firebase.json`, `firestore.rules`, and `functions/index.js`) and is mirrored here for easy reference.

## Security & Function Coverage
- `firestore.rules` — Blocks client tampering on `status`, `expiresAt`, `seatLimit`, `authorizedDeviceIds`, `authorizedDevices`, `demoUsed`, `plan`, and `role`; scopes `users/{uid}` and `supportThreads/{uid}/messages/{msgId}` (`sender == "customer"`) to the signed-in owner; locks `/admins`, `/licenses`, `/broadcasts`, and `/telemetry_crashes`.
- `functions/index.js` — Hardened HTTPS Callable endpoints:
  - `provisionUser`: Provisions initial pending `users/{uid}` document (`seatLimit: 0`, `demoUsed: false`).
  - `activateDemo`: Transactional one-time complimentary trial grant (`demoUsed` guard + initial `LFM-` HWID seat binding).
  - `registerDevice`: Transactional HWID seat binding under `users/{uid}/devices/{deviceId}` synchronized with `authorizedDeviceIds`.

## Deploy Commands (run as the `lashary-fbmarketsuite` Firebase owner)
```bash
firebase login --reauth
firebase use lashary-fbmarketsuite
npm install --prefix functions
firebase deploy --only firestore:rules,functions
```
