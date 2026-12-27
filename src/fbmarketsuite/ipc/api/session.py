"""Desktop API operations for session."""

from __future__ import annotations

import logging
import json
import threading
import time
from datetime import datetime, timezone
from typing import Any
from fbmarketsuite.constants import APP_NAME, APP_VERSION, DEVELOPER_NAMES, SUPPORT_EMAIL, PRIMARY_SUPPORT_NAME, SUPPORT_WHATSAPP_DISPLAY, SUPPORT_WHATSAPP_NUMBER, SUPPORT_WHATSAPP_BASE_URL, SECONDARY_SUPPORT_NAME, SECONDARY_SUPPORT_WHATSAPP_DISPLAY, SECONDARY_SUPPORT_WHATSAPP_NUMBER, SECONDARY_SUPPORT_WHATSAPP_BASE_URL, FACEBOOK_URL, INSTAGRAM_URL, TIKTOK_URL, YOUTUBE_URL, WEBSITE_URL
from fbmarketsuite.ipc.automation_controller import CommandError
from fbmarketsuite.auth.auth_service import AuthService
from fbmarketsuite.firebase.token_manager import TokenManager
from fbmarketsuite.licensing.device_service import DeviceService
from fbmarketsuite.licensing.plan_models import PlanRegistry
from fbmarketsuite.licensing.account_status import AccountStatus
from fbmarketsuite.models.user import UserProfile
from fbmarketsuite.services.storage_maintenance import StorageMaintenance
from fbmarketsuite.storage.local_storage import LocalStorage
from fbmarketsuite.services.test_session_reporter import SESSION_REPORTER

logger = logging.getLogger(__name__)


