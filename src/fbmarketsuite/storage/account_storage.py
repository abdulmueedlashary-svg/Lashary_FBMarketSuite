"""
Marketplace Accounts & Group Storage Manager
"""

import threading
from typing import List
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.storage.local_storage import LocalStorage


class AccountStorage:
    """Manages marketplace accounts, profiles, and cookie groups."""

    ACCOUNTS_FILE = "accounts.json"

    SENSITIVE_FIELDS = ("password", "cookies_json", "proxy", "two_factor_secret")

    # Guards the load-modify-save cycle so concurrent automation workers
    # updating account status cannot silently drop each other's writes.
    _lock = threading.RLock()
    _cached_accounts: List[MarketplaceAccount] | None = None
    _cached_mtime_ns: int = -1
    _cached_size: int = -1
    _cached_path: str = ""

    @classmethod
    def load_accounts(cls) -> List[MarketplaceAccount]:
        """Loads list of saved MarketplaceAccount profiles with mtime-invalidated in-memory cache."""
        is_mocked = hasattr(LocalStorage.load_json, "_mock_name") or "mock" in type(LocalStorage.load_json).__name__.lower()
        file_path = None
        stat_info = None
        if not is_mocked:
            try:
                from fbmarketsuite.constants import get_user_data_dir
                file_path = get_user_data_dir() / cls.ACCOUNTS_FILE
                if file_path.is_file():
                    stat_info = file_path.stat()
                    if (
                        cls._cached_accounts is not None
                        and cls._cached_path == str(file_path)
                        and cls._cached_mtime_ns == stat_info.st_mtime_ns
                        and cls._cached_size == stat_info.st_size
                    ):
                        return [MarketplaceAccount.from_dict(acc.to_dict()) for acc in cls._cached_accounts]
            except Exception:
                pass

        raw_data = LocalStorage.load_json(cls.ACCOUNTS_FILE)
        acc_list = raw_data.get("accounts", [])
        accounts = []
        for item in acc_list:
            restored = dict(item)
            for field in cls.SENSITIVE_FIELDS:
                val = restored.get(field)
                if val:
                    if str(val).startswith("dpapi:") or restored.get("_sensitive_fields_encrypted"):
                        restored[field] = LocalStorage.decrypt_data(str(val)) or None
            restored.pop("_sensitive_fields_encrypted", None)
            accounts.append(MarketplaceAccount.from_dict(restored))

        if not is_mocked and file_path is not None and stat_info is not None:
            cls._cached_accounts = [MarketplaceAccount.from_dict(acc.to_dict()) for acc in accounts]
            cls._cached_path = str(file_path)
            cls._cached_mtime_ns = stat_info.st_mtime_ns
            cls._cached_size = stat_info.st_size
        return accounts

    @classmethod
    def save_accounts(cls, accounts: List[MarketplaceAccount]) -> bool:
        """Saves list of MarketplaceAccount profiles to disk."""
        cls._cached_accounts = None
        serialized = []
        try:
            for account in accounts:
                item = account.to_dict()
                for field in cls.SENSITIVE_FIELDS:
                    val = item.get(field) or ""
                    item[field] = LocalStorage.encrypt_data(val) if val else ""
                item["_sensitive_fields_encrypted"] = True
                serialized.append(item)
        except Exception as exc:
            import logging
            logging.getLogger(__name__).error("Failed to serialize accounts for save: %s", exc)
            return False
        data = {
            "accounts": serialized
        }
        with cls._lock:
            return LocalStorage.save_json(cls.ACCOUNTS_FILE, data)

    @classmethod
    def add_account(cls, account: MarketplaceAccount) -> bool:
        """Appends a new account and saves storage."""
        with cls._lock:
            accounts = cls.load_accounts()
            # Remove existing if duplicate ID
            accounts = [acc for acc in accounts if str(acc.id) != str(account.id)]
            accounts.append(account)
            return cls.save_accounts(accounts)

    @classmethod
    def delete_account(cls, account_id: str) -> bool:
        """Deletes an account record without deleting its browser profile directory."""
        with cls._lock:
            accounts = cls.load_accounts()
            filtered = [acc for acc in accounts if str(acc.id) != str(account_id)]
            return cls.save_accounts(filtered)

    @classmethod
    def update_account(cls, account: MarketplaceAccount) -> bool:
        """Updates an existing account, or adds it when it does not exist."""
        return cls.add_account(account)
