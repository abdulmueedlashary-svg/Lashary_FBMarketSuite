# Firestore Security Rules — Lashary FBMarketSuite (Zero-Cost Spark Mode)

These rules enforce strict customer entitlement protection on **Firebase Spark Mode** without requiring Cloud Functions.

1. **Controlled Initial Profile Creation:** Customers can create their own document under `users/{uid}` upon initial sign-up, but ONLY with `status = "pending"`, `seatLimit = 0`, `plan = null`, and `authorizedDeviceIds = ["ADD_DEVICE_ID_HERE"]`.
2. **Strict Profile Updates:** Customers may ONLY update `displayName` and `updatedAt`.
3. **Protected Admin-Only Fields:** `status`, `seatLimit`, `plan`, `billingCycle`, `subscription`, and `authorizedDeviceIds` are protected and can ONLY be modified manually by the owner in Firebase Console.

```javascript
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {

    function isAuthenticated() {
      return request.auth != null;
    }
    
    function isOwner(userId) {
      return isAuthenticated() && request.auth.uid == userId;
    }

    match /users/{userId} {
      allow read: if isOwner(userId);

      allow create: if isOwner(userId)
        && request.resource.data.uid == userId
        && request.resource.data.email == request.auth.token.email
        && request.resource.data.status == 'pending'
        && request.resource.data.seatLimit == 0
        && request.resource.data.plan == null
        && request.resource.data.billingCycle == null
        && request.resource.data.subscription == null
        && request.resource.data.authorizedDeviceIds == ['ADD_DEVICE_ID_HERE']
        && request.resource.data.keys().hasOnly([
            'uid', 'email', 'displayName', 'emailVerified', 'status', 
            'seatLimit', 'billingCycle', 'plan', 'subscription', 
            'authorizedDeviceIds', 'createdAt', 'updatedAt'
          ]);

      allow update: if isOwner(userId)
        && request.resource.data.diff(resource.data).affectedKeys().hasOnly(['displayName', 'updatedAt'])
        && request.resource.data.status == resource.data.status
        && request.resource.data.seatLimit == resource.data.seatLimit
        && request.resource.data.plan == resource.data.plan
        && request.resource.data.authorizedDeviceIds == resource.data.authorizedDeviceIds;

      allow delete: if false;
    }
  }
}
```
