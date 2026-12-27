"""Authenticated Spark-mode support messaging with one bounded token refresh."""

from __future__ import annotations

from typing import Any, Callable

from fbmarketsuite.firebase.firebase_auth_rest import FirebaseAuthREST
from fbmarketsuite.firebase.firebase_config import FirebaseConfig
from fbmarketsuite.firebase.firestore_rest import FirestoreREST
from fbmarketsuite.firebase.token_manager import TokenManager
from fbmarketsuite.models.user import UserProfile


class SupportChatService:
    def __init__(self, config: FirebaseConfig | None = None):
        self.config = config or FirebaseConfig.load_from_env()
        self.firestore = FirestoreREST(self.config)
        self.auth = FirebaseAuthREST(self.config)

    @staticmethod
    def _token_error(message: str) -> bool:
        normalized = str(message).upper()
        return "HTTP ERROR 401" in normalized or "UNAUTHENTICATED" in normalized or "TOKEN_EXPIRED" in normalized

    def _call_with_one_refresh(self, operation: Callable[[str, dict[str, Any]], tuple]):
        session = TokenManager.get_session()
        uid = str(session.get("uid", "")).strip()
        id_token = str(session.get("id_token", "")).strip()
        if not uid or not id_token:
            return False, None, "Your secure session has expired. Please sign in again."
        result = operation(id_token, session)
        if result[0] or not self._token_error(result[-1]):
            return result
        refresh_token = str(session.get("refresh_token", "")).strip()
        if not refresh_token:
            return False, None, "Your secure session has expired. Please sign in again."
        refreshed, data, error = self.auth.refresh_id_token(refresh_token)
        if not refreshed:
            return False, None, error or "Your secure session has expired. Please sign in again."
        new_id_token = data.get("id_token") or data.get("idToken", "")
        rotated_refresh = data.get("refresh_token") or data.get("refreshToken") or refresh_token
        if not new_id_token:
            return False, None, "Your secure session has expired. Please sign in again."
        TokenManager.save_session(uid, session.get("email", ""), new_id_token, rotated_refresh)
        return operation(new_id_token, session)

    def list_messages(self, profile: UserProfile):
        def operation(id_token: str, _session: dict[str, Any]):
            ok, messages, error = self.firestore.list_support_messages(profile.uid, id_token)
            return ok, messages, error
        return self._call_with_one_refresh(operation)

    def send_message(self, profile: UserProfile, text: str):
        def operation(id_token: str, _session: dict[str, Any]):
            return self.firestore.send_support_message(
                profile.uid,
                id_token,
                text,
                profile.email,
                profile.display_name,
            )
        return self._call_with_one_refresh(operation)
