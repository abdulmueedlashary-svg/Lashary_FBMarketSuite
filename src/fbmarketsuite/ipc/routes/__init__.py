"""Method-specific registries for the desktop sidecar."""

from . import system
from . import workspace
from . import automation
from . import creative
from . import commercial

GET_ROUTES = {
    **system.GET_ROUTES,
    **workspace.GET_ROUTES,
    **automation.GET_ROUTES,
    **creative.GET_ROUTES,
    **commercial.GET_ROUTES,
}

POST_ROUTES = {
    **system.POST_ROUTES,
    **workspace.POST_ROUTES,
    **automation.POST_ROUTES,
    **creative.POST_ROUTES,
    **commercial.POST_ROUTES,
}
