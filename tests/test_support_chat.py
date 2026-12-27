from pathlib import Path
from unittest.mock import MagicMock, patch

from fbmarketsuite.firebase.firebase_config import FirebaseConfig
from fbmarketsuite.models.user import UserProfile
from fbmarketsuite.services.support_chat import SupportChatService


def _config():
    return FirebaseConfig("PRODUCTION", "api", "project", "domain", "client")


def test_support_chat_refreshes_expired_token_only_once():
    service = SupportChatService(_config())
    service.firestore = MagicMock()
    service.auth = MagicMock()
    service.firestore.list_support_messages.side_effect = [
        (False, [], "HTTP Error 401"),
        (True, [{"text": "Hello"}], ""),
    ]
    service.auth.refresh_id_token.return_value = (
        True,
        {"id_token": "fresh-id", "refresh_token": "fresh-refresh"},
        "",
    )
    profile = UserProfile("uid-1", "customer@example.com", "Customer")
    with patch(
        "fbmarketsuite.services.support_chat.TokenManager.get_session",
        return_value={
            "uid": "uid-1",
            "email": "customer@example.com",
            "id_token": "expired-id",
            "refresh_token": "refresh",
        },
    ), patch("fbmarketsuite.services.support_chat.TokenManager.save_session") as save:
        ok, messages, error = service.list_messages(profile)
    assert ok and messages[0]["text"] == "Hello" and not error
    assert service.firestore.list_support_messages.call_count == 2
    service.auth.refresh_id_token.assert_called_once_with("refresh")
    save.assert_called_once()


def test_support_rules_are_private_and_customer_create_only():
    rules = (Path(__file__).resolve().parents[1] / "firestore.rules").read_text(encoding="utf-8")
    assert "match /supportThreads/{userId}" in rules
    assert "match /messages/{messageId}" in rules
    assert 'request.resource.data.sender == "customer"' in rules or "request.resource.data.sender == 'customer'" in rules
    assert "request.resource.data.customerEmail == request.auth.token.email" in rules
    assert "request.resource.data.text.size() <= 2000" in rules
    assert "allow update, delete: if isAdmin();" in rules or "allow update, delete: if false" in rules
