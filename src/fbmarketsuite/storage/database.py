"""Atomic SQLite storage engine with Write-Ahead Logging.

Public surface:
    Database.get()        -> singleton accessor (lazy, thread-safe).
    Database.instance()   -> explicit accessor for advanced callers.
    Database.reset()      -> drop the singleton (used by tests).
    Database._migrate_from_json()
                         -> one-time migration of legacy JSON files into the
                            SQLite tables without changing any public
                            AccountStorage / AutomationWorkspaceStorage API.
    Database.execute()
    Database.query()
    Database.upsert()     -> thin typed helpers around the shared connection.

Tables created on first use:
    accounts, listing_groups, campaigns, jobs, execution_logs
"""

from contextlib import contextmanager
import json
import logging
import sqlite3
import threading
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Sequence

from fbmarketsuite.storage.local_storage import LocalStorage

logger = logging.getLogger("fbmarketsuite.storage.database")


def _current_user_data_dir() -> Path:
    from fbmarketsuite.storage import local_storage
    return local_storage.get_user_data_dir()


SCHEMA_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS accounts (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        sub_name TEXT NOT NULL DEFAULT 'Default',
        login_method TEXT NOT NULL DEFAULT 'auto',
        username TEXT,
        password TEXT,
        cookies_json TEXT,
        c_user TEXT,
        two_factor_secret TEXT,
        group_name TEXT NOT NULL DEFAULT 'Default Group',
        profile_dir TEXT,
        preferred_browser TEXT NOT NULL DEFAULT 'auto',
        browser_path TEXT,
        ix_profile_id TEXT,
        status TEXT NOT NULL DEFAULT 'Active',
        last_used TEXT,
        proxy TEXT,
        payload_json TEXT NOT NULL DEFAULT '{}',
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS listing_groups (
        listing_type TEXT NOT NULL,
        name TEXT NOT NULL,
        payload_json TEXT NOT NULL,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (listing_type, name)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS assignments (
        account_id TEXT PRIMARY KEY,
        group_name TEXT NOT NULL,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS account_groups (
        name TEXT PRIMARY KEY,
        position INTEGER NOT NULL DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS campaigns (
        id TEXT PRIMARY KEY,
        payload_json TEXT NOT NULL,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS drafts (
        id TEXT PRIMARY KEY,
        listing_type TEXT NOT NULL DEFAULT 'item',
        payload_json TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS facebook_drafts (
        id TEXT PRIMARY KEY,
        batch_id TEXT NOT NULL DEFAULT '',
        account_id TEXT NOT NULL DEFAULT '',
        product_index INTEGER NOT NULL DEFAULT 0,
        product_title TEXT NOT NULL DEFAULT '',
        facebook_draft_id TEXT NOT NULL DEFAULT '',
        facebook_draft_url TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'DRAFT_CREATED',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        retry_count INTEGER NOT NULL DEFAULT 0,
        failure_reason TEXT NOT NULL DEFAULT '',
        state_history_json TEXT NOT NULL DEFAULT '[]',
        payload_json TEXT NOT NULL DEFAULT '{}'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY,
        account_id TEXT,
        job_type TEXT NOT NULL DEFAULT '',
        assignment TEXT NOT NULL DEFAULT '',
        draft_id TEXT NOT NULL DEFAULT '',
        facebook_draft_id TEXT NOT NULL DEFAULT '',
        facebook_draft_url TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'ready',
        message TEXT NOT NULL DEFAULT '',
        details_json TEXT NOT NULL DEFAULT '{}',
        technical_error TEXT NOT NULL DEFAULT '',
        actions INTEGER NOT NULL DEFAULT 0,
        evidence_path TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS execution_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        level TEXT NOT NULL DEFAULT 'INFO',
        category TEXT NOT NULL DEFAULT 'general',
        message TEXT NOT NULL,
        context_json TEXT NOT NULL DEFAULT '{}'
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_jobs_account ON jobs(account_id)",
    "CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status)",
    "CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at DESC)",
    "CREATE INDEX IF NOT EXISTS idx_logs_ts ON execution_logs(ts)",
    "CREATE INDEX IF NOT EXISTS idx_drafts_type ON drafts(listing_type)",
    "CREATE INDEX IF NOT EXISTS idx_drafts_updated_at ON drafts(listing_type, updated_at DESC)",
    "CREATE INDEX IF NOT EXISTS idx_fb_drafts_batch ON facebook_drafts(batch_id)",
    "CREATE INDEX IF NOT EXISTS idx_fb_drafts_acc_status ON facebook_drafts(account_id, status)",
    """
    CREATE TABLE IF NOT EXISTS location_countries (
        country_id TEXT PRIMARY KEY,
        country_name TEXT NOT NULL,
        iso2 TEXT NOT NULL,
        iso3 TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'active',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS location_states (
        state_id TEXT PRIMARY KEY,
        country_id TEXT NOT NULL REFERENCES location_countries(country_id),
        state_name TEXT NOT NULL,
        state_code TEXT NOT NULL,
        state_fips TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS location_cities (
        city_id TEXT PRIMARY KEY,
        state_id TEXT NOT NULL REFERENCES location_states(state_id),
        country_id TEXT NOT NULL DEFAULT 'US',
        city_name TEXT NOT NULL,
        normalized_name TEXT NOT NULL,
        state_code TEXT NOT NULL,
        state_fips TEXT NOT NULL,
        place_fips TEXT NOT NULL,
        population INTEGER NOT NULL DEFAULT 0,
        population_year INTEGER NOT NULL DEFAULT 2025,
        population_rank INTEGER NOT NULL DEFAULT 0,
        population_source TEXT NOT NULL DEFAULT 'US Census Bureau',
        population_vintage TEXT NOT NULL DEFAULT '2025',
        population_date TEXT NOT NULL DEFAULT '2025-07-01',
        latitude REAL,
        longitude REAL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS facebook_location_resolutions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        city_id TEXT,
        search_query TEXT NOT NULL,
        facebook_location_id TEXT,
        facebook_city_page_id TEXT,
        facebook_canonical_slug TEXT,
        facebook_display_name TEXT NOT NULL,
        last_verified_at TEXT NOT NULL,
        verification_status TEXT NOT NULL DEFAULT 'verified'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS campaign_location_settings (
        campaign_id TEXT PRIMARY KEY,
        location_mode TEXT NOT NULL DEFAULT 'STRUCTURED',
        country_id TEXT NOT NULL DEFAULT 'US',
        state_id TEXT,
        city_targeting_mode TEXT NOT NULL DEFAULT 'AUTOMATIC',
        selected_city_ids_json TEXT NOT NULL DEFAULT '[]',
        custom_location_text TEXT NOT NULL DEFAULT '',
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS listing_location_assignments (
        listing_id TEXT PRIMARY KEY,
        campaign_id TEXT NOT NULL DEFAULT '',
        account_id TEXT NOT NULL DEFAULT '',
        location_record_id TEXT,
        country_id TEXT NOT NULL DEFAULT 'US',
        state_id TEXT NOT NULL DEFAULT '',
        city_id TEXT,
        country_name TEXT NOT NULL DEFAULT 'United States',
        state_name TEXT NOT NULL DEFAULT '',
        state_code TEXT NOT NULL DEFAULT '',
        city_name TEXT NOT NULL DEFAULT '',
        population INTEGER NOT NULL DEFAULT 0,
        population_rank INTEGER NOT NULL DEFAULT 0,
        location_mode TEXT NOT NULL DEFAULT 'STRUCTURED',
        facebook_location_id TEXT,
        facebook_city_page_id TEXT,
        facebook_canonical_slug TEXT,
        location_resolution_status TEXT NOT NULL DEFAULT 'PENDING',
        assigned_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS custom_locations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        custom_location_text TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_loc_cities_state_pop ON location_cities(state_id, population DESC, normalized_name ASC)",
    "CREATE INDEX IF NOT EXISTS idx_loc_cities_state_code ON location_cities(state_code)",
    "CREATE INDEX IF NOT EXISTS idx_loc_cities_norm_name ON location_cities(normalized_name)",
    "CREATE INDEX IF NOT EXISTS idx_loc_cities_place_fips ON location_cities(place_fips)",
    "CREATE INDEX IF NOT EXISTS idx_fb_loc_res_query ON facebook_location_resolutions(search_query)",
    "CREATE INDEX IF NOT EXISTS idx_fb_loc_res_query_nocase ON facebook_location_resolutions(search_query COLLATE NOCASE, verification_status, id)",
    "CREATE INDEX IF NOT EXISTS idx_fb_loc_res_city ON facebook_location_resolutions(city_id)",
    "CREATE INDEX IF NOT EXISTS idx_fb_loc_res_lookup ON facebook_location_resolutions(city_id, verification_status, id)",
    "CREATE INDEX IF NOT EXISTS idx_listing_loc_camp ON listing_location_assignments(campaign_id)",
    "CREATE INDEX IF NOT EXISTS idx_listing_loc_acc ON listing_location_assignments(account_id)",
)


class Database:
    """Thread-safe SQLite engine with WAL journaling."""

    _instance: "Database | None" = None
    _instance_lock = threading.RLock()

    def __init__(self, db_path: Path | None = None) -> None:
        if db_path is None:
            db_path = _current_user_data_dir() / "lashary.db"
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        # A single connection is enough because Python's GIL serializes access
        # and we explicitly use a check_same_thread=False conn with a writer lock
        # so concurrent automation workers do not block each other needlessly.
        self._writer_lock = threading.RLock()
        self._conn = sqlite3.connect(
            str(self._db_path),
            check_same_thread=False,
            isolation_level=None,  # autocommit; we manage transactions explicitly
            timeout=15.0,
        )
        self._conn.row_factory = sqlite3.Row
        self._configure()
        self._apply_schema()
        self._seed_locations()

    @property
    def db_path(self) -> Path:
        return self._db_path

    def _configure(self) -> None:
        with self._writer_lock:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA synchronous=NORMAL")
            self._conn.execute("PRAGMA foreign_keys=ON")
            self._conn.execute("PRAGMA busy_timeout=15000")
            self._conn.execute("PRAGMA temp_store=MEMORY")
            self._conn.execute("PRAGMA cache_size=-16000")

    def _apply_schema(self) -> None:
        with self._writer_lock:
            for statement in SCHEMA_STATEMENTS:
                self._conn.execute(statement)
            self._conn.commit()

    def _seed_locations(self) -> None:
        """Populate location tables from bundled Census Vintage 2025 dataset if empty."""
        with self._writer_lock:
            cur = self._conn.cursor()
            try:
                cur.execute("SELECT COUNT(*) FROM location_states")
                row = cur.fetchone()
                if row and row[0] >= 51:
                    return
            except Exception:
                pass

            asset_path = Path(__file__).resolve().parent.parent / "assets" / "us_census_vintage_2025.json.gz"
            if not asset_path.exists():
                return
            try:
                import gzip
                with gzip.open(asset_path, "rt", encoding="utf-8") as f:
                    data = json.load(f)

                # 1. Seed country
                cur.execute(
                    "INSERT OR REPLACE INTO location_countries (country_id, country_name, iso2, iso3, status) "
                    "VALUES ('US', 'United States', 'US', 'USA', 'active')"
                )

                # 2. Seed states
                states = data.get("states", [])
                cur.executemany(
                    "INSERT OR REPLACE INTO location_states (state_id, country_id, state_name, state_code, state_fips) "
                    "VALUES (?, ?, ?, ?, ?)",
                    [(s["state_id"], s["country_id"], s["state_name"], s["state_code"], s["state_fips"]) for s in states],
                )

                # 3. Seed cities
                cities_by_state = data.get("cities_by_state", {})
                city_tuples = []
                for st_code, places in cities_by_state.items():
                    for p in places:
                        city_tuples.append((
                            p["city_id"],
                            p["state_id"],
                            p.get("country_id", "US"),
                            p["city_name"],
                            p["normalized_name"],
                            p["state_code"],
                            p["state_fips"],
                            p["place_fips"],
                            p["population"],
                            p.get("population_year", 2025),
                            p.get("population_rank", 0),
                            p.get("population_source", "US Census Bureau"),
                            p.get("population_vintage", "2025"),
                            p.get("population_date", "2025-07-01"),
                        ))

                cur.executemany(
                    "INSERT OR REPLACE INTO location_cities ("
                    "city_id, state_id, country_id, city_name, normalized_name, state_code, state_fips, place_fips, "
                    "population, population_year, population_rank, population_source, population_vintage, population_date"
                    ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    city_tuples,
                )
                self._conn.commit()
                logger.info("Successfully seeded %d U.S. Census Vintage 2025 cities across %d states.", len(city_tuples), len(states))
            except Exception as exc:
                logger.warning("Failed to seed structured locations: %s", exc)

    @classmethod
    def get(cls) -> "Database":
        with cls._instance_lock:
            expected_path = _current_user_data_dir() / "lashary.db"
            if cls._instance is not None and cls._instance.db_path != expected_path:
                cls.reset()
            if cls._instance is None:
                cls._instance = cls()
            return cls._instance

    @classmethod
    def instance(cls) -> "Database":
        return cls.get()

    @classmethod
    def reset(cls) -> None:
        """Drop the cached singleton; primarily used by unit tests."""
        with cls._instance_lock:
            if cls._instance is not None:
                try:
                    cls._instance.close()
                except Exception:
                    pass
                cls._instance = None

    def close(self) -> None:
        with self._writer_lock:
            try:
                self._conn.commit()
            except Exception:
                pass
            try:
                self._conn.close()
            except Exception:
                pass

    @contextmanager
    def transaction(self):
        """Context manager providing atomic execution with automatic commit and rollback."""
        with self._writer_lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                yield self
                self._conn.execute("COMMIT")
            except Exception:
                try:
                    self._conn.execute("ROLLBACK")
                except Exception:
                    pass
                raise

    def execute(self, sql: str, params: Any = None) -> sqlite3.Cursor:
        with self._writer_lock:
            cur = self._conn.execute(sql, params if params is not None else ())
            self._conn.commit()
            return cur

    def executemany(self, sql: str, params: Iterable[Any]) -> sqlite3.Cursor:
        with self._writer_lock:
            cur = self._conn.executemany(sql, list(params))
            self._conn.commit()
            return cur

    def query(
        self,
        sql: str,
        params: Any = None,
        one: bool = False,
    ) -> list[dict[str, Any]]:
        with self._writer_lock:
            cur = self._conn.execute(sql, params if params is not None else ())
            rows = [dict(row) for row in cur.fetchall()]
        if one:
            return rows[0] if rows else {}
        return rows

    def upsert(
        self,
        table: str,
        primary_key: str,
        record: Mapping[str, Any],
        extra_columns: Sequence[str] | None = None,
    ) -> None:
        """Insert-or-replace a row with JSON payload passthrough columns.

        `extra_columns` are extracted from `record.pop(...)` style keys when
        present; otherwise they are pulled from a nested ``record['payload']``
        mapping so adapters can pass a single source of truth.
        """
        if not record:
            return
        columns = {primary_key}
        for col in extra_columns or ():
            columns.add(col)
        if "payload_json" in record:
            columns.add("payload_json")
        values: dict[str, Any] = {}
        for col in columns:
            values[col] = self._coerce_value(table, col, record.get(col))
        placeholders = ", ".join(f":{col}" for col in values)
        assignments = ", ".join(
            f"{col}=excluded.{col}" for col in values if col != primary_key
        )
        sql = (
            f"INSERT INTO {table} ({', '.join(values)}) VALUES ({placeholders}) "
            f"ON CONFLICT({primary_key}) DO UPDATE SET {assignments}"
        )
        with self._writer_lock:
            self._conn.execute(sql, values)
            self._conn.commit()

    @staticmethod
    def _coerce_value(table: str, column: str, value: Any) -> Any:
        if column == "payload_json":
            if isinstance(value, str):
                return value
            return json.dumps(value if value is not None else {}, ensure_ascii=False, default=str)
        if value is None:
            return None
        if column.endswith("_json") and not isinstance(value, str):
            return json.dumps(value, ensure_ascii=False, default=str)
        if column.endswith("_at") and value is True:
            return "1"
        return value

    # ------------------------------------------------------------------ locations
    def save_campaign_location_settings(
        self,
        campaign_id: str,
        settings: Mapping[str, Any],
    ) -> None:
        """Saves campaign location settings."""
        if not campaign_id:
            return
        selected_cities = settings.get("selected_city_ids", [])
        if not isinstance(selected_cities, str):
            selected_cities = json.dumps(list(selected_cities))
        sql = (
            "INSERT INTO campaign_location_settings "
            "(campaign_id, location_mode, country_id, state_id, city_targeting_mode, selected_city_ids_json, custom_location_text, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP) "
            "ON CONFLICT(campaign_id) DO UPDATE SET "
            "location_mode=excluded.location_mode, "
            "country_id=excluded.country_id, "
            "state_id=excluded.state_id, "
            "city_targeting_mode=excluded.city_targeting_mode, "
            "selected_city_ids_json=excluded.selected_city_ids_json, "
            "custom_location_text=excluded.custom_location_text, "
            "updated_at=CURRENT_TIMESTAMP"
        )
        self.execute(
            sql,
            (
                str(campaign_id),
                str(settings.get("location_mode") or "STRUCTURED").upper(),
                str(settings.get("country_id") or "US").upper(),
                str(settings.get("state_id") or settings.get("state_code") or "TX"),
                str(settings.get("city_targeting_mode") or "AUTOMATIC").upper(),
                selected_cities,
                str(settings.get("custom_location_text") or ""),
            ),
        )

    def get_campaign_location_settings(self, campaign_id: str) -> dict[str, Any] | None:
        """Retrieves campaign location settings."""
        rows = self.query(
            "SELECT campaign_id, location_mode, country_id, state_id, city_targeting_mode, "
            "selected_city_ids_json, custom_location_text, updated_at "
            "FROM campaign_location_settings WHERE campaign_id = ?",
            (str(campaign_id),),
        )
        if not rows:
            return None
        r = rows[0]
        sel_cities = []
        try:
            sel_cities = json.loads(r["selected_city_ids_json"] or "[]")
        except Exception:
            pass
        return {
            "campaign_id": r["campaign_id"],
            "location_mode": r["location_mode"],
            "country_id": r["country_id"],
            "state_id": r["state_id"],
            "city_targeting_mode": r["city_targeting_mode"],
            "selected_city_ids": sel_cities,
            "custom_location_text": r["custom_location_text"],
            "updated_at": r["updated_at"],
        }

    _LISTING_LOC_ASSIGN_SQL = (
        "INSERT INTO listing_location_assignments "
        "(listing_id, campaign_id, account_id, location_record_id, country_id, state_id, city_id, "
        "country_name, state_name, state_code, city_name, population, population_rank, location_mode, "
        "facebook_location_id, facebook_city_page_id, facebook_canonical_slug, location_resolution_status, assigned_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP) "
        "ON CONFLICT(listing_id) DO UPDATE SET "
        "campaign_id=excluded.campaign_id, "
        "account_id=excluded.account_id, "
        "location_record_id=excluded.location_record_id, "
        "country_id=excluded.country_id, "
        "state_id=excluded.state_id, "
        "city_id=excluded.city_id, "
        "country_name=excluded.country_name, "
        "state_name=excluded.state_name, "
        "state_code=excluded.state_code, "
        "city_name=excluded.city_name, "
        "population=excluded.population, "
        "population_rank=excluded.population_rank, "
        "location_mode=excluded.location_mode, "
        "facebook_location_id=excluded.facebook_location_id, "
        "facebook_city_page_id=excluded.facebook_city_page_id, "
        "facebook_canonical_slug=excluded.facebook_canonical_slug, "
        "location_resolution_status=excluded.location_resolution_status, "
        "assigned_at=CURRENT_TIMESTAMP"
    )

    @staticmethod
    def _listing_loc_assign_params(record: Mapping[str, Any]) -> tuple[Any, ...]:
        return (
            str(record.get("listing_id") or ""),
            str(record.get("campaign_id") or ""),
            str(record.get("account_id") or ""),
            str(record.get("location_record_id") or ""),
            str(record.get("country_id") or record.get("country_code") or "US"),
            str(record.get("state_id") or record.get("state_code") or ""),
            str(record.get("city_id") or "") if record.get("city_id") is not None else None,
            str(record.get("country_name") or "United States"),
            str(record.get("state_name") or ""),
            str(record.get("state_code") or ""),
            str(record.get("city_name") or record.get("custom_location_text") or ""),
            int(record.get("population") or 0),
            int(record.get("population_rank") or 0),
            str(record.get("location_mode") or "STRUCTURED"),
            record.get("facebook_location_id"),
            record.get("facebook_city_page_id"),
            record.get("facebook_canonical_slug"),
            str(record.get("location_resolution_status") or "PENDING"),
        )

    def save_listing_location_assignment(self, record: Mapping[str, Any]) -> None:
        """Saves a per-listing immutable location snapshot."""
        self.execute(self._LISTING_LOC_ASSIGN_SQL, self._listing_loc_assign_params(record))

    def save_listing_location_assignments_batch(self, records: list[Mapping[str, Any]]) -> None:
        """Saves multiple per-listing location snapshots in a single SQLite transaction."""
        if not records:
            return
        rows = [self._listing_loc_assign_params(rec) for rec in records]
        with self._writer_lock:
            self._conn.execute("BEGIN")
            try:
                self._conn.executemany(self._LISTING_LOC_ASSIGN_SQL, rows)
                self._conn.execute("COMMIT")
            except Exception:
                self._conn.execute("ROLLBACK")
                raise

    def get_listing_location_assignment(self, listing_id: str) -> dict[str, Any] | None:
        """Retrieves assigned location snapshot for a listing."""
        rows = self.query(
            "SELECT listing_id, campaign_id, account_id, location_record_id, country_id, state_id, city_id, "
            "country_name, state_name, state_code, city_name, population, population_rank, location_mode, "
            "facebook_location_id, facebook_city_page_id, facebook_canonical_slug, location_resolution_status, assigned_at "
            "FROM listing_location_assignments WHERE listing_id = ?",
            (str(listing_id),),
        )
        return rows[0] if rows else None

    def update_listing_location_resolution(
        self,
        listing_id: str,
        status: str,
        facebook_location_id: str | None = None,
        facebook_city_page_id: str | None = None,
        facebook_canonical_slug: str | None = None,
    ) -> None:
        """Updates resolution status and resolved Facebook metadata."""
        sql = (
            "UPDATE listing_location_assignments SET "
            "location_resolution_status = ?, "
            "facebook_location_id = COALESCE(?, facebook_location_id), "
            "facebook_city_page_id = COALESCE(?, facebook_city_page_id), "
            "facebook_canonical_slug = COALESCE(?, facebook_canonical_slug) "
            "WHERE listing_id = ?"
        )
        self.execute(
            sql,
            (
                str(status),
                facebook_location_id,
                facebook_city_page_id,
                facebook_canonical_slug,
                str(listing_id),
            ),
        )

    def get_cached_facebook_resolution(
        self,
        city_id: str | None = None,
        search_query: str = "",
    ) -> dict[str, Any] | None:
        """Finds cached Facebook location resolution."""
        if city_id:
            rows = self.query(
                "SELECT id, city_id, search_query, facebook_location_id, facebook_city_page_id, "
                "facebook_canonical_slug, facebook_display_name, last_verified_at, verification_status "
                "FROM facebook_location_resolutions WHERE city_id = ? AND verification_status = 'verified' "
                "ORDER BY id DESC LIMIT 1",
                (str(city_id),),
            )
            if rows:
                return rows[0]
        if search_query:
            rows = self.query(
                "SELECT id, city_id, search_query, facebook_location_id, facebook_city_page_id, "
                "facebook_canonical_slug, facebook_display_name, last_verified_at, verification_status "
                "FROM facebook_location_resolutions WHERE search_query = ? COLLATE NOCASE AND verification_status = 'verified' "
                "ORDER BY id DESC LIMIT 1",
                (str(search_query).strip(),),
            )
            if rows:
                return rows[0]
        return None

    def save_cached_facebook_resolution(
        self,
        city_id: str | None,
        search_query: str,
        facebook_display_name: str,
        facebook_location_id: str | None = None,
        facebook_city_page_id: str | None = None,
        facebook_canonical_slug: str | None = None,
    ) -> None:
        """Caches a successfully resolved and verified Facebook Marketplace location."""
        sql = (
            "INSERT INTO facebook_location_resolutions "
            "(city_id, search_query, facebook_location_id, facebook_city_page_id, "
            "facebook_canonical_slug, facebook_display_name, last_verified_at, verification_status) "
            "VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, 'verified')"
        )
        self.execute(
            sql,
            (
                str(city_id) if city_id else None,
                str(search_query).strip(),
                facebook_location_id,
                facebook_city_page_id,
                facebook_canonical_slug,
                str(facebook_display_name).strip(),
            ),
        )

    # ------------------------------------------------------------------ migration
    def _ensure_migrated(self, marker_filename: str = "storage_migrated.flag") -> bool:
        flag_path = self._db_path.parent / marker_filename
        if flag_path.exists():
            return False
        self.migrate_from_json()
        try:
            flag_path.write_text("1", encoding="utf-8")
        except OSError:
            pass
        return True

    def migrate_from_json(self) -> dict[str, int]:
        """One-time copy from legacy JSON files into SQLite; idempotent."""
        user_dir = _current_user_data_dir()
        counts: dict[str, int] = {
            "accounts": 0,
            "listing_groups": 0,
            "account_groups": 0,
            "assignments": 0,
            "campaigns": 0,
            "jobs": 0,
            "drafts": 0,
        }
        try:
            accounts_raw = LocalStorage.load_json("accounts.json").get("accounts") or []
            for item in accounts_raw:
                item = dict(item)
                for field in ("password", "cookies_json", "proxy", "two_factor_secret"):
                    encrypted = item.get(field) or ""
                    if encrypted and not item.get("_sensitive_fields_encrypted"):
                        continue
                    if item.get("_sensitive_fields_encrypted"):
                        item[field] = LocalStorage.decrypt_data(encrypted) if encrypted else None
                payload = {k: v for k, v in item.items() if k not in {"_sensitive_fields_encrypted"}}
                self.upsert(
                    "accounts",
                    primary_key="id",
                    record={
                        "id": payload.get("id", ""),
                        "name": payload.get("name", "FB Account"),
                        "sub_name": payload.get("sub_name", "Default"),
                        "login_method": payload.get("login_method", "auto"),
                        "username": payload.get("username"),
                        "password": payload.get("password"),
                        "cookies_json": payload.get("cookies_json"),
                        "c_user": payload.get("c_user"),
                        "two_factor_secret": payload.get("two_factor_secret"),
                        "group_name": payload.get("group_name", "Default Group"),
                        "profile_dir": payload.get("profile_dir"),
                        "preferred_browser": payload.get("preferred_browser", "auto"),
                        "browser_path": payload.get("browser_path"),
                        "ix_profile_id": payload.get("ix_profile_id"),
                        "status": payload.get("status", "Active"),
                        "last_used": payload.get("last_used"),
                        "proxy": payload.get("proxy"),
                        "payload_json": payload,
                    },
                )
                counts["accounts"] += 1
        except Exception as exc:
            logger.warning("Account migration skipped: %s", exc)

        try:
            workspace = LocalStorage.load_json("automation_workspace.json") or {}
            for listing_type, groups in (workspace.get("data_groups") or {}).items():
                for name, payload in (groups or {}).items():
                    self.execute(
                        "INSERT OR REPLACE INTO listing_groups (listing_type, name, payload_json) VALUES (?, ?, ?)",
                        (
                            str(listing_type or "item"),
                            str(name),
                            json.dumps(payload if payload is not None else {}, ensure_ascii=False, default=str),
                        ),
                    )
                    counts["listing_groups"] += 1
            for idx, name in enumerate(workspace.get("account_groups") or []):
                self.execute(
                    "INSERT OR REPLACE INTO account_groups (name, position) VALUES (?, ?)",
                    (str(name), int(idx)),
                )
                counts["account_groups"] += 1
            for account_id, group_name in (workspace.get("assignments") or {}).items():
                self.execute(
                    "INSERT OR REPLACE INTO assignments (account_id, group_name) VALUES (?, ?)",
                    (str(account_id), str(group_name)),
                )
                counts["assignments"] += 1
        except Exception as exc:
            logger.warning("Workspace migration skipped: %s", exc)

        try:
            campaigns_raw = LocalStorage.load_json("campaigns.json")
            for item in (campaigns_raw.get("campaigns") or []) if isinstance(campaigns_raw, dict) else []:
                self.upsert(
                    "campaigns",
                    primary_key="id",
                    record={"id": str(item.get("id") or ""), "payload_json": item},
                )
                counts["campaigns"] += 1
        except Exception as exc:
            logger.warning("Campaign migration skipped: %s", exc)

        try:
            jobs_raw = LocalStorage.load_json("job_history.json") or {}
            for item in (jobs_raw.get("jobs") or [])[:200]:
                self.upsert(
                    "jobs",
                    primary_key="id",
                    record={
                        "id": str(item.get("id") or ""),
                        "account_id": item.get("account_id"),
                        "job_type": item.get("job_type", ""),
                        "assignment": item.get("assignment", ""),
                        "draft_id": item.get("draft_id", ""),
                        "facebook_draft_id": item.get("facebook_draft_id", ""),
                        "facebook_draft_url": item.get("facebook_draft_url", ""),
                        "status": item.get("status", "ready"),
                        "message": item.get("message", ""),
                        "details_json": item.get("details") or {},
                        "technical_error": item.get("technical_error", ""),
                        "actions": int(item.get("actions", 0) or 0),
                        "evidence_path": item.get("evidence_path", ""),
                        "created_at": item.get("created_at"),
                        "updated_at": item.get("updated_at"),
                    },
                )
                counts["jobs"] += 1
        except Exception as exc:
            logger.warning("Job history migration skipped: %s", exc)

        try:
            drafts_raw = LocalStorage.load_json("listing_drafts.json").get("drafts") or []
            for item in drafts_raw:
                payload = item.get("payload") or {}
                self.execute(
                    """
                    INSERT OR REPLACE INTO drafts (id, listing_type, payload_json, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        str(item.get("id") or ""),
                        str(item.get("listing_type") or "item"),
                        json.dumps(payload, ensure_ascii=False, default=str),
                        str(item.get("created_at") or _now_iso()),
                        str(item.get("updated_at") or _now_iso()),
                    ),
                )
                counts["drafts"] += 1
        except Exception as exc:
            logger.warning("Drafts migration skipped: %s", exc)

        return counts


# Ensure schema/migrations are applied the first time the module is imported.
def _bootstrap() -> None:
    try:
        engine = Database.get()
        engine._ensure_migrated()
    except Exception as exc:  # pragma: no cover - the engine is fault tolerant
        logger.warning("SQLite bootstrap deferred: %s", exc)


_bootstrap()
