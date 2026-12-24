"""Additional numeric Renson measurements and an opt-in diagnostic view."""
from __future__ import annotations

from datetime import timedelta
import hashlib
import logging

import requests
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory, PERCENTAGE, UnitOfTemperature, UnitOfVolumeFlowRate
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from .measurement_values import leaves, measurement_kind, numeric, schema_fields

_LOGGER = logging.getLogger(__name__)

# These read-only routes are also used by the original integration.
_ENDPOINTS = ("sensors", "ventilation", "global")
_UNITS = {
    "temperature": (UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE),
    "flow": (UnitOfVolumeFlowRate.CUBIC_METERS_PER_HOUR, None),
    "rpm": ("rpm", None),
    "co2": ("ppm", SensorDeviceClass.CO2),
    "voc": (None, None),
    "humidity": (PERCENTAGE, SensorDeviceClass.HUMIDITY),
}


class RensonMeasurementsCoordinator(DataUpdateCoordinator):
    """Fetch each response once for all additional entities."""

    def __init__(self, hass, host, api_key):
        super().__init__(
            hass, _LOGGER, name="Renson Flux measurements",
            update_interval=timedelta(minutes=15),
        )
        self.host = host
        self.api_key = api_key

    def _fetch(self):
        values = {}
        paths = []
        response_paths = {}
        status = {}
        headers = {"X-API-Key": self.api_key, "Accept": "application/json"}
        for endpoint in _ENDPOINTS:
            try:
                url = f"https://{self.host}/api/v1/thirdparty/{endpoint}"
                response = requests.get(url, headers=headers, verify=False, timeout=5)
                if response.status_code != 200:
                    status[endpoint] = f"HTTP {response.status_code}"
                    continue
                body = response.json()
                if isinstance(body, dict):
                    for path, kind in schema_fields(body):
                        response_paths[".".join((endpoint, *path))] = kind
                payload = body.get("data") if isinstance(body, dict) else None
                if not isinstance(payload, (dict, list)):
                    status[endpoint] = "No data object"
                    continue
                status[endpoint] = "OK"
                for path, value in leaves(payload):
                    paths.append((endpoint, *path))
                    number = numeric(value)
                    if number is not None:
                        values[(endpoint, *path)] = number
            except (requests.exceptions.RequestException, ValueError, AttributeError):
                status[endpoint] = "Unavailable"
        return {"values": values, "status": status, "paths": paths, "response_paths": response_paths}

    async def _async_update_data(self):
        return await self.hass.async_add_executor_job(self._fetch)


class RensonNumericMeasurement(CoordinatorEntity, SensorEntity):
    """A numeric field with an explicit measurement name."""

    _attr_has_entity_name = False

    def __init__(self, coordinator, path, kind):
        super().__init__(coordinator)
        self.path = path
        digest = hashlib.sha256("/".join(path).encode()).hexdigest()[:16]
        self._attr_unique_id = f"renson_flux_{coordinator.host}_measurement_{digest}"
        self._attr_name = "Renson " + " ".join(path[1:])
        self._attr_native_unit_of_measurement, self._attr_device_class = _UNITS[kind]
        self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def available(self):
        return super().available and self.path in self.coordinator.data["values"]

    @property
    def native_value(self):
        return self.coordinator.data["values"].get(self.path)

    @property
    def extra_state_attributes(self):
        return {"source_path": ".".join(self.path)}


class RensonMeasurementPaths(CoordinatorEntity, SensorEntity):
    """Optional diagnostic showing numeric field paths and their values."""

    _attr_name = "Renson measurement paths"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False
    _attr_icon = "mdi:clipboard-list-outline"

    def __init__(self, coordinator):
        super().__init__(coordinator)
        self._attr_unique_id = f"renson_flux_{coordinator.host}_measurement_paths"

    @property
    def native_value(self):
        return len((self.coordinator.data or {}).get("values", {}))

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        values = data.get("values", {})
        return {
            "endpoint_status": data.get("status", {}),
            "response_paths": dict(list(data.get("response_paths", {}).items())[:250]),
            "field_paths": [".".join(path) for path in data.get("paths", [])[:200]],
            "numeric_fields": {".".join(path): value for path, value in list(values.items())[:150]},
            "fields_truncated": (len(values) > 150 or len(data.get("paths", [])) > 200
                                 or len(data.get("response_paths", {})) > 250),
        }


async def async_setup_measurements(hass, entry, async_add_entities):
    """Register optional diagnostics and discover named numeric measurements."""
    coordinator = RensonMeasurementsCoordinator(hass, entry.data["host"], entry.data["api_key"])
    async_add_entities([RensonMeasurementPaths(coordinator)])
    discovered = set()

    def add_measurements():
        if not coordinator.data:
            return
        entities = []
        for path in coordinator.data["values"]:
            if path in discovered:
                continue
            kind = measurement_kind(path[1:])
            if kind:
                discovered.add(path)
                entities.append(RensonNumericMeasurement(coordinator, path, kind))
        if entities:
            async_add_entities(entities)

    entry.async_on_unload(coordinator.async_add_listener(add_measurements))
    await coordinator.async_refresh()
