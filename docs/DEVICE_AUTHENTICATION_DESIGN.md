# Future Production Device Proof Architecture Design

This document specifies the target cryptography architecture for **Device Proof Authentication** in post-v1.0 production releases.

---

## 1. Objective
To prevent hardware spoofing where an unauthorized machine mimics a valid `deviceId` string (`LFM-XXXXXXXX...`), the system will implement asymmetric public/private key proof-of-possession.

---

## 2. Cryptographic Components

```
+-----------------------------------------------------------------------------------+
| Desktop Client Environment                                                         |
|                                                                                   |
| 1. Hardware ID Hash: LFM-8F2A9C1D4E5F6A7B                                        |
| 2. Per-Install Keypair: RSA-2048 / Ed25519                                        |
|    - Private Key: Encrypted via Windows DPAPI / CNG Key Storage Provider          |
|    - Public Key: Registered in Firestore under users/{uid}/devices/{deviceId}     |
+-----------------------------------------------------------------------------------+
                                         │
                   Device Proof Challenge Handshake
                                         │
                                         ▼
+-----------------------------------------------------------------------------------+
| Backend Server / Cloud Function Validation                                        |
|                                                                                   |
| 1. Server generates random nonce: SHA256(timestamp + random_bytes)                |
| 2. Client signs nonce using local Private Key                                     |
| 3. Cloud Function verifies signature against stored Public Key                    |
+-----------------------------------------------------------------------------------+
```

---

## 3. Protocol Flow

### Phase A: Keypair Generation & Registration
1. Upon first execution on a Windows machine, `DeviceService` generates an asymmetric keypair (Ed25519 or RSA-2048).
2. The **Private Key** is written to `%LOCALAPPDATA%\Lashary\FBMarketSuite\keys\device.key` encrypted using Windows Data Protection API (DPAPI).
3. The **Public Key** (`publicKeyPem`) is submitted to `registerDevice` Cloud Function during seat registration.

### Phase B: Challenge/Response Session Handshake
1. Before unlocking automation features, client requests a challenge nonce from server.
2. Server returns a 32-byte cryptographically secure random string + 60-second expiration.
3. Client signs the challenge string: `signature = Sign(privateKey, nonce)`.
4. Client passes `(deviceId, nonce, signature)` to backend.
5. Cloud Function verifies `Verify(publicKey, nonce, signature)`. If valid, session token is granted.

---

## 4. Key Storage Security on Windows
- Uses Windows DPAPI (`CryptProtectData` / `NCrypt`) so that key material cannot be copied to another machine. If files are copied to another PC, DPAPI decryption fails.
