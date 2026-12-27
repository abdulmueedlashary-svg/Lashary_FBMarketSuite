"""
Firestore REST API Client (`urllib` standard library wrapper)
"""

import json
import urllib.request
import urllib.error
import urllib.parse
from datetime import datetime, timezone
from uuid import uuid4
from typing import Dict, Any, Tuple, Optional
from fbmarketsuite.firebase.firebase_config import FirebaseConfig
from fbmarketsuite.models.user import UserProfile


class FirestoreREST:
    """Standard library REST client for Cloud Firestore v1 in Spark Mode."""

    BASE_URL = "https://firestore.googleapis.com/v1/projects"

    def __init__(self, config: FirebaseConfig):
        self.config = config

    def _get_doc_path(self, uid: str) -> str:
        return f"{self.BASE_URL}/{self.config.project_id}/databases/(default)/documents/users/{uid}"

    def _urlopen(self, req: urllib.request.Request, timeout: int = 10):
        try:
            return urllib.request.urlopen(req, timeout=timeout)
        except urllib.error.HTTPError:
            raise
        except urllib.error.URLError:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            return opener.open(req, timeout=timeout)

    def get_user_profile(self, uid: str, id_token: str) -> Tuple[bool, Optional[UserProfile], str]:
        """Fetches customer document `users/{uid}` from Cloud Firestore."""
        if self.config.is_mock:
            return True, None, "Mock Mode"

        url = self._get_doc_path(uid)
        req = urllib.request.Request(
            url,
            headers={"Authorization": f"Bearer {id_token}"},
            method="GET"
        )
        try:
            with self._urlopen(req, timeout=10) as resp:
                raw_json = json.loads(resp.read().decode("utf-8"))
                fields = raw_json.get("fields", {})
                parsed_data = self._parse_firestore_fields(fields)
                profile = UserProfile.from_dict(parsed_data)
                return True, profile, ""
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return False, None, "User profile document not found."
            return False, None, f"HTTP Error {e.code}"
        except Exception as e:
            return False, None, f"Network error: {str(e)}"

    def create_user_profile(self, profile: UserProfile, id_token: str) -> Tuple[bool, str]:
        """Creates initial pending profile document under `users/{uid}` using strict initial schema."""
        if self.config.is_mock:
            return True, "Profile created (Mock Mode)."

        url = f"{self.BASE_URL}/{self.config.project_id}/databases/(default)/documents/users?documentId={profile.uid}"
        doc_dict = profile.to_initial_pending_dict()
        fs_fields = self._to_firestore_fields(doc_dict)
        
        req = urllib.request.Request(
            url,
            data=json.dumps({"fields": fs_fields}).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {id_token}"
            },
            method="POST"
        )
        try:
            with self._urlopen(req, timeout=10) as resp:
                return True, "Profile provisioned successfully."
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8")
            return False, f"HTTP Error {e.code}: {body}"
        except Exception as e:
            return False, str(e)

    def update_plan_selection(
        self,
        uid: str,
        id_token: str,
        plan_data: Dict[str, Any],
        billing_cycle: str,
    ) -> Tuple[bool, str]:
        """Safely stores a customer's plan choice without changing entitlements."""
        if self.config.is_mock:
            return True, "Plan selection saved (Mock Mode)."

        update = {
            "plan": plan_data,
            "billingCycle": billing_cycle,
            "updatedAt": datetime.now(timezone.utc).isoformat(),
        }
        fields = self._to_firestore_fields(update)
        masks = "&".join(
            f"updateMask.fieldPaths={urllib.parse.quote(field)}"
            for field in ("plan", "billingCycle", "updatedAt")
        )
        url = f"{self._get_doc_path(uid)}?{masks}"
        req = urllib.request.Request(
            url,
            data=json.dumps({"fields": fields}).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {id_token}",
            },
            method="PATCH",
        )
        try:
            with self._urlopen(req, timeout=10):
                return True, "Plan selection saved to Firebase."
        except urllib.error.HTTPError as e:
            return False, f"HTTP Error {e.code}"
        except Exception as e:
            return False, f"Network error: {str(e)}"

    def update_user_fields(self, uid: str, id_token: str, update_dict: Dict[str, Any]) -> Tuple[bool, str]:
        """Patches arbitrary fields on users/{uid} document via Firestore REST API."""
        if self.config.is_mock:
            return True, "Profile updated (Mock Mode)."

        fields = self._to_firestore_fields(update_dict)
        masks = "&".join(
            f"updateMask.fieldPaths={urllib.parse.quote(field)}"
            for field in update_dict.keys()
        )
        url = f"{self._get_doc_path(uid)}?{masks}"
        req = urllib.request.Request(
            url,
            data=json.dumps({"fields": fields}).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {id_token}",
            },
            method="PATCH",
        )
        try:
            with urllib.request.urlopen(req, timeout=10):
                return True, "Profile updated in Firebase."
        except urllib.error.HTTPError as e:
            return False, f"HTTP Error {e.code}"
        except Exception as e:
            return False, f"Network error: {str(e)}"

    def list_support_messages(
        self, uid: str, id_token: str, limit: int = 50
    ) -> Tuple[bool, list[Dict[str, Any]], str]:
        """Lists the signed-in customer's own Spark-mode support messages."""
        if self.config.is_mock:
            return True, [], ""
        safe_limit = max(1, min(int(limit), 100))
        url = (
            f"{self.BASE_URL}/{self.config.project_id}/databases/(default)/documents/"
            f"supportThreads/{urllib.parse.quote(uid)}/messages?pageSize={safe_limit}"
        )
        request = urllib.request.Request(
            url,
            headers={"Authorization": f"Bearer {id_token}"},
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=12) as response:
                payload = json.loads(response.read().decode("utf-8"))
            messages = [
                self._parse_firestore_fields(document.get("fields", {}))
                for document in payload.get("documents", [])
            ]
            messages.sort(key=lambda item: str(item.get("createdAt", "")))
            return True, messages, ""
        except urllib.error.HTTPError as error:
            return False, [], f"HTTP Error {error.code}"
        except Exception as error:
            return False, [], f"Network error: {str(error)}"

    def send_support_message(
        self,
        uid: str,
        id_token: str,
        text: str,
        customer_email: str,
        customer_name: str,
    ) -> Tuple[bool, Optional[Dict[str, Any]], str]:
        """Creates one customer-authored message; no Cloud Function is used."""
        normalized = " ".join(str(text).split()).strip()
        if not normalized:
            return False, None, "Write a message first."
        if len(normalized) > 2000:
            return False, None, "Messages can contain up to 2,000 characters."
        message = {
            "uid": uid,
            "sender": "customer",
            "text": normalized,
            "createdAt": datetime.now(timezone.utc).isoformat(),
            "customerEmail": customer_email,
            "customerName": customer_name,
            "status": "sent",
        }
        if self.config.is_mock:
            return True, message, "Message saved (Mock Mode)."
        document_id = uuid4().hex
        url = (
            f"{self.BASE_URL}/{self.config.project_id}/databases/(default)/documents/"
            f"supportThreads/{urllib.parse.quote(uid)}/messages?documentId={document_id}"
        )
        request = urllib.request.Request(
            url,
            data=json.dumps({"fields": self._to_firestore_fields(message)}).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {id_token}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=12):
                return True, message, "Message sent."
        except urllib.error.HTTPError as error:
            return False, None, f"HTTP Error {error.code}"
        except Exception as error:
            return False, None, f"Network error: {str(error)}"

    @classmethod
    def _parse_firestore_value(cls, val: Any) -> Any:
        if not isinstance(val, dict):
            return val
        if "stringValue" in val:
            return val["stringValue"]
        if "integerValue" in val:
            try:
                return int(val["integerValue"])
            except (ValueError, TypeError):
                return val["integerValue"]
        if "doubleValue" in val:
            try:
                return float(val["doubleValue"])
            except (ValueError, TypeError):
                return val["doubleValue"]
        if "booleanValue" in val:
            return bool(val["booleanValue"])
        if "nullValue" in val:
            return None
        if "timestampValue" in val:
            return val["timestampValue"]
        if "arrayValue" in val:
            arr = val["arrayValue"].get("values", [])
            return [cls._parse_firestore_value(item) for item in arr]
        if "mapValue" in val:
            return cls._parse_firestore_fields(val["mapValue"].get("fields", {}))
        return val

    @classmethod
    def _parse_firestore_fields(cls, fields: Dict[str, Any]) -> Dict[str, Any]:
        """Parses Firestore typed field dictionary into standard Python primitive types."""
        result = {}
        for k, v in fields.items():
            result[k] = cls._parse_firestore_value(v)
        return result

    @classmethod
    def _to_firestore_value(cls, v: Any) -> Dict[str, Any]:
        if v is None:
            return {"nullValue": None}
        if isinstance(v, bool):
            return {"booleanValue": v}
        if isinstance(v, int):
            return {"integerValue": str(v)}
        if isinstance(v, float):
            return {"doubleValue": v}
        if isinstance(v, str):
            return {"stringValue": v}
        if isinstance(v, list):
            return {
                "arrayValue": {
                    "values": [cls._to_firestore_value(item) for item in v]
                }
            }
        if isinstance(v, dict):
            return {
                "mapValue": {
                    "fields": cls._to_firestore_fields(v)
                }
            }
        return {"stringValue": str(v)}

    @classmethod
    def _to_firestore_fields(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """Converts standard Python dictionary to Firestore typed fields structure."""
        return {k: cls._to_firestore_value(v) for k, v in data.items()}
