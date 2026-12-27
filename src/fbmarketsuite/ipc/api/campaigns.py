"""Desktop API operations for campaigns."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4
from fbmarketsuite.ipc.automation_controller import AUTOMATION_CONTROLLER, CommandError
from fbmarketsuite.storage.campaign_storage import CampaignStorage
from fbmarketsuite.storage.scheduler_storage import SchedulerStorage


class CampaignsService:
    @classmethod
    def campaigns(cls) -> list[dict[str, Any]]:
        return CampaignStorage.load_campaigns()

    @classmethod
    def save_campaign(cls, payload: dict[str, Any]) -> dict[str, Any]:
        campaign = CampaignStorage.save_campaign(payload)
        cid = str(payload.get("id") or (campaign.get("id") if isinstance(campaign, dict) else "")).strip()
        loc_settings = payload.get("location_settings")
        if loc_settings and isinstance(loc_settings, dict):
            from fbmarketsuite.storage.database import Database
            Database.get().save_campaign_location_settings(cid, loc_settings)
        elif payload.get("location_mode") or payload.get("state_id") or payload.get("state_code"):
            from fbmarketsuite.storage.database import Database
            Database.get().save_campaign_location_settings(cid, payload)
        return {"ok": True, "campaign": campaign}

    @classmethod
    def delete_campaign(cls, payload: dict[str, Any]) -> dict[str, Any]:
        cid = str(payload.get("id") or "").strip()
        if not cid:
            raise CommandError("Campaign ID is required.")
        if not CampaignStorage.delete_campaign(cid):
            raise CommandError("Campaign could not be found or removed.")
        return {"ok": True, "id": cid}

    @classmethod
    def run_campaign(cls, payload: dict[str, Any]) -> dict[str, Any]:
        cid = str(payload.get("id") or "").strip()
        campaign = CampaignStorage.get_campaign(cid)
        if not campaign:
            raise CommandError("Campaign not found.")
        account_ids = list(campaign.get("account_ids") or [])
        if not account_ids:
            raise CommandError("This campaign has no assigned accounts.")

        loc_settings = None
        try:
            from fbmarketsuite.storage.database import Database
            loc_settings = Database.get().get_campaign_location_settings(cid)
        except Exception:
            pass

        command = {
            "accountIds": account_ids,
            "listingGroup": campaign.get("group_name", "Default"),
            "automationKey": campaign.get("mode", "old_listings"),
            "executionMode": "DRAFT_PUBLISH",
            "publishStrategy": "batch",
            "confirmPublish": True,
            "requestId": f"camp-{cid[:8]}-{uuid4().hex[:6]}",
        }
        if loc_settings:
            command["location_settings"] = loc_settings

        state = AUTOMATION_CONTROLLER.start(command)
        campaign["status"] = "Running"
        campaign["last_run"] = datetime.now(timezone.utc).isoformat()
        CampaignStorage.save_campaign(campaign)
        return {"ok": True, "state": state}

    @classmethod
    def location_countries(cls) -> list[dict[str, Any]]:
        from fbmarketsuite.automation.us_census_service import USCensusLocationService
        return USCensusLocationService.get_countries()

    @classmethod
    def location_states(cls, country_id: str = "US") -> list[dict[str, Any]]:
        from fbmarketsuite.automation.us_census_service import USCensusLocationService
        return USCensusLocationService.get_states(country_id=country_id)

    @classmethod
    def location_cities(
        cls,
        state_identifier: str,
        limit: int | None = 100,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        from fbmarketsuite.automation.us_census_service import USCensusLocationService
        return USCensusLocationService.get_cities_for_state(state_identifier, limit=limit, offset=offset)

    @classmethod
    def location_search(
        cls,
        state_identifier: str,
        query: str,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        from fbmarketsuite.automation.us_census_service import USCensusLocationService
        return USCensusLocationService.search_cities(state_identifier, query=query, limit=limit)

    @classmethod
    def location_preflight(
        cls,
        country_id: str = "US",
        state_identifier: str = "TX",
        location_mode: str = "STRUCTURED",
        city_targeting_mode: str = "AUTOMATIC",
        selected_city_ids: Sequence[str] | None = None,
        custom_location_text: str = "",
    ) -> dict[str, Any]:
        from fbmarketsuite.automation.us_census_service import USCensusLocationService
        return USCensusLocationService.get_preflight_summary(
            country_id=country_id,
            state_identifier=state_identifier,
            location_mode=location_mode,
            city_targeting_mode=city_targeting_mode,
            selected_city_ids=selected_city_ids,
            custom_location_text=custom_location_text,
        )

    @classmethod
    def save_campaign_location_settings(cls, body: dict[str, Any]) -> dict[str, Any]:
        from fbmarketsuite.storage.database import Database
        campaign_id = str(body.get("campaign_id") or "").strip()
        if not campaign_id:
            return {"ok": False, "error": "campaign_id_required"}
        Database.get().save_campaign_location_settings(campaign_id, body)
        return {"ok": True, "campaign_id": campaign_id}

    @classmethod
    def get_campaign_location_settings(cls, campaign_id: str) -> dict[str, Any] | None:
        from fbmarketsuite.storage.database import Database
        return Database.get().get_campaign_location_settings(campaign_id)

    @classmethod
    def schedules(cls) -> list[dict[str, Any]]:
        return SchedulerStorage.load_schedules()

    @classmethod
    def save_schedule(cls, payload: dict[str, Any]) -> dict[str, Any]:
        return {"ok": True, "schedule": SchedulerStorage.save_schedule(payload)}

    @classmethod
    def delete_schedule(cls, payload: dict[str, Any]) -> dict[str, Any]:
        sid = str(payload.get("id") or "").strip()
        if not sid:
            raise CommandError("Schedule ID is required.")
        if not SchedulerStorage.delete_schedule(sid):
            raise CommandError("Schedule could not be found or removed.")
        return {"ok": True, "id": sid}

    @classmethod
    def run_schedule_now(cls, payload: dict[str, Any]) -> dict[str, Any]:
        sid = str(payload.get("id") or "").strip()
        schedule = SchedulerStorage.get_schedule(sid)
        if not schedule:
            raise CommandError("Schedule not found.")
        cid = str(schedule.get("campaign_id") or "").strip()
        if not cid:
            raise CommandError("This schedule has no linked campaign.")
        res = cls.run_campaign({"id": cid})
        schedule["last_run"] = datetime.now(timezone.utc).isoformat()
        schedule["last_result"] = "Launched"
        SchedulerStorage.save_schedule(schedule)
        return res
