from unittest.mock import patch

from fbmarketsuite.services.system_telemetry import SystemTelemetry, _clamp_percent


def test_percent_values_are_clamped_for_safe_ui_progress():
    assert _clamp_percent(-12) == 0.0
    assert _clamp_percent(42.26) == 42.3
    assert _clamp_percent(140) == 100.0
    assert _clamp_percent("bad") == 0.0


def test_snapshot_contract_is_secret_free_and_uses_real_measurement_fields():
    with patch.object(SystemTelemetry, "_ensure_gpu_sample"), patch.object(
        SystemTelemetry, "_memory", return_value=(8_000, 16_000, 50.0)
    ), patch.object(SystemTelemetry, "_cpu_percent", return_value=21.5), patch.object(
        SystemTelemetry, "_process_memory", return_value=1_024
    ):
        SystemTelemetry._gpu_percent = 33.0
        SystemTelemetry._gpu_name = "Test GPU"
        SystemTelemetry._gpu_memory_bytes = 4_096
        snapshot = SystemTelemetry.snapshot()

    assert snapshot["cpuPercent"] == 21.5
    assert snapshot["ramPercent"] == 50.0
    assert snapshot["ramUsedBytes"] == 8_000
    assert snapshot["ramTotalBytes"] == 16_000
    assert snapshot["processMemoryBytes"] == 1_024
    assert snapshot["gpuAvailable"] is True
    assert snapshot["gpuPercent"] == 33.0
    assert snapshot["fanAvailable"] is False
    assert snapshot["fanRpm"] is None
    assert not any(
        sensitive in key.casefold()
        for key in snapshot
        for sensitive in ("cookie", "password", "token", "secret")
    )
