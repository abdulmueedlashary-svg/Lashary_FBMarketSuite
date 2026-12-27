"""Desktop IPC routes for creative."""

from __future__ import annotations

from http import HTTPStatus
from typing import Any
from fbmarketsuite.services.ai_service import AIService
from fbmarketsuite.services.gemini_service import GeminiService

from fbmarketsuite.ipc.automation_controller import CommandError
from fbmarketsuite.ipc.background_tasks import BackgroundTaskManager
from fbmarketsuite.services.creative_styles import creative_style


def get_video_list(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.services.ai_video_studio import AIVideoStudioService
    payload = {"ok": True, "videos": AIVideoStudioService.get_instance().list_videos()}
    return payload


def get_video_voices(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.services.ai_video_studio import AIVideoStudioService
    payload = {"ok": True, "voices": AIVideoStudioService.AVAILABLE_VOICES}
    return payload


def post_ai_test(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    if body and any(body.get(k) for k in ("apiKey", "provider", "model")):
        payload = AIService.test_connection(
            provider=body.get("provider"),
            api_key=body.get("apiKey"),
            model=body.get("model"),
        )
    else:
        msg = GeminiService.test_connection()
        payload = {"ok": True, "message": msg}
    return HTTPStatus.OK, payload


def post_ai_active_models(_body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.ai import get_model_registry
    reg = get_model_registry()
    active_models = reg.get_active_model_list()
    specs = [reg.get_model_spec(m) for m in active_models]
    payload = {
        "ok": True,
        "models": [
            {
                "name": s.name if s else m,
                "display_name": s.display_name if s else m,
                "description": s.description if s else "",
                "category": s.category.value if s else "text_flash",
            }
            for m, s in zip(active_models, specs)
        ],
    }
    return HTTPStatus.OK, payload


def post_ai_generate_title(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = {
        "ok": True,
        "title": AIService.generate_seo_title(
            seed_title=str(body.get("title", "")),
            category=str(body.get("category", "Miscellaneous")),
        ),
    }
    return HTTPStatus.OK, payload


def post_ai_generate_titles(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = AIService.generate_seo_titles(
        seed_title=str(body.get("title") or body.get("seed_title", "")),
        category=str(body.get("category", "Miscellaneous")),
        count=int(body.get("count", 10)),
    )
    return HTTPStatus.OK, payload


def post_ai_generate_locations(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = AIService.generate_ai_locations(
        seed_title=str(body.get("title") or body.get("seed_title", "")),
        category=str(body.get("category", "Miscellaneous")),
        count=int(body.get("count", 10)),
        target_city=str(body.get("target_city") or body.get("targetCity", "")),
    )
    return HTTPStatus.OK, payload


def post_ai_generate_full_preview(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    def _run() -> dict[str, Any]:
        return AIService.generate_full_listing_preview(
            subject=str(body.get("title") or body.get("subject", "")),
            category=str(body.get("category", "Miscellaneous")),
            condition=str(body.get("condition", "New")),
            existing_desc=str(body.get("description", "")),
            count=int(body.get("count", 10)),
            target_city=str(body.get("target_city") or body.get("targetCity", "")),
            price=str(body.get("price", "")),
        )

    return BackgroundTaskManager.dispatch_optional_async("ai_full_preview", body, _run)


def post_ai_generate_description(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = {
        "ok": True,
        "description": AIService.generate_seo_description(
            seed_title=str(body.get("title", "")),
            category=str(body.get("category", "Miscellaneous")),
            condition=str(body.get("condition", "New")),
            existing_description=str(body.get("description", "")),
        ),
    }
    return HTTPStatus.OK, payload


def post_ai_improve_listing(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = {
        "ok": True,
        "text": AIService.improve_listing(
            str(body.get("title", "")), str(body.get("description", ""))
        ),
    }
    return HTTPStatus.OK, payload


def post_ai_seo_generate(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = AIService.generate_seo_listing(
        title=str(body.get("title", "")),
        description=str(body.get("description", "")),
        category=str(body.get("category", "Miscellaneous")),
        current_tags=str(body.get("tags", "")),
    )
    return HTTPStatus.OK, payload


def post_ai_bulk_improve(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    items = list(body.get("items") or [])

    def _run() -> dict[str, Any]:
        return {
            "ok": True,
            "items": AIService.bulk_batch_improve(items),
        }

    return BackgroundTaskManager.dispatch_optional_async("ai_bulk_improve", body, _run)


def post_ai_shuffle_images(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = {
        "ok": True,
        "images": AIService.shuffle_images(list(body.get("images") or [])),
    }
    return HTTPStatus.OK, payload


def post_ai_generate_tags(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = {
        "ok": True,
        "tags": AIService.generate_seo_tags(
            title=str(body.get("title", "")),
            category=str(body.get("category", "Miscellaneous")),
        ),
    }
    return HTTPStatus.OK, payload


def post_ai_generate_comments(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    payload = {
        "ok": True,
        "comments": AIService.generate_engagement_comments(
            topic=str(body.get("topic", "")),
            count=int(body.get("count", 8)),
            tone=str(body.get("tone", "friendly")),
        ),
    }
    return HTTPStatus.OK, payload


def post_ai_generate_images(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    style = str(body.get("visual_style") or "default")
    try:
        creative_style(style)
    except ValueError as exc:
        raise CommandError(str(exc)) from exc

    def _run() -> dict[str, Any]:
        return {
            "ok": True,
            "images": AIService.generate_listing_images(
                title=str(body.get("title", "")),
                category=str(body.get("category", "Miscellaneous")),
                description=str(body.get("description", "")),
                location=str(body.get("location", "USA")),
                custom_prompt=str(body.get("custom_prompt", "")),
                count=int(body.get("count", 1)),
                model=str(body.get("model", "nanobanana")),
                condition=str(body.get("condition", "New")),
                availability=str(body.get("availability", "In Stock")),
                price=str(body.get("price", "")),
                visual_style=style,
            ),
        }

    return BackgroundTaskManager.dispatch_optional_async("ai_generate_images", body, _run)


def post_ai_fulfill_all_from_first(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    target_city = str(body.get("target_city") or body.get("targetCity") or "")
    products = list(body.get("products") or [])

    def _run() -> dict[str, Any]:
        return {
            "ok": True,
            "products": AIService.fulfill_all_from_first(
                products,
                target_city=target_city,
            ),
        }

    return BackgroundTaskManager.dispatch_optional_async("ai_fulfill_all", body, _run)


def post_ai_generate_20_variations(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    target_city = str(body.get("target_city") or body.get("targetCity") or "")
    base_item = dict(body.get("base_item") or body.get("baseItem") or body)
    total_count = int(body.get("count") or 20)

    def _run() -> dict[str, Any]:
        return AIService.generate_20_variations(
            base_item=base_item,
            total_count=total_count,
            target_city=target_city,
        )

    return BackgroundTaskManager.dispatch_optional_async("ai_20_variations", body, _run)


def post_ai_generate_from_scratch(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    target_city = str(body.get("target_city") or body.get("targetCity") or "")

    def _run() -> dict[str, Any]:
        return AIService.generate_listing_from_scratch(
            category=str(body.get("category", "Household")),
            keyword=str(body.get("keyword", "")),
            condition=str(body.get("condition", "New")),
            price=str(body.get("price", "")),
            seed_title=str(body.get("seed_title") or body.get("title", "")),
            seed_description=str(body.get("seed_description") or body.get("description", "")),
            title_count=int(body.get("title_count", 15)),
            location_count=int(body.get("location_count", 10)),
            listing_count=int(body.get("count") or body.get("listing_count", 20)),
            image_folder=str(body.get("image_folder") or body.get("folder", "")),
            target_city=target_city,
        )

    return BackgroundTaskManager.dispatch_optional_async("ai_from_scratch", body, _run)


def get_video_status(_query: dict[str, list[str]]) -> dict[str, Any]:
    from fbmarketsuite.services.ai_video_studio import AIVideoStudioService

    studio = AIVideoStudioService.get_instance()
    return {"ok": True, "active_job": studio.get_active_job(), "ffmpeg_available": bool(studio.get_ffmpeg_binary())}


def post_video_generate(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from PIL import UnidentifiedImageError

    from fbmarketsuite.services.ai_video_studio import AIVideoStudioService
    from fbmarketsuite.services.video_compositor import VideoDesign

    options = body.get("design", {})
    if not isinstance(options, dict):
        raise CommandError("Video design must be an object.")
    try:
        design = VideoDesign(**options)
    except (ValueError, TypeError) as exc:
        raise CommandError(str(exc)) from exc

    from fbmarketsuite.utils.path_safety import validate_local_path
    raw_images = body.get("image_paths")
    safe_images: list[str] | None = None
    if isinstance(raw_images, list):
        safe_images = []
        for item in raw_images:
            txt = str(item or "").strip()
            if txt:
                try:
                    safe_images.append(str(validate_local_path(txt, label="Video image")))
                except ValueError as exc:
                    raise CommandError(str(exc), status=400) from exc

    def _create_clip() -> dict[str, Any]:
        record = AIVideoStudioService.get_instance().create_video_clip(
            title=str(body.get("title") or "Commercial Showcase"),
            prompt=str(body.get("prompt") or ""),
            script=str(body.get("script") or ""),
            voice_id=str(body.get("voice_id") or "en-US-JennyNeural"),
            duration=int(body.get("duration", 15)),
            image_paths=safe_images,
            price=str(body.get("price") or ""),
            city=str(body.get("city") or ""),
            niche=str(body.get("niche") or "Commercial"),
            design=design,
        )
        return {"ok": True, "video": record}

    if body.get("async") is True:
        return HTTPStatus.ACCEPTED, BackgroundTaskManager.get_instance().submit("video_generate", _create_clip)

    try:
        return HTTPStatus.OK, _create_clip()
    except (ValueError, TypeError, UnidentifiedImageError) as exc:
        raise CommandError(str(exc)) from exc
    except BlockingIOError as exc:
        raise CommandError(str(exc), status=409) from exc


def post_video_attach_listing(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.ai_video_studio import AIVideoStudioService

    result = AIVideoStudioService.get_instance().attach_to_listing(
        str(body.get("video_id") or ""), int(body.get("listing_index") or 0),
    )
    return (HTTPStatus.OK if result["ok"] else HTTPStatus.BAD_REQUEST), result


def post_video_script(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.ai_video_studio import AIVideoStudioService
    script_text = AIVideoStudioService.get_instance().generate_ai_script(
        product_title=str(body.get("title") or "Hot Product"),
        niche=str(body.get("niche") or "Commercial"),
        price=str(body.get("price") or ""),
        city=str(body.get("city") or ""),
        language=str(body.get("language") or "en"),
    )
    payload = {"ok": True, "script": script_text}
    return HTTPStatus.OK, payload


def post_video_delete(body: dict[str, Any]) -> tuple[HTTPStatus, dict[str, Any]]:
    from fbmarketsuite.services.ai_video_studio import AIVideoStudioService
    ok = AIVideoStudioService.get_instance().delete_video(str(body.get("video_id") or ""))
    payload = {"ok": ok}
    return HTTPStatus.OK, payload

GET_ROUTES = {
    "/v1/video/list": get_video_list,
    "/v1/video/voices": get_video_voices,
    "/v1/video/status": get_video_status,
}


POST_ROUTES = {
    "/v1/ai/test": post_ai_test,
    "/v1/ai/active-models": post_ai_active_models,
    "/v1/ai/generate-title": post_ai_generate_title,
    "/v1/ai/generate-titles": post_ai_generate_titles,
    "/v1/ai/generate-locations": post_ai_generate_locations,
    "/v1/ai/generate-full-preview": post_ai_generate_full_preview,
    "/v1/ai/generate-description": post_ai_generate_description,
    "/v1/ai/improve-listing": post_ai_improve_listing,
    "/v1/ai/seo-generate": post_ai_seo_generate,
    "/v1/ai/bulk-improve": post_ai_bulk_improve,
    "/v1/ai/shuffle-images": post_ai_shuffle_images,
    "/v1/ai/generate-tags": post_ai_generate_tags,
    "/v1/ai/generate-comments": post_ai_generate_comments,
    "/v1/ai/generate-images": post_ai_generate_images,
    "/v1/ai/fulfill-all-from-first": post_ai_fulfill_all_from_first,
    "/v1/ai/generate-20-variations": post_ai_generate_20_variations,
    "/v1/ai/generate-from-scratch": post_ai_generate_from_scratch,
    "/v1/video/generate": post_video_generate,
    "/v1/video/attach-to-listing": post_video_attach_listing,
    "/v1/video/script": post_video_script,
    "/v1/video/delete": post_video_delete,
}
