"""Tests for Octopus Spain sensors."""

from unittest.mock import AsyncMock, patch, MagicMock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType

from custom_components.octopus_spain.sensor import async_setup_entry, OctopusWallet


@pytest.mark.parametrize("entry_id", ["octopus-entry-one", "octopus-entry-two"])
async def test_async_setup_entry_creates_sensors(hass: HomeAssistant, entry_id):
    """Test that async_setup_entry creates the expected sensors."""
    # Mock data to be returned by coordinator
    mock_data = {
        "12345": {
            "solar_wallet": 10.0,
            "octopus_credit": 20.0,
            "last_invoice": {"amount": 50.0, "issued": "2026-06-01", "start": "2026-05-01", "end": "2026-05-31"},
            "prices": {
                "peak": 0.1,
                "standard": 0.05,
                "valley": 0.02,
                "peak_with_taxes": 0.12,
                "standard_with_taxes": 0.07,
                "valley_with_taxes": 0.04,
                "surplus": 0.01,
            },
        }
    }

    # Patch both coordinators to avoid real API calls
    with (
        patch("custom_components.octopus_spain.sensor.OctopusCoordinator", autospec=True) as mock_coordinator_class,
        patch("custom_components.octopus_spain.sensor.EnergyCoordinator", autospec=True) as mock_energy_class,
    ):
        mock_coordinator = mock_coordinator_class.return_value
        mock_coordinator.data = mock_data
        mock_coordinator.async_config_entry_first_refresh = AsyncMock()

        mock_energy = mock_energy_class.return_value
        mock_energy.data = {"ES_TEST_CUPS": {"last_day_kwh": 5.0, "last_day_date": "2026-06-01"}}
        mock_energy.async_config_entry_first_refresh = AsyncMock()

        # Mock entry and async_add_entities
        mock_entry = MagicMock()
        mock_entry.entry_id = entry_id
        mock_entry.data = {"email": "test@test.com", "password": "password"}
        mock_async_add_entities = MagicMock()

        # Call the function
        await async_setup_entry(hass, mock_entry, mock_async_add_entities)

        # Verify that async_add_entities was called
        assert mock_async_add_entities.called
        sensors = mock_async_add_entities.call_args[0][0]

        # We expect sensors for:
        # Wallet, Credit, Invoice, CurrentPrice, Price(peak), Price(standard), Price(valley), Price(surplus)
        # Plus the consumption sensor for the supply: 9 sensors in one service.
        assert len(sensors) == 9
        for sensor in sensors:
            assert sensor.device_info["identifiers"] == {("octopus_spain", entry_id)}
            assert sensor.device_info["entry_type"] == DeviceEntryType.SERVICE
            assert sensor.device_info["name"] == "Octopus Spain"
        assert {sensor.unique_id for sensor in sensors} == {
            "solar_wallet_12345",
            "octopus_credit_12345",
            "last_invoice_12345",
            "current_price_12345",
            "peak_price_12345",
            "standard_price_12345",
            "valley_price_12345",
            "surplus_price_12345",
            "last_day_consumption_ES_TEST_CUPS",
        }


async def test_wallet_sensor_value():
    """Test the wallet sensor value is correctly updated from the coordinator."""
    mock_data = {
        "12345": {
            "solar_wallet": 10.0,
        }
    }
    mock_coordinator = MagicMock()
    mock_coordinator.data = mock_data

    sensor = OctopusWallet("12345", "solar_wallet", "Solar Wallet", mock_coordinator, True)
    sensor.async_write_ha_state = MagicMock()

    # pylint: disable=protected-access
    sensor._handle_coordinator_update()

    assert sensor.native_value == 10.0
