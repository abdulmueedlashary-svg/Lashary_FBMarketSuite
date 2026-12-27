"""Persistent data groups and assignments for automation workspaces."""

from copy import deepcopy
from typing import Any

from fbmarketsuite.storage.local_storage import LocalStorage


DEFAULT_ITEM_GROUP = {
    "mode": "standard",
    "standard": {
        "tabs": 1,
        "min_price": "",
        "max_price": "",
        "category": "Miscellaneous",
        "condition": "New",
        "availability": "List as Single Item",
        "titles": [],
        "description": "",
        "descriptions": [],
        "description_mode": "Rotate",
        "tags": [],
        "tag_sets": [],
        "tag_mode": "Rotate",
        "locations": [],
        "images": [],
        "images_per_listing": 1,
        "image_allocation_strategy": "unique_first",
        "title_mode": "Sequential",
        "tracking": "Disabled",
        "hide_from_friends": False,
        "door_dropoff": False,
        "door_pickup": False,
        "public_meetup": False,
        "change_browsing_location": False,
    },
    "products": [],
}


class AutomationWorkspaceStorage:
    FILE_NAME = "automation_workspace.json"

    @classmethod
    def load_all(cls) -> dict[str, Any]:
        raw = LocalStorage.load_json(cls.FILE_NAME)
        if not isinstance(raw.get("data_groups"), dict):
            raw["data_groups"] = {"item": {"Default": deepcopy(DEFAULT_ITEM_GROUP)}}
        raw["data_groups"].setdefault("item", {"Default": deepcopy(DEFAULT_ITEM_GROUP)})
        if not raw["data_groups"]["item"]:
            raw["data_groups"]["item"]["Default"] = deepcopy(DEFAULT_ITEM_GROUP)
        raw.setdefault("assignments", {})
        raw.setdefault("account_groups", ["Default Group"])
        discovered = {
            item.get("group_name", "Default Group")
            for item in LocalStorage.load_json("accounts.json").get("accounts", [])
        }
        for name in sorted(discovered):
            if name and name not in raw["account_groups"]:
                raw["account_groups"].append(name)
        return raw

    @classmethod
    def save_all(cls, data: dict[str, Any]) -> bool:
        return LocalStorage.save_json(cls.FILE_NAME, data)

    @classmethod
    def list_groups(cls, listing_type: str = "item") -> list[str]:
        groups = cls.load_all()["data_groups"].get(listing_type, {})
        return list(groups) or ["Default"]

    @classmethod
    def get_group(cls, name: str, listing_type: str = "item") -> dict[str, Any]:
        groups = cls.load_all()["data_groups"].get(listing_type, {})
        return deepcopy(groups.get(name, DEFAULT_ITEM_GROUP))

    @classmethod
    def save_group(cls, name: str, payload: dict[str, Any], listing_type: str = "item") -> bool:
        data = cls.load_all()
        data["data_groups"].setdefault(listing_type, {})[name] = deepcopy(payload)
        return cls.save_all(data)

    @classmethod
    def delete_group(cls, name: str, listing_type: str = "item") -> bool:
        data = cls.load_all()
        groups = data["data_groups"].setdefault(listing_type, {})
        groups.pop(name, None)
        if not groups:
            groups["Default"] = deepcopy(DEFAULT_ITEM_GROUP)
        for account_id, assignment in list(data["assignments"].items()):
            if assignment == name:
                data["assignments"][account_id] = next(iter(groups))
        return cls.save_all(data)

    @classmethod
    def rename_group(cls, old_name: str, new_name: str, listing_type: str = "item") -> bool:
        data = cls.load_all()
        groups = data["data_groups"].setdefault(listing_type, {})
        if old_name not in groups or not new_name or new_name in groups:
            return False
        groups[new_name] = groups.pop(old_name)
        for account_id, assignment in list(data["assignments"].items()):
            if assignment == old_name:
                data["assignments"][account_id] = new_name
        return cls.save_all(data)

    @classmethod
    def get_assignment(cls, account_id: str, fallback: str | None = None) -> str:
        data = cls.load_all()
        groups = cls.list_groups()
        value = data["assignments"].get(account_id)
        if value in groups:
            return value
        if fallback in groups:
            return str(fallback)
        return groups[0]

    @classmethod
    def set_assignment(cls, account_id: str, group_name: str) -> bool:
        data = cls.load_all()
        data["assignments"][account_id] = group_name
        return cls.save_all(data)

    @classmethod
    def remove_assignment(cls, account_id: str) -> bool:
        data = cls.load_all()
        if account_id in data.get("assignments", {}):
            data["assignments"].pop(account_id, None)
            return cls.save_all(data)
        return True

    @classmethod
    def list_account_groups(cls) -> list[str]:
        return list(cls.load_all().get("account_groups", ["Default Group"]))

    @classmethod
    def create_account_group(cls, name: str) -> bool:
        data = cls.load_all()
        groups = data.setdefault("account_groups", ["Default Group"])
        if not name or name in groups:
            return False
        groups.append(name)
        return cls.save_all(data)

    @classmethod
    def rename_account_group(cls, old_name: str, new_name: str) -> bool:
        data = cls.load_all()
        groups = data.setdefault("account_groups", ["Default Group"])
        if old_name not in groups or not new_name or new_name in groups:
            return False
        groups[groups.index(old_name)] = new_name
        return cls.save_all(data)

    @classmethod
    def delete_account_group(cls, name: str) -> bool:
        data = cls.load_all()
        groups = data.setdefault("account_groups", ["Default Group"])
        if name in groups:
            groups.remove(name)
        if not groups:
            groups.append("Default Group")
        return cls.save_all(data)
