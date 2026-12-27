"""Public desktop API service."""

from fbmarketsuite.ipc.api.overview import OverviewService
from fbmarketsuite.ipc.api.accounts import AccountsService
from fbmarketsuite.ipc.api.workspace import WorkspaceService
from fbmarketsuite.ipc.api.campaigns import CampaignsService
from fbmarketsuite.ipc.api.messaging import MessagingService
from fbmarketsuite.ipc.api.session import SessionService
from fbmarketsuite.ipc.api.system import SystemService


class FlutterApiService(
    OverviewService,
    AccountsService,
    WorkspaceService,
    CampaignsService,
    MessagingService,
    SessionService,
    SystemService,
):
    """Public desktop API facade shared by IPC and existing callers."""
