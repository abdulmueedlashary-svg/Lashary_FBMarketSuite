import os
import subprocess
from typing import Any

def get_silent_kwargs() -> dict[str, Any]:
    """Returns subprocess kwargs that completely hide console/terminal windows on Windows."""
    if os.name != "nt":
        return {}
    kwargs: dict[str, Any] = {}
    kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= getattr(subprocess, "STARTF_USESHOWWINDOW", 0x00000001)
    startupinfo.wShowWindow = getattr(subprocess, "SW_HIDE", 0)
    kwargs["startupinfo"] = startupinfo
    return kwargs

def silent_run(*args: Any, **kwargs: Any) -> subprocess.CompletedProcess:
    """Executes subprocess.run with window suppression flags guaranteed on Windows."""
    silent_kw = get_silent_kwargs()
    for k, v in silent_kw.items():
        if k not in kwargs:
            kwargs[k] = v
        elif k == "creationflags":
            kwargs[k] |= v
    return subprocess.run(*args, **kwargs)

def silent_popen(*args: Any, **kwargs: Any) -> subprocess.Popen:
    """Executes subprocess.Popen with window suppression flags guaranteed on Windows."""
    silent_kw = get_silent_kwargs()
    for k, v in silent_kw.items():
        if k not in kwargs:
            kwargs[k] = v
        elif k == "creationflags":
            kwargs[k] |= v
    return subprocess.Popen(*args, **kwargs)
