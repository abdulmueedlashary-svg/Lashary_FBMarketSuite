"""
Firebase Project Configuration Loader
"""

import os
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class FirebaseConfig:
    """Holds client Firebase configuration parameters."""
    app_env: str
    api_key: str
    project_id: str
    auth_domain: str
    google_oauth_client_id: str
    google_oauth_client_secret: str = ""

    @property
    def is_production(self) -> bool:
        return self.app_env.upper() == "PRODUCTION"

    @property
    def is_mock(self) -> bool:
        """Mock mode is ONLY active if APP_ENV is explicitly set to MOCK or DEVELOPMENT."""
        return not getattr(sys, "frozen", False) and self.app_env.upper() in ("MOCK", "DEVELOPMENT")

    @classmethod
    def load_from_env(cls, env_path: Optional[Path] = None) -> "FirebaseConfig":
        """Loads configuration from .env file or system environment variables."""
        if env_path is None:
            candidates = []
            if getattr(sys, "frozen", False):
                exe_dir = Path(sys.executable).resolve().parent
                candidates.extend((
                    exe_dir / ".env",
                    exe_dir.parent / ".env",
                    Path(getattr(sys, "_MEIPASS", exe_dir)) / ".env",
                ))
            candidates.extend((
                Path.cwd() / ".env",
                Path(__file__).resolve().parent.parent.parent.parent / ".env",
            ))
            env_path = next((path for path in candidates if path.exists()), candidates[-1])

        public_config = {}
        if getattr(sys, "frozen", False):
            exe_dir = Path(sys.executable).resolve().parent
            public_candidates = (
                exe_dir / "firebase_public.json",
                exe_dir.parent / "firebase_public.json",
                Path(getattr(sys, "_MEIPASS", exe_dir)) / "firebase_public.json",
                Path.cwd() / "firebase_public.json",
            )
            public_path = next((path for path in public_candidates if path.exists()), None)
            if public_path:
                try:
                    # Windows PowerShell may write a UTF-8 BOM. utf-8-sig
                    # accepts both BOM and non-BOM files.
                    loaded = json.loads(public_path.read_text(encoding="utf-8-sig"))
                    public_config = loaded if isinstance(loaded, dict) else {}
                except (OSError, ValueError, json.JSONDecodeError):
                    public_config = {}

        if env_path and env_path.exists():
            try:
                with open(env_path, "r", encoding="utf-8-sig") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            k, v = line.split("=", 1)
                            os.environ[k.strip()] = v.strip()
            except Exception:
                pass

        app_env = "PRODUCTION" if getattr(sys, "frozen", False) else os.environ.get("APP_ENV", "PRODUCTION").strip()
        api_key = os.environ.get("FIREBASE_API_KEY", public_config.get("api_key", "AIzaSyD5-UwgFrkzCwJ8Y1FlSBF8iIPvk5lqWy4")).strip()
        project_id = os.environ.get("FIREBASE_PROJECT_ID", public_config.get("project_id", "lashary-fbmarketsuite")).strip()
        auth_domain = os.environ.get("FIREBASE_AUTH_DOMAIN", public_config.get("auth_domain", "lashary-fbmarketsuite.firebaseapp.com")).strip()
        google_client_id = os.environ.get("GOOGLE_OAUTH_CLIENT_ID", public_config.get("google_oauth_client_id", "783022901550-ms95iekgoaqi22eordrere7dcqmi2u5l.apps.googleusercontent.com")).strip()
        google_client_secret = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()

        return cls(
            app_env=app_env,
            api_key=api_key,
            project_id=project_id,
            auth_domain=auth_domain,
            google_oauth_client_id=google_client_id,
            google_oauth_client_secret=google_client_secret,
        )
