"""Pytest configuration and test isolation fixtures."""
import gc
import tempfile
from pathlib import Path
import pytest
from fbmarketsuite.storage.database import Database

_orig_cleanup = tempfile.TemporaryDirectory.cleanup

def _safe_cleanup(self):
    db = Database._instance
    if db is not None:
        try:
            db_path = Path(db.db_path).resolve()
            temp_path = Path(self.name).resolve()
            if db_path.is_relative_to(temp_path):
                Database.reset()
                gc.collect()
        except Exception:
            pass
    return _orig_cleanup(self)

tempfile.TemporaryDirectory.cleanup = _safe_cleanup


def pytest_configure(config):
    # The suite must not read or replace credentials from a real desktop session.
    config.omniseller_data_dir = tempfile.TemporaryDirectory(
        prefix="omniseller-pytest-", ignore_cleanup_errors=True,
    )
    config.omniseller_environment = pytest.MonkeyPatch()
    config.omniseller_environment.setenv("LOCALAPPDATA", config.omniseller_data_dir.name)


def pytest_unconfigure(config):
    if hasattr(config, "omniseller_environment"):
        Database.reset()
        config.omniseller_environment.undo()
        config.omniseller_data_dir.cleanup()


@pytest.fixture(autouse=True)
def clean_database_after_each_test():
    yield
    try:
        Database.reset()
    except Exception:
        pass
