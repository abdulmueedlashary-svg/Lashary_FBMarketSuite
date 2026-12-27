import base64
import json
import sys
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Tuple, Optional, Dict, Any
from fbmarketsuite.firebase.firebase_config import FirebaseConfig
from fbmarketsuite.firebase.firebase_auth_rest import FirebaseAuthREST
from fbmarketsuite.firebase.firestore_rest import FirestoreREST
from fbmarketsuite.firebase.token_manager import TokenManager
from fbmarketsuite.licensing.account_status import AccountStatus
from fbmarketsuite.models.user import UserProfile
from fbmarketsuite.models.plan import SubscriptionPlan
from fbmarketsuite.licensing.plan_models import PlanRegistry


class AuthService:
    """High-level authentication manager coordinating Firebase Auth and Firestore profiles."""

    def __init__(self, config: Optional[FirebaseConfig] = None):
        self.config = config or FirebaseConfig.load_from_env()
        self.auth_rest = FirebaseAuthREST(self.config)
        self.firestore_rest = FirestoreREST(self.config)
        self.current_user: Optional[UserProfile] = None

    @staticmethod
    def _valid_credentials(email: str, password: str) -> bool:
        return (
            isinstance(email, str)
            and isinstance(password, str)
            and 0 < len(email) <= 254
            and 0 < len(password) <= 4096
            and len(unicodedata.normalize("NFKC", email).casefold()) <= 254
            and not any(ord(char) < 32 or ord(char) == 127 for char in email)
        )

    def sign_in(self, email: str, password: str) -> Tuple[bool, Optional[UserProfile], str]:
        """Performs email/password sign-in and loads Firestore customer profile."""
        if not self._valid_credentials(email, password):
            return False, None, "Enter a valid email and password."
        success, auth_data, msg = self.auth_rest.sign_in_with_password(email, password)
        if not success:
            return False, None, msg

        uid = auth_data.get("localId", "")
        id_token = auth_data.get("idToken", "")
        refresh_token = auth_data.get("refreshToken", "")

        # Save session
        TokenManager.save_session(uid, email, id_token, refresh_token)

        # Check authoritative Firebase Auth lookup for email_verified status
        ok_info, acc_info, _ = self.auth_rest.get_account_info(id_token)
        email_verified = ok_info and acc_info.get("emailVerified") is True

        # Fetch Firestore profile
        ok_prof, profile, prof_msg = self.firestore_rest.get_user_profile(uid, id_token)
        if ok_prof and profile:
            profile.email = email
            profile.email_verified = email_verified
            self.current_user = profile
            try:
                TokenManager.save_cached_profile(profile.to_dict())
            except Exception:
                pass
            return True, profile, "Successfully authenticated."

        # Fallback pending profile
        fallback_profile = UserProfile(
            uid=uid, email=email, display_name=email.split("@")[0],
            email_verified=email_verified, status=AccountStatus.PENDING
        )
        self.current_user = fallback_profile
        try:
            TokenManager.save_cached_profile(fallback_profile.to_dict())
        except Exception:
            pass
        return True, fallback_profile, "Authenticated (Pending Firestore profile)."

    def sign_in_with_google(
        self, timeout_seconds: int = 120
    ) -> Tuple[bool, Optional[UserProfile], str]:
        """Launches system browser PKCE OAuth flow, federates with Firebase, and establishes session."""
        from fbmarketsuite.auth.google_auth import GoogleAuthHandler
        handler = GoogleAuthHandler(self.config)
        ok, auth_data, msg = handler.authenticate_via_system_browser(timeout_seconds=timeout_seconds)
        if not ok:
            return False, None, msg
        return self.complete_google_sign_in(auth_data)

    def complete_google_sign_in(
        self, auth_data: Dict[str, Any]
    ) -> Tuple[bool, Optional[UserProfile], str]:
        """Persists a Firebase Google session and loads its customer profile."""
        uid = str(auth_data.get("localId", "")).strip()
        email = str(auth_data.get("email", "")).strip()
        id_token = str(auth_data.get("idToken", "")).strip()
        refresh_token = str(auth_data.get("refreshToken", "")).strip()
        if not uid or not email or not id_token:
            return False, None, "Google Sign-In returned an incomplete Firebase session."

        def email_key(value: str) -> str:
            return unicodedata.normalize("NFKC", value).casefold()

        ok_info, account_info, error = self.auth_rest.get_account_info(id_token)
        mock_identity = self.config.is_mock and error == "ACCOUNT_LOOKUP_MISSING_USER"
        if not mock_identity and (not ok_info or account_info.get("emailVerified") is not True):
            return False, None, "Firebase could not verify the email for this Google session."
        if self.config.is_mock:
            # The development provider can return a minimal identity record.
            canonical_uid = account_info.get("localId", uid)
            canonical_email = account_info.get("email", email)
        else:
            canonical_uid = account_info.get("localId")
            canonical_email = account_info.get("email")
        if (
            canonical_uid != uid
            or not isinstance(canonical_email, str)
            or email_key(canonical_email) != email_key(email)
        ):
            return False, None, "Google account details did not match the verified Firebase account."
        email = canonical_email
        email_verified = True
        TokenManager.save_session(uid, email, id_token, refresh_token)

        ok_profile, profile, _ = self.firestore_rest.get_user_profile(uid, id_token)
        if ok_profile and profile:
            profile.email = email
            profile.email_verified = email_verified
            self.current_user = profile
            try:
                TokenManager.save_cached_profile(profile.to_dict())
            except Exception:
                pass
            return True, profile, "Successfully authenticated with Google."

        user = UserProfile(
            uid=uid,
            email=email,
            display_name=str(auth_data.get("displayName", "")).strip() or email.split("@")[0],
            email_verified=email_verified,
            status=AccountStatus.PENDING,
        )
        try:
            self.firestore_rest.create_user_profile(user, id_token)
        except Exception:
            pass
        self.current_user = user
        try:
            TokenManager.save_cached_profile(user.to_dict())
        except Exception:
            pass
        return True, user, "Authenticated with Google."

    def sign_up(self, email: str, password: str, display_name: str = "") -> Tuple[bool, str]:
        """Registers new user account and triggers authoritative Firebase email verification."""
        if not self._valid_credentials(email, password):
            return False, "Enter a valid email and password."
        if not isinstance(display_name, str) or len(display_name) > 100:
            return False, "Display name must contain at most 100 characters."
        display_name = unicodedata.normalize("NFKC", display_name).strip()
        if len(display_name) > 100:
            return False, "Display name must contain at most 100 characters."
        success, auth_data, msg = self.auth_rest.sign_up(email, password)
        if not success:
            return False, msg

        uid = auth_data.get("localId", "")
        id_token = auth_data.get("idToken", "")
        refresh_token = auth_data.get("refreshToken", "")
        email = auth_data.get("email") or email

        # Save session so verification flows have stored ID token
        TokenManager.save_session(uid, email, id_token, refresh_token)
        self.current_user = UserProfile(
            uid=uid,
            email=email,
            display_name=display_name.strip() or email.split("@")[0],
            email_verified=False,
            status=AccountStatus.PENDING,
        )

        # Provision initial profile in Firestore
        try:
            self.firestore_rest.create_user_profile(self.current_user, id_token)
        except Exception:
            pass

        # Send verification email immediately
        ok_ver, ver_msg = self.auth_rest.send_email_verification(id_token)
        if not ok_ver:
            # Safe diagnostic output
            sys.stderr.write(f"[AuthService] Signup email verification trigger notice for {email}: {ver_msg}\n")

        return True, "Account created successfully. Verification email sent."

    @staticmethod
    def _should_refresh_token(error_message: str) -> bool:
        """Limits retries to Firebase errors that genuinely require a new ID token."""
        normalized = (error_message or "").upper()
        indicators = (
            "INVALID_ID_TOKEN",
            "TOKEN_EXPIRED",
            "EXPIRED",
            "UNAUTHENTICATED",
            "UNAUTHORIZED",
            "PERMISSION_DENIED",
            "401",
            "HTTP ERROR 401",
            "403",
            "HTTP ERROR 403",
            "AUTH",
        )
        return any(ind in normalized for ind in indicators)

    def get_valid_id_token(self, session: Optional[Dict[str, Any]] = None) -> Tuple[bool, str, str]:
        """
        Returns a verified non-expired ID token from session, refreshing it proactively
        if expired or within 2 minutes of expiration.
        """
        if session is None:
            session = TokenManager.get_session()
        if not session or not session.get("id_token"):
            return False, "", "No active session."

        id_token = session.get("id_token", "")
        refresh_token = session.get("refresh_token", "")
        is_expired = False
        try:
            parts = id_token.split(".")
            if len(parts) == 3:
                payload_b64 = parts[1] + "=" * (-len(parts[1]) % 4)
                payload = json.loads(base64.urlsafe_b64decode(payload_b64).decode("utf-8"))
                exp = payload.get("exp", 0)
                if time.time() >= (exp - 120):  # Proactively refresh if < 2 mins left
                    is_expired = True
            else:
                is_expired = True
        except Exception:
            is_expired = True

        if is_expired and refresh_token:
            ok_ref, new_token, err_ref = self._refresh_session_once(session)
            if ok_ref:
                return True, new_token, ""
            return False, "", err_ref

        return True, id_token, ""

    def _refresh_session_once(self, session: Dict[str, Any]) -> Tuple[bool, str, str]:
        """Refreshes and persists an ID token exactly once for the caller."""
        refresh_token = session.get("refresh_token", "")
        if not refresh_token:
            return False, "", "Your session expired. Please sign in again."

        ok, data, error = self.auth_rest.refresh_id_token(refresh_token)
        if not ok:
            return False, "", error or "Your session expired. Please sign in again."

        id_token = data.get("id_token") or data.get("idToken", "")
        rotated_refresh_token = data.get("refresh_token") or data.get("refreshToken") or refresh_token
        if not id_token:
            return False, "", "TOKEN_REFRESH_FAILED"

        TokenManager.save_session(
            session.get("uid", ""),
            session.get("email", ""),
            id_token,
            rotated_refresh_token,
        )
        return True, id_token, ""

    def resend_verification_email(self) -> Tuple[bool, str]:
        """Resends verification email using active or refreshed ID token."""
        session = TokenManager.get_session()
        if not session or not session.get("id_token"):
            return False, "No active session. Please sign in again."

        id_token = session.get("id_token", "")
        refresh_token = session.get("refresh_token", "")

        # Attempt verification email
        ok, msg = self.auth_rest.send_email_verification(id_token)
        if not ok and refresh_token and self._should_refresh_token(msg):
            ok_ref, new_id_token, refresh_error = self._refresh_session_once(session)
            if ok_ref:
                ok, msg = self.auth_rest.send_email_verification(new_id_token)
            else:
                msg = refresh_error

        sys.stderr.write(f"[AuthService] Resend verification email result for {session.get('email')}: Success={ok}, Msg='{msg}'\n")
        return ok, msg

    def send_password_reset(self, email: str) -> Tuple[bool, str]:
        """Sends a Firebase password-reset link for a validated email address."""
        return self.auth_rest.send_password_reset(email)

    def check_email_verification_status(self) -> Tuple[bool, bool, str]:
        """
        Executes authoritative Firebase Auth accounts:lookup to inspect `users[0].emailVerified`.
        
        Returns:
            (request_success: bool, is_email_verified: bool, message: str)
        """
        session = TokenManager.get_session()
        if not session or not session.get("id_token"):
            return False, False, "No active session. Please sign in."

        id_token = session.get("id_token", "")
        refresh_token = session.get("refresh_token", "")

        ok_lookup, acc_info, err_msg = self.auth_rest.get_account_info(id_token)
        if not ok_lookup and refresh_token and self._should_refresh_token(err_msg):
            ok_ref, new_id_token, refresh_error = self._refresh_session_once(session)
            if ok_ref:
                ok_lookup, acc_info, err_msg = self.auth_rest.get_account_info(new_id_token)
            else:
                err_msg = refresh_error

        if not ok_lookup:
            return False, False, err_msg or "Could not verify identity state."

        email_verified = acc_info.get("emailVerified") is True
        if email_verified and self.current_user:
            self.current_user.email_verified = True

        return True, email_verified, "Status checked."

    def ensure_pending_profile(self, user: UserProfile) -> Tuple[bool, Optional[UserProfile], str]:
        """Loads or creates the Spark-mode pending profile after email verification."""
        session = TokenManager.get_session()
        ok_tok, id_token, tok_err = self.get_valid_id_token(session)
        if not id_token:
            return False, None, tok_err or "No active session. Please sign in again."

        ok_profile, profile, profile_error = self.firestore_rest.get_user_profile(user.uid, id_token)
        if not ok_profile and self._should_refresh_token(profile_error):
            ok_ref, new_id_token, _ = self._refresh_session_once(session)
            if ok_ref:
                id_token = new_id_token
                ok_profile, profile, profile_error = self.firestore_rest.get_user_profile(user.uid, new_id_token)

        if ok_profile and profile:
            profile.email = user.email
            profile.email_verified = True
            self.current_user = profile
            return True, profile, "Profile loaded."

        if profile_error != "User profile document not found.":
            return False, None, profile_error or "Could not load your account profile."

        user.email_verified = True
        ok_create, create_message = self.firestore_rest.create_user_profile(user, id_token)
        if not ok_create:
            return False, None, create_message or "Could not create your pending account profile."

        self.current_user = user
        return True, user, "Pending account profile created."

    def save_plan_selection(self, plan_id: str, billing_cycle: str) -> Tuple[bool, str]:
        """Validates and stores a customer plan choice in their Firestore profile."""
        tier = PlanRegistry.get_plan_by_id(plan_id)
        cycle = billing_cycle.lower()
        if not tier or cycle not in ("monthly", "annual"):
            return False, "Invalid plan or billing cycle."

        session = TokenManager.get_session()
        uid = session.get("uid", "")
        ok_tok, id_token, tok_err = self.get_valid_id_token(session)
        if not uid or not ok_tok:
            return False, tok_err or "No active session. Please sign in again."

        plan = SubscriptionPlan(
            plan_id=tier.id,
            plan_name=tier.name,
            billing_cycle=cycle,
        )
        ok, msg = self.firestore_rest.update_plan_selection(uid, id_token, plan.to_dict(), cycle)
        if not ok and self._should_refresh_token(msg):
            ok_ref, new_id_token, _ = self._refresh_session_once(session)
            if ok_ref:
                ok, msg = self.firestore_rest.update_plan_selection(uid, new_id_token, plan.to_dict(), cycle)
        return ok, msg

    def request_demo_activation(self, hours: int = 24) -> Tuple[bool, str]:
        """Activates a strictly one-time demo trial in Firestore for a new customer."""
        try:
            hours = max(1, min(72, int(hours or 24)))
        except (TypeError, ValueError):
            hours = 24
        session = TokenManager.get_session()
        uid = session.get("uid", "")
        ok_tok, id_token, tok_err = self.get_valid_id_token(session)
        if not uid or not ok_tok:
            return False, tok_err or "No active session. Please sign in again."

        if self.current_user is None:
            ok_prof, profile, _ = self.firestore_rest.get_user_profile(uid, id_token)
            if ok_prof and profile is not None:
                self.current_user = profile

        # Anti-Exploit Enforcement: Verify demo has not already been used
        if self.current_user:
            if getattr(self.current_user, "demo_used", False):
                return False, "Free demo trial has already been used on this account. Please select a plan to continue."
            cycle = str(getattr(self.current_user, "billing_cycle", "") or "").lower()
            if cycle.startswith("demo_") or (self.current_user.plan and self.current_user.plan.plan_id == "demo"):
                return False, "Free demo trial has already expired. Please choose a subscription plan."

        now_dt = datetime.now(timezone.utc)
        exp_dt = now_dt + timedelta(hours=hours)

        plan_data = {
            "plan_id": "demo",
            "plan_name": f"{hours}-Hour Free Demo",
            "billing_cycle": f"demo_{hours}h",
            "activated_at": now_dt.isoformat(),
            "expires_at": exp_dt.isoformat(),
        }

        update_payload = {
            "status": "active",
            "billingCycle": f"demo_{hours}h",
            "seatLimit": 1,
            "expiresAt": exp_dt.isoformat(),
            "demo_used": True,
            "demo_activated_at": now_dt.isoformat(),
            "plan": plan_data,
            "updatedAt": now_dt.isoformat(),
        }

        ok, msg = self.firestore_rest.update_user_fields(uid, id_token, update_payload)
        if not ok and self._should_refresh_token(msg):
            ok_ref, new_id_token, _ = self._refresh_session_once(session)
            if ok_ref:
                ok, msg = self.firestore_rest.update_user_fields(uid, new_id_token, update_payload)
        if ok and self.current_user:
            self.current_user.status = AccountStatus.ACTIVE
            self.current_user.seat_limit = 1
            self.current_user.expires_at = exp_dt.isoformat()
            self.current_user.plan = SubscriptionPlan.from_dict(plan_data)
        return ok, msg

    def sign_out(self) -> bool:
        """Clears current user session."""
        self.current_user = None
        return TokenManager.clear_session()

    def get_current_user(self) -> Optional[UserProfile]:
        """Returns the currently active user profile."""
        return self.current_user
