"""Sensor entities for the VEVOR EM6200-48L."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfElectricCurrent, UnitOfElectricPotential, UnitOfPower, UnitOfFrequency, UnitOfApparentPower, UnitOfTemperature, PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import VevorCoordinator
from .const import DOMAIN


@dataclass(frozen=True)
class SensorDescription:
    key: str
    name: str
    unit: str | None = None
    device_class: SensorDeviceClass | None = None
    state_class: SensorStateClass | None = SensorStateClass.MEASUREMENT


SENSORS = (
    SensorDescription("state", "Inverter State", state_class=None),
    SensorDescription("pv_power", "PV Power", UnitOfPower.WATT, SensorDeviceClass.POWER),
    SensorDescription("pv_voltage", "PV Voltage", UnitOfElectricPotential.VOLT, SensorDeviceClass.VOLTAGE),
    SensorDescription("pv_current", "PV Current", UnitOfElectricCurrent.AMPERE, SensorDeviceClass.CURRENT),
    SensorDescription("battery_voltage", "Battery Voltage", UnitOfElectricPotential.VOLT, SensorDeviceClass.VOLTAGE),
    SensorDescription("battery_current", "Battery Current", UnitOfElectricCurrent.AMPERE, SensorDeviceClass.CURRENT),
    SensorDescription("battery_power", "Battery Power", UnitOfPower.WATT, SensorDeviceClass.POWER),
    SensorDescription("grid_voltage", "Grid Voltage", UnitOfElectricPotential.VOLT, SensorDeviceClass.VOLTAGE),
    SensorDescription("grid_frequency", "Grid Frequency", UnitOfFrequency.HERTZ, SensorDeviceClass.FREQUENCY),
    SensorDescription("grid_power", "Grid Power", UnitOfPower.WATT, SensorDeviceClass.POWER),
    SensorDescription("load_power", "Load Power", UnitOfPower.WATT, SensorDeviceClass.POWER),
    SensorDescription("load_percentage", "Load Percentage", PERCENTAGE),
    SensorDescription("output_voltage", "Output Voltage", UnitOfElectricPotential.VOLT, SensorDeviceClass.VOLTAGE),
    SensorDescription("output_current", "Output Current", UnitOfElectricCurrent.AMPERE, SensorDeviceClass.CURRENT),
    SensorDescription("apparent_power", "Apparent Power", UnitOfApparentPower.VOLT_AMPERE, SensorDeviceClass.APPARENT_POWER),
    SensorDescription("dc_dc_temperature", "DC-DC Temperature", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE),
    SensorDescription("inverter_temperature", "Inverter Temperature", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE),
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: VevorCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(VevorSensor(coordinator, entry, description) for description in SENSORS)


class VevorSensor(SensorEntity):
    """A sensor backed by the latest inverter readings."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: VevorCoordinator, entry: ConfigEntry, description: SensorDescription) -> None:
        self.coordinator = coordinator
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_name = description.name
        self._attr_native_unit_of_measurement = description.unit
        self._attr_device_class = description.device_class
        self._attr_state_class = description.state_class
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="VEVOR EM6200-48L",
            manufacturer="VEVOR",
            model="EM6200-48L",
        )
        self._remove_listener = None

    @property
    def available(self) -> bool:
        return self.coordinator.data is not None

    @property
    def native_value(self) -> Any:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(self.entity_description.key)

    async def async_added_to_hass(self) -> None:
        self._remove_listener = self.coordinator.add_listener(self.async_write_ha_state)

    async def async_will_remove_from_hass(self) -> None:
        if self._remove_listener:
            self._remove_listener()
