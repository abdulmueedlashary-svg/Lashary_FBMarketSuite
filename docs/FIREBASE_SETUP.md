# Firebase Setup & Production Configuration Guide

This document outlines the steps required to configure Firebase Authentication and Cloud Firestore for **Lashary FBMarketSuite (v1.0)**.

---

## 1. Firebase Project Creation

1. Open the [Firebase Console](https://console.firebase.google.com/).
2. Click **Add Project** and name it `lashary-fbmarketsuite` (or your preferred production project name).
3. Disable Google Analytics (optional) and click **Create Project**.

---

## 2. Authentication Setup

1. In the left sidebar, navigate to **Build > Authentication**.
2. Click **Get Started**.
3. Under **Sign-in method**, enable the following providers:
   - **Email/Password**: Enable `Email/Password` (Leave `Email link (passwordless sign-in)` disabled).
   - **Google**: Enable `Google`, set your Support Email, and save.

---

## 3. Cloud Firestore Setup

1. Navigate to **Build > Firestore Database**.
2. Click **Create Database**.
3. Select database location (e.g. `nam5 (us-central)` or `asia-south1`) and click **Next**.
4. Start in **Production Mode** (Security rules will be applied in the next step).

---

## 4. Environment Variables Configuration

Copy `.env.example` to `.env` in the root of `Lashary_FBMarketSuite/` and populate client credentials:

```ini
APP_ENV=PRODUCTION
FIREBASE_API_KEY=AIzaSy...
FIREBASE_PROJECT_ID=lashary-fbmarketsuite
FIREBASE_AUTH_DOMAIN=lashary-fbmarketsuite.firebaseapp.com
GOOGLE_OAUTH_CLIENT_ID=...apps.googleusercontent.com
```

> [!IMPORTANT]
> Never package Firebase Admin SDK service account JSON files inside the desktop application binary.