class SessionService:
    @staticmethod
    def contact_info() -> dict[str, Any]:
        return {
            "productName": APP_NAME,
            "version": APP_VERSION,
            "developers": DEVELOPER_NAMES,
            "supportEmail": SUPPORT_EMAIL,
            "primarySupportName": PRIMARY_SUPPORT_NAME,
            "supportWhatsappDisplay": SUPPORT_WHATSAPP_DISPLAY,
            "supportWhatsappNumber": SUPPORT_WHATSAPP_NUMBER,
            "supportWhatsappUrl": SUPPORT_WHATSAPP_BASE_URL,
            "secondarySupportName": SECONDARY_SUPPORT_NAME,
            "secondaryWhatsappDisplay": SECONDARY_SUPPORT_WHATSAPP_DISPLAY,
            "secondaryWhatsappNumber": SECONDARY_SUPPORT_WHATSAPP_NUMBER,
            "secondaryWhatsappUrl": SECONDARY_SUPPORT_WHATSAPP_BASE_URL,
            "facebookUrl": FACEBOOK_URL,
            "instagramUrl": INSTAGRAM_URL,
            "tiktokUrl": TIKTOK_URL,
            "youtubeUrl": YOUTUBE_URL,
            "websiteUrl": WEBSITE_URL,
        }

    _cached_storage_report: Any = None
    _cached_storage_report_ts: float = 0.0
    _STORAGE_REPORT_CACHE_TTL: float = 30.0

    @classmethod
    def _get_storage_report(cls) -> Any:
        now = time.monotonic()
        if cls._cached_storage_report is not None and (now - cls._cached_storage_report_ts) < cls._STORAGE_REPORT_CACHE_TTL:
            return cls._cached_storage_report
        report = StorageMaintenance.report()
        cls._cached_storage_report = report
        cls._cached_storage_report_ts = now
        return report

    _cached_profile: Any = None
    _cached_profile_uid: str = ""
    _cached_profile_ts: float = 0.0
    _cached_profile_verified_at: float = 0.0
    _PROFILE_CACHE_TTL: float = 60.0
    _is_refreshing_profile: bool = False
    _profile_lock: threading.Lock = threading.Lock()

    _cached_broadcast: dict[str, Any] = {}
    _cached_broadcast_ts: float = 0.0
    _BROADCAST_CACHE_TTL: float = 300.0
    _is_refreshing_broadcast: bool = False
    _broadcast_lock: threading.Lock = threading.Lock()

    @classmethod
    def init_caches(cls) -> None:
        """Preload persistent local caches on server startup for instant 0ms responses."""
        try:
            cached_p = TokenManager.get_cached_profile()
            if cached_p and isinstance(cached_p, dict) and cached_p.get("uid"):
                prof = UserProfile.from_dict(cached_p)
                cls.set_cached_profile(str(prof.uid), prof, verified_at=cached_p["_verified_at"])
        except Exception as e:
            logger.debug("Failed to preload cached profile: %s", e)

        try:
            bc = LocalStorage.load_json("broadcast_cache.json")
            if bc and isinstance(bc, dict) and bc.get("title"):
                cls._cached_broadcast = bc
                cls._cached_broadcast_ts = time.monotonic()
        except Exception as e:
            logger.debug("Failed to preload cached broadcast: %s", e)

        # Proactively launch background refreshes if session exists
        session = TokenManager.get_session()
        if session and session.get("uid"):
            cls._trigger_async_profile_refresh(str(session.get("uid")), session)
        cls._trigger_async_broadcast_refresh()

    @classmethod
    def _trigger_async_profile_refresh(cls, uid: str, session: dict[str, Any]) -> None:
        with cls._profile_lock:
            if cls._is_refreshing_profile:
                return
            cls._is_refreshing_profile = True

        def _worker():
            try:
                auth = AuthService()
                ok_tok, id_token, _ = auth.get_valid_id_token(session)
                if not ok_tok:
                    id_token = session.get("id_token", "")
                if id_token:
                    ok_prof, prof, err_msg = auth.firestore_rest.get_user_profile(uid, id_token)
                    if not ok_prof and auth._should_refresh_token(err_msg):
                        ok_ref, new_id_token, _ = auth._refresh_session_once(session)
                        if ok_ref:
                            ok_prof, prof, _ = auth.firestore_rest.get_user_profile(uid, new_id_token)
                    if ok_prof and prof:
                        cls.set_cached_profile(uid, prof)
                        try:
                            TokenManager.save_cached_profile(prof.to_dict())
                        except Exception:
                            pass
            except Exception as exc:
                logger.debug("Async profile refresh failed: %s", exc)
            finally:
                with cls._profile_lock:
                    cls._is_refreshing_profile = False

        threading.Thread(target=_worker, daemon=True).start()

    @classmethod
    def _trigger_async_broadcast_refresh(cls) -> None:
        with cls._broadcast_lock:
            if cls._is_refreshing_broadcast:
                return
            cls._is_refreshing_broadcast = True

        def _worker():
            try:
                from fbmarketsuite.firebase.firebase_config import FirebaseConfig
                from fbmarketsuite.firebase.firestore_rest import FirestoreREST
                import urllib.request
                cfg = FirebaseConfig.load_from_env()
                url = f"https://firestore.googleapis.com/v1/projects/{cfg.project_id}/databases/(default)/documents/broadcasts/latest"
                req = urllib.request.Request(url, method="GET")
                with urllib.request.urlopen(req, timeout=4) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    bc = FirestoreREST._parse_firestore_fields(data.get("fields", {}))
                    if bc and isinstance(bc, dict):
                        cls._cached_broadcast = bc
                        cls._cached_broadcast_ts = time.monotonic()
                        try:
                            LocalStorage.save_json("broadcast_cache.json", bc)
                        except Exception:
                            pass
            except Exception as exc:
                logger.debug("Async broadcast refresh failed: %s", exc)
            finally:
                with cls._broadcast_lock:
                    cls._is_refreshing_broadcast = False

        threading.Thread(target=_worker, daemon=True).start()

    @classmethod
    def broadcast(cls, force_refresh: bool = False) -> dict[str, Any]:
        """Returns in-app broadcast announcement with zero-latency caching."""
        now = time.monotonic()
        if force_refresh:
            try:
                from fbmarketsuite.firebase.firebase_config import FirebaseConfig
                from fbmarketsuite.firebase.firestore_rest import FirestoreREST
                import urllib.request
                cfg = FirebaseConfig.load_from_env()
                url = f"https://firestore.googleapis.com/v1/projects/{cfg.project_id}/databases/(default)/documents/broadcasts/latest"
                req = urllib.request.Request(url, method="GET")
                with urllib.request.urlopen(req, timeout=4) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    bc = FirestoreREST._parse_firestore_fields(data.get("fields", {}))
                    if bc and isinstance(bc, dict):
                        cls._cached_broadcast = bc
                        cls._cached_broadcast_ts = now
                        LocalStorage.save_json("broadcast_cache.json", bc)
                        return bc
            except Exception:
                pass

        if not cls._cached_broadcast:
            bc = LocalStorage.load_json("broadcast_cache.json")
            if bc and isinstance(bc, dict):
                cls._cached_broadcast = bc
                cls._cached_broadcast_ts = now

        if not cls._cached_broadcast or (now - cls._cached_broadcast_ts) >= cls._BROADCAST_CACHE_TTL:
            cls._trigger_async_broadcast_refresh()

        return cls._cached_broadcast or {}

    @classmethod
    def invalidate_auth_cache(cls) -> None:
        cls._cached_profile = None
        cls._cached_profile_uid = ""
        cls._cached_profile_ts = 0.0
        cls._cached_profile_verified_at = 0.0

    @classmethod
    def set_cached_profile(cls, uid: str, profile: Any, *, verified_at: float | None = None) -> None:
        cls._cached_profile = profile
        cls._cached_profile_uid = str(uid)
        cls._cached_profile_ts = time.monotonic()
        cls._cached_profile_verified_at = time.time() if verified_at is None else verified_at

    @classmethod
    def _profile_within_grace(cls) -> bool:
        verified_at = cls._cached_profile_verified_at
        return 0 <= time.time() - verified_at <= TokenManager.PROFILE_MAX_AGE_SECONDS

    @classmethod
    def is_authenticated(cls) -> bool:
        session = cls.auth_session()
        return bool(session.get("signedIn") and session.get("user"))

    @classmethod
    def auth_session(cls, force_refresh: bool = False) -> dict[str, Any]:
        session = TokenManager.get_session()
        dev_info = DeviceService.get_device_info()
        current_device_id = dev_info["device_id"]
        short_device_id = dev_info["short_device_id"]
        os_version = dev_info["os_version"]

        if not session or not session.get("uid"):
            cls.invalidate_auth_cache()
            return {
                "signedIn": False,
                "user": None,
                "currentDevice": dev_info,
            }
        uid = str(session.get("uid", "")).strip()
        email = str(session.get("email", "")).strip()
        now = time.monotonic()

        user_prof = None
        if force_refresh:
            cls.invalidate_auth_cache()
            auth = AuthService()
            ok_tok, id_token, _ = auth.get_valid_id_token(session)
            if not ok_tok:
                id_token = session.get("id_token", "")
            if id_token:
                try:
                    ok_prof, prof, err_msg = auth.firestore_rest.get_user_profile(uid, id_token)
                    if not ok_prof and auth._should_refresh_token(err_msg):
                        ok_ref, new_id_token, _ = auth._refresh_session_once(session)
                        if ok_ref:
                            ok_prof, prof, _ = auth.firestore_rest.get_user_profile(uid, new_id_token)
                    if ok_prof and prof:
                        user_prof = prof
                        cls.set_cached_profile(uid, prof)
                        try:
                            TokenManager.save_cached_profile(prof.to_dict())
                        except Exception:
                            pass
                except Exception:
                    pass
        else:
            # 1. Check in-memory cached profile
            if (
                cls._cached_profile is not None
                and cls._cached_profile_uid == uid
                and cls._profile_within_grace()
            ):
                user_prof = cls._cached_profile
                if (now - cls._cached_profile_ts) >= cls._PROFILE_CACHE_TTL:
                    cls._trigger_async_profile_refresh(uid, session)
            else:
                # 2. Check local persistent disk cache
                cached_dict = TokenManager.get_cached_profile()
                if cached_dict and str(cached_dict.get("uid", "")).strip() == uid:
                    try:
                        user_prof = UserProfile.from_dict(cached_dict)
                        cls.set_cached_profile(uid, user_prof, verified_at=cached_dict["_verified_at"])
                        cls._trigger_async_profile_refresh(uid, session)
                    except Exception:
                        user_prof = None

                # Load entitlements before enabling paid features for an uncached session.
                if user_prof is None:
                    user_prof = UserProfile(
                        uid=uid,
                        email=email,
                        display_name=email.split("@")[0] if "@" in email else email,
                        email_verified=False,
                        status=AccountStatus.PENDING,
                    )
                    cls._trigger_async_profile_refresh(uid, session)

        if user_prof is None and cls._cached_profile_uid == uid and cls._profile_within_grace():
            user_prof = cls._cached_profile

        valid_devs = user_prof.get_valid_authorized_device_ids() if user_prof else []
        effective_devs = user_prof.get_effective_authorized_device_ids() if user_prof else []
        seat_limit = max(0, int(user_prof.seat_limit or 0)) if user_prof else 0

        # Authoritative subscription expiration check
        is_sub_expired = False
        if user_prof and hasattr(user_prof, "is_subscription_expired"):
            if user_prof.is_subscription_expired():
                is_sub_expired = True
                user_prof.status = AccountStatus.EXPIRED

        status_val = getattr(user_prof, "status", None) if user_prof else None
        if hasattr(status_val, "value"):
            status_str = str(status_val.value or "pending").lower()
        else:
            status_enum = AccountStatus.from_string(status_val or "pending")
            status_str = status_enum.value

        if is_sub_expired:
            status_str = "expired"

        is_dev_auth = user_prof.is_device_authorized(current_device_id) if user_prof else False

        user_dict = {
            "uid": uid,
            "email": email,
            "displayName": user_prof.display_name if (user_prof and user_prof.display_name) else (email.split("@")[0] if "@" in email else email),
            "emailVerified": user_prof.email_verified if user_prof else False,
            "status": status_str,
            "planName": user_prof.plan.plan_name if (user_prof and user_prof.plan and getattr(user_prof.plan, "plan_name", None)) else "Solo",
            "planId": user_prof.plan.plan_id if (user_prof and user_prof.plan and getattr(user_prof.plan, "plan_id", None)) else "solo",
            "billingCycle": (user_prof.billing_cycle or "monthly") if user_prof else "monthly",
            "seatLimit": seat_limit,
            "expiresAt": getattr(user_prof, "expires_at", "") or "" if user_prof else "",
            "deviceId": current_device_id,
            "shortDeviceId": short_device_id,
            "osVersion": os_version,
            "authorizedDeviceIds": user_prof.authorized_device_ids if user_prof else [],
            "validAuthorizedDeviceIds": valid_devs,
            "effectiveAuthorizedDeviceIds": effective_devs,
            "approvedDevicesCount": len(valid_devs),
            "isDeviceAuthorized": is_dev_auth,
            "accountId": user_prof.friendly_account_id if user_prof else f"ACC-{uid[:8].upper()}",
            "suspensionReason": (getattr(user_prof, "suspension_reason", "") or "") if user_prof else "",
        }
        return {
            "signedIn": True,
            "user": user_dict,
            "currentDevice": dev_info,
        }

    @classmethod
    def check_feature_access(cls) -> tuple[bool, str]:
        """
        Validates that the current signed-in user has an active, unexpired,
        and device-authorized subscription. Returns (is_allowed, error_reason).
        """
        session = cls.auth_session()
        if not session.get("signedIn") or not session.get("user"):
            return False, "Authentication required. Please sign in to your Lashary account."

        user = session["user"]
        status = str(user.get("status") or "").strip().lower()
        expires_at = str(user.get("expiresAt") or "").strip()

        if status == "suspended":
            return False, "Account suspended by administrator. Please contact support."

        if expires_at:
            try:
                clean_exp = str(expires_at).strip().replace("Z", "+00:00")
                exp_dt = datetime.fromisoformat(clean_exp)
                if exp_dt.tzinfo is None:
                    exp_dt = exp_dt.replace(tzinfo=timezone.utc)
                if datetime.now(timezone.utc) >= exp_dt:
                    return False, "Subscription expired. Please renew your plan on WhatsApp to run automations."
            except (ValueError, OverflowError):
                return False, "Subscription expiration could not be verified. Please refresh your account status."

        if status == "expired":
            return False, "Subscription expired. Please renew your plan on WhatsApp to run automations."

        if status != "active":
            return False, "Account activation pending. Please select a plan or contact support on WhatsApp."

        if not user.get("isDeviceAuthorized"):
            return False, "Device not authorized. Please approve this device or contact support."

        return True, ""

    @staticmethod
    def pricing_catalogue() -> dict[str, Any]:
        plans = []
        for p in PlanRegistry.get_mass_market_plans():
            plans.append({
                "id": p.id,
                "name": p.name,
                "seats": p.seats,
                "concurrentThreads": p.concurrent_threads,
                "unlimitedAccounts": True,
                "monthlyPricePkr": p.monthly_price_pkr,
                "annualPricePkr": p.annual_price_pkr,
                "monthlyPriceUsd": p.monthly_price_usd,
                "annualPriceUsd": p.annual_price_usd,
                "annualSavingsPkr": p.annual_savings_pkr,
                "annualSavingsUsd": p.annual_savings_usd,
                "description": p.description,
                "isCustom": p.is_custom,
            })
        return {"ok": True, "plans": plans}

    @classmethod
    def save_plan_selection(cls, payload: dict[str, Any]) -> dict[str, Any]:
        plan_id = str(payload.get("planId") or payload.get("plan_id") or "solo").strip().lower()
        billing_cycle = str(payload.get("billingCycle") or payload.get("billing_cycle") or "monthly").strip().lower()
        auth = AuthService()
        ok, msg = auth.save_plan_selection(plan_id, billing_cycle)
        if not ok:
            raise CommandError(msg or "Could not save plan selection.")
        cls.invalidate_auth_cache()
        return {"ok": True, "message": msg, "auth": cls.auth_session(force_refresh=True)}

    @classmethod
    def refresh_account_status(cls) -> dict[str, Any]:
        cls.invalidate_auth_cache()
        session = TokenManager.get_session()
        if not session or not session.get("uid"):
            return {"ok": False, "message": "Not authenticated", "auth": {"signedIn": False, "user": None}}
        return {"ok": True, "auth": cls.auth_session(force_refresh=True)}

    @classmethod
    def sign_in(cls, payload: dict[str, Any]) -> dict[str, Any]:
        SESSION_REPORTER.log_auth_attempt(method="email_password")
        email = str(payload.get("email") or "").strip()
        password = str(payload.get("password") or "").strip()
        if not email or not password:
            SESSION_REPORTER.log_auth_result(success=False, category="missing_credentials")
            raise CommandError("Email and password are required.")
        auth = AuthService()
        success, profile, msg = auth.sign_in(email, password)
        if not success:
            SESSION_REPORTER.log_auth_result(success=False, category="invalid_credentials")
            raise CommandError(msg or "Authentication failed.")
        SESSION_REPORTER.log_auth_result(success=True, category="signed_in")
        cls.invalidate_auth_cache()
        if profile:
            cls.set_cached_profile(profile.uid, profile)
        return {
            "ok": True,
            "message": msg,
            "user": {
                "uid": profile.uid if profile else "",
                "email": profile.email if profile else email,
                "displayName": profile.display_name if profile else email.split("@")[0],
                "status": str(profile.status.value if hasattr(profile.status, 'value') else profile.status) if profile else "active",
                "planName": profile.plan.plan_name if (profile and profile.plan) else "Solo",
            } if profile else None,
        }

    @classmethod
    def sign_in_google(cls) -> dict[str, Any]:
        SESSION_REPORTER.log_auth_attempt(method="google_oauth")
        auth = AuthService()
        success, profile, msg = auth.sign_in_with_google()
        if not success:
            SESSION_REPORTER.log_auth_result(success=False, category="google_auth_failed")
            raise CommandError(msg or "Google authentication failed.")
        SESSION_REPORTER.log_auth_result(success=True, category="signed_in")
        cls.invalidate_auth_cache()
        if profile:
            cls.set_cached_profile(profile.uid, profile)
        return {
            "ok": True,
            "message": msg,
            "user": {
                "uid": profile.uid if profile else "",
                "email": profile.email if profile else "",
                "displayName": profile.display_name if profile else "",
                "status": str(profile.status.value if hasattr(profile.status, 'value') else profile.status) if profile else "active",
                "planName": profile.plan.plan_name if (profile and profile.plan) else "Solo",
            } if profile else None,
        }

    @classmethod
    def sign_up(cls, payload: dict[str, Any]) -> dict[str, Any]:
        SESSION_REPORTER.log_auth_attempt(method="email_sign_up")
        email = str(payload.get("email") or "").strip()
        password = str(payload.get("password") or "").strip()
        name = str(payload.get("name") or payload.get("displayName") or "").strip()
        if not email or not password:
            SESSION_REPORTER.log_auth_result(success=False, category="missing_credentials")
            raise CommandError("Email and password are required.")
        if len(password) < 6:
            raise CommandError("Password must be at least 6 characters long.")
        auth = AuthService()
        success, msg = auth.sign_up(email, password, display_name=name)
        if not success:
            SESSION_REPORTER.log_auth_result(success=False, category="sign_up_failed")
            raise CommandError(msg or "Account creation failed.")
        cls.invalidate_auth_cache()
        SESSION_REPORTER.log_auth_result(success=True, category="account_created")
        return {
            "ok": True,
            "message": msg,
        }

    @classmethod
    def sign_out(cls) -> dict[str, Any]:
        SESSION_REPORTER.record_event("auth", "User Signed Out")
        cls.invalidate_auth_cache()
        auth = AuthService()
        auth.sign_out()
        return {"ok": True}

    @classmethod
    def demo_activate(cls, payload: dict[str, Any]) -> dict[str, Any]:
        session_info = cls.auth_session(force_refresh=True)
        if not session_info.get("signedIn") or not session_info.get("user"):
            raise CommandError("Please sign in to your Lashary account before activating a demo trial.", status=401)
        user_info = dict(session_info.get("user") or {})
        if user_info.get("demoUsed"):
            raise CommandError("Free demo trial has already been used on this account. Please select a plan to continue.", status=400)
        try:
            hours = max(1, min(72, int(payload.get("hours") or 24)))
        except (TypeError, ValueError):
            hours = 24
        auth = AuthService()
        if cls._cached_profile is not None:
            auth.current_user = cls._cached_profile
        ok, msg = auth.request_demo_activation(hours=hours)
        if not ok:
            raise CommandError(msg or "Could not activate demo trial.", status=400)
        cls.invalidate_auth_cache()
        return {"ok": True, "message": msg, "auth": cls.auth_session(force_refresh=True)}
