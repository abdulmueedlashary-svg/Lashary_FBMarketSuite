import pytest
from fbmarketsuite.ipc.flutter_host import FlutterApiService

def test_load_demo_pack():
    res = FlutterApiService.load_demo_pack()
    assert res["ok"] is True
    assert res["group_name"] == "Demo 50x Thunder Pack"
    assert res["product_count"] == 10
    assert "10 multi-niche items ready" in res["message"]
