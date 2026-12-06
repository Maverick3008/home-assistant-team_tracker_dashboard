"""Check setup and reconfiguration with changing sensor availability."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from homeassistant.core import State
from custom_components.team_tracker_dashboard import config_flow as cf


def test_selection():
    asyncio.run(check_selection())


async def check_selection():
    hass = Mock()
    match = State("sensor.match", "PRE", {"event_name": "A-B", "team_name": "A", "opponent_name": "B"})
    short = State("sensor.short", "PRE", {"event_name": "A-B", "team_abbr": "A", "opponent_abbr": "B"})
    other = State("sensor.other", "0", {"friendly_name": "Other"})
    states = {s.entity_id: s for s in (match, short, other)}
    hass.states.get.side_effect = states.get
    hass.states.async_all.return_value = list(states.values())
    assert cf._suggest_name(hass, None) == cf.DEFAULT_NAME
    assert cf._suggest_name(hass, "sensor.other") == "Other"
    assert cf._suggest_name(hass, "sensor.short") == "Short"
    assert cf._suggest_name(hass, "sensor.lost") == "Lost"
    assert len(cf._team_tracker_entity_options(hass, "sensor.other")) == 3
    entry = SimpleNamespace(data={"source_entity": "sensor.match"}, options={}, entry_id="one")
    flow = cf.TeamTrackerDashboardConfigFlow()
    flow.async_set_unique_id = AsyncMock()
    flow._abort_if_unique_id_configured = Mock()
    options = flow.async_get_options_flow(entry)
    for current, step in ((flow, flow.async_step_user), (options, options.async_step_init)):
        current.hass = hass
        current.async_show_form = lambda **kw: kw
        current.async_create_entry = lambda **kw: kw
        hass.config_entries.async_entries.return_value = [entry] if current is options else []
        assert not (await step())["errors"]
        for key, reason in (("lost", "entity_not_found"), ("other", "not_team_tracker")):
            assert (await step({"source_entity": "sensor." + key}))["errors"]["base"] == reason
        data = {"source_entity": "sensor.match"}
        assert (await step(data))["data"]["display_name"] == "A"
        conflict = SimpleNamespace(entry_id="two", data={}, options=data)
        hass.config_entries.async_entries.return_value = [conflict]
        assert (await step(data))["errors"]["base"] == "already_configured"
    flow.async_set_unique_id.assert_awaited_with("sensor.match")
