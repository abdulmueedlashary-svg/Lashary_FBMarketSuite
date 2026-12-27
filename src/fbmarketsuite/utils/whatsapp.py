"""
WhatsApp Activation Link & Dynamic Message Generator
"""

import urllib.parse
from typing import Optional
from fbmarketsuite.constants import SUPPORT_WHATSAPP_NUMBER, SUPPORT_WHATSAPP_BASE_URL, APP_VERSION
from fbmarketsuite.licensing.device_service import DeviceService


def build_whatsapp_activation_message(
    display_name: str,
    email: str,
    account_id: str,
    requested_plan: str = "Solo",
    seat_count: int = 1,
    device_id: Optional[str] = None,
    os_version: Optional[str] = None
) -> str:
    """Compiles clean dynamic plain text message for WhatsApp account activation."""
    dev_info = DeviceService.get_device_info()
    dev_id = device_id or dev_info["device_id"]
    sys_os = os_version or dev_info["os_version"]

    message = (
        "Hello, I would like to activate my Lashary FBMarketSuite account.\n\n"
        f"Name: {display_name}\n"
        f"Email: {email}\n"
        f"Account ID: {account_id}\n"
        f"Requested Plan: {requested_plan}\n"
        f"Requested Seats: {seat_count}\n"
        f"Device ID: {dev_id}\n"
        f"Operating System: {sys_os}\n"
        f"App Version: {APP_VERSION}\n\n"
        "Please send me the account number and bank name."
    )
    return message


def build_whatsapp_url(
    display_name: str,
    email: str,
    account_id: str,
    requested_plan: str = "Solo",
    seat_count: int = 1,
    admin: int = 1,
) -> str:
    """Builds fully formatted wa.me URL with URL-encoded text for chosen admin."""
    from fbmarketsuite.constants import SECONDARY_SUPPORT_WHATSAPP_BASE_URL, SUPPORT_WHATSAPP_BASE_URL
    text_message = build_whatsapp_activation_message(
        display_name=display_name,
        email=email,
        account_id=account_id,
        requested_plan=requested_plan,
        seat_count=seat_count
    )
    encoded = urllib.parse.quote(text_message)
    base_url = SECONDARY_SUPPORT_WHATSAPP_BASE_URL if admin == 2 else SUPPORT_WHATSAPP_BASE_URL
    return f"{base_url}?text={encoded}"


def build_device_support_url(
    display_name: str,
    email: str,
    account_id: str,
    plan_name: str,
    seat_limit: int,
    approved_count: int,
    device_id: str,
) -> str:
    """Builds a support request for device approval or a full-seat reset."""
    issue = (
        "The plan seat limit is full. Please replace/reset an approved device."
        if seat_limit > 0 and approved_count >= seat_limit
        else "Please approve this computer for my account."
    )
    message = (
        "Hello, I need Lashary FBMarketSuite device support.\n\n"
        f"Name: {display_name}\n"
        f"Email: {email}\n"
        f"Account ID: {account_id}\n"
        f"Plan: {plan_name}\n"
        f"Approved Devices: {approved_count} / {seat_limit}\n"
        f"New Device ID: {device_id}\n"
        f"App Version: {APP_VERSION}\n\n"
        f"{issue}"
    )
    return f"{SUPPORT_WHATSAPP_BASE_URL}?text={urllib.parse.quote(message)}"
