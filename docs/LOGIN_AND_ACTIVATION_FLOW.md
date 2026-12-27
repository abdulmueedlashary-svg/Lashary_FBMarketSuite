# Login and activation flow

1. The customer signs in or creates an account with email and password.
2. A new customer verifies their email through the Firebase verification link.
3. After verification, the app automatically creates `users/{uid}` in Firestore with:
   - `status: pending`
   - `seatLimit: 0`
   - `authorizedDeviceIds: ["ADD_DEVICE_ID_HERE"]`
4. The customer selects monthly or annual billing and chooses a plan.
5. The customer opens WhatsApp from the app. The prepared message includes their account ID, requested plan, seat count, device ID, operating system, and app version.
6. Support provides the bank name and account number. The customer completes payment.
7. The owner confirms payment in Firebase, changes the account status, sets the seat limit, and replaces the device placeholder with approved `LFM-...` device IDs.
8. The customer clicks **Refresh Account Status**. The app reads Firestore and routes them to the appropriate screen.
9. The Firebase session is stored locally with DPAPI protection for the refresh token. On future launches, the app shows a secure restoration screen and routes the customer automatically without flashing the Sign In page.

No Cloud Functions or Blaze billing are required for this v1.0 Spark-mode flow.
