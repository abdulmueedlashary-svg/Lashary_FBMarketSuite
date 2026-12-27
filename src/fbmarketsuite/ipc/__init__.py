"""Local IPC surfaces used by alternate desktop frontends."""

# Keep this package initializer deliberately lightweight. Importing flutter_host
# here makes ``python -m fbmarketsuite.ipc.flutter_host`` load the module twice
# and produces a misleading runpy warning during desktop startup.
__all__: list[str] = []
