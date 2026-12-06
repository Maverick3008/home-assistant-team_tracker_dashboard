"""Integration checks against the installed Home Assistant version."""
import importlib
import json
from pathlib import Path


def test_integration():
    root = Path("custom_components/team_tracker_dashboard")
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["domain"] == root.name
    assert manifest["version"] and manifest["name"]
    for path in root.rglob("*.json"):
        json.loads(path.read_text(encoding="utf-8"))
    package = "custom_components." + root.name
    integration = importlib.import_module(package)
    assert callable(integration.async_setup_entry)
    if manifest.get("config_flow"):
        flow = importlib.import_module(package + ".config_flow")
        assert any(hasattr(cls, "async_step_user") for cls in vars(flow).values() if isinstance(cls, type))
    for platform in ("sensor", "binary_sensor", "switch", "button", "number", "select"):
        if (root / (platform + ".py")).is_file():
            importlib.import_module(package + "." + platform)


def test_team_tracker_source_detection():
    from homeassistant.core import State
    from custom_components.team_tracker_dashboard.config_flow import _state_looks_like_team_tracker as valid

    attrs = {"event_name": "A vs B", "team_abbr": "A", "opponent_abbr": "B"}
    assert valid(State("sensor.match", "PRE", attrs))
    assert not valid(State("sensor.partial", "PRE", {"event_name": "A vs B"}))
    assert not valid(State("binary_sensor.match", "on", attrs))
    assert not valid(None)
