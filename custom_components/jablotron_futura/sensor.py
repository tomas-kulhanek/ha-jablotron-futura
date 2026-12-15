from __future__ import annotations

from homeassistant.components.sensor import (
    SensorEntity,
    SensorDeviceClass,
    SensorStateClass,
)
from homeassistant.const import (
    UnitOfTemperature,
    PERCENTAGE,
    UnitOfPower,
    UnitOfVolumeFlowRate,
    UnitOfElectricPotential,
)

try:
    from homeassistant.const import UnitOfRatio

    PARTS_PER_MILLION = UnitOfRatio.PARTS_PER_MILLION
except ImportError:  # Home Assistant older than UnitOfRatio
    from homeassistant.const import CONCENTRATION_PARTS_PER_MILLION as PARTS_PER_MILLION

from .entity import FuturaEntity
from .coordinator import FuturaCoordinator
from homeassistant.exceptions import ConfigEntryNotReady


class FuturaSimpleSensor(FuturaEntity, SensorEntity):
    def __init__(
        self,
        coordinator: FuturaCoordinator,
        key: str,
        name: str,
        unit: str | None = None,
        device_class=None,
        icon: str | None = None,
        state_class=None,
        avail_key: str | None = None,
    ):
        super().__init__(coordinator, name, key)
        self.key = key
        self.avail_key = avail_key
        if unit is not None:
            self._attr_native_unit_of_measurement = unit
        if device_class is not None:
            self._attr_device_class = device_class
        if icon is not None:
            self._attr_icon = icon
        if state_class is not None:
            self._attr_state_class = state_class

    @property
    def native_value(self):
        return self.coordinator.data.get(self.key)

    @property
    def available(self) -> bool:
        if self.avail_key is None:
            return True
        return bool(self.coordinator.data.get(self.avail_key, False))


async def async_setup_entry(hass, entry, async_add_entities):
    coord: FuturaCoordinator = hass.data["jablotron_futura"][entry.entry_id]

    # We need coordinator data before creating "dynamic" entities (like ALFA sensors).
    # This allows us to skip creating ALFA entities when alfa_count == 0.
    # If the first refresh fails, raise ConfigEntryNotReady so HA retries setup later.
    try:
        await coord.async_config_entry_first_refresh()
    except Exception as e:
        raise ConfigEntryNotReady(f"Initial refresh failed: {e}") from e

    ents = []

    # Temperatures
    ents.append(FuturaSimpleSensor(coord, "temp_outdoor", "Teplota venku", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE))
    ents.append(FuturaSimpleSensor(coord, "temp_supply",  "Teplota do domu", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE))
    ents.append(FuturaSimpleSensor(coord, "temp_extract", "Teplota z domu", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE))
    ents.append(FuturaSimpleSensor(coord, "temp_exhaust", "Teplota odtah", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE))
    ents.append(FuturaSimpleSensor(coord, "temp_outdoor_ntc", "Teplota NTC venku", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE))

    # Humidity
    for k, n in (("humi_outdoor","Vlhkost venku"),("humi_supply","Vlhkost do domu"),("humi_extract","Vlhkost z domu"),("humi_exhaust","Vlhkost odtah")):
        ents.append(FuturaSimpleSensor(coord, k, n, PERCENTAGE, SensorDeviceClass.HUMIDITY))

    # mk UI
    ents.append(FuturaSimpleSensor(coord, "mk_ui_count", "UI ovladace – počet"))
    mk_ui_count = int(coord.data.get("mk_ui_count", 0) or 0)
    if mk_ui_count > 0:
        for i in range(1, 4):
            avail = f"mk_ui_{i}_available"
            if not bool(coord.data.get(avail, False)):
                continue
            prefix = f"UI ovladac {i}"
            ents.append(FuturaSimpleSensor(coord, f"mk_ui_mb_address_{i}", f"{prefix} – adresa", avail_key=avail))
            ents.append(FuturaSimpleSensor(coord, f"mk_ui_options_{i}", f"{prefix} – nastavení", avail_key=avail))
            ents.append(FuturaSimpleSensor(coord, f"mk_ui_temp_{i}", f"{prefix} – teplota", UnitOfTemperature.CELSIUS,
                                           SensorDeviceClass.TEMPERATURE, avail_key=avail))
            ents.append(FuturaSimpleSensor(coord, f"mk_ui_humi_{i}", f"{prefix} – vlhkost", PERCENTAGE,
                                           SensorDeviceClass.HUMIDITY, avail_key=avail))
            ents.append(FuturaSimpleSensor(coord, f"mk_ui_co2_{i}", f"{prefix} – CO₂", PARTS_PER_MILLION,
                                           avail_key=avail))

    # mk sensors
    ents.append(FuturaSimpleSensor(coord, "mk_sens_count", "Senzory – počet"))
    mk_sens_count = int(coord.data.get("mk_sens_count", 0) or 0)
    if mk_sens_count > 0:
        for i in range(1, 8):
            avail = f"mk_sens_{i}_available"
            if not bool(coord.data.get(avail, False)):
                continue
            prefix = f"Senzor {i}"
            ents.append(FuturaSimpleSensor(coord, f"mk_sens_mb_address_{i}", f"{prefix} – adresa", avail_key=avail))
            ents.append(FuturaSimpleSensor(coord, f"mk_sens_options_{i}", f"{prefix} – nastavení", avail_key=avail))
            ents.append(FuturaSimpleSensor(coord, f"mk_sens_temp_{i}", f"{prefix} – teplota", UnitOfTemperature.CELSIUS,
                                           SensorDeviceClass.TEMPERATURE, avail_key=avail))
            ents.append(FuturaSimpleSensor(coord, f"mk_sens_humi_{i}", f"{prefix} – vlhkost", PERCENTAGE,
                                           SensorDeviceClass.HUMIDITY, avail_key=avail))
            ents.append(FuturaSimpleSensor(coord, f"mk_sens_co2_{i}", f"{prefix} – CO₂", PARTS_PER_MILLION,
                                           avail_key=avail))

    # ALFA controllers
    ents.append(FuturaSimpleSensor(coord, "alfa_count", "ALFA – počet"))
    # for i in range(1, 9):
    #     prefix = f"ALFA {i}"
    #     avail = f"alfa_{i}_available"
    #     ents.append(FuturaSimpleSensor(coord, f"alfa_mb_address_{i}", f"{prefix} – adresa", avail_key=avail))
    #     ents.append(FuturaSimpleSensor(coord, f"alfa_options_{i}", f"{prefix} – nastavení", avail_key=avail))
    #     ents.append(FuturaSimpleSensor(coord, f"alfa_temp_{i}", f"{prefix} – teplota", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, avail_key=avail))
    #     ents.append(FuturaSimpleSensor(coord, f"alfa_ntc_temp_{i}", f"{prefix} – teplota NTC", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE, avail_key=avail))
    #     ents.append(FuturaSimpleSensor(coord, f"alfa_humi_{i}", f"{prefix} – vlhkost", PERCENTAGE, SensorDeviceClass.HUMIDITY, avail_key=avail))
    #     ents.append(FuturaSimpleSensor(coord, f"alfa_co2_{i}", f"{prefix} – CO₂", PARTS_PER_MILLION, avail_key=avail))

    alfa_count = int(coord.data.get("alfa_count", 0) or 0)
    if alfa_count > 0:
        # Create ALFA entities only for modules that are actually present/available.
        # This keeps the entity registry clean (no useless entities when nothing is connected).
        for i in range(1, 9):
            avail = f"alfa_{i}_available"
            if not bool(coord.data.get(avail, False)):
                continue
            prefix = f"ALFA {i}"
            ents.append(FuturaSimpleSensor(coord, f"alfa_mb_address_{i}", f"{prefix} – adresa", avail_key=avail))
            ents.append(FuturaSimpleSensor(coord, f"alfa_options_{i}", f"{prefix} – nastavení", avail_key=avail))
            ents.append(FuturaSimpleSensor(coord, f"alfa_temp_{i}", f"{prefix} – teplota", UnitOfTemperature.CELSIUS,SensorDeviceClass.TEMPERATURE, avail_key=avail))
            ents.append(FuturaSimpleSensor(coord, f"alfa_ntc_temp_{i}", f"{prefix} – teplota NTC", UnitOfTemperature.CELSIUS,SensorDeviceClass.TEMPERATURE, avail_key=avail))
            ents.append(FuturaSimpleSensor(coord, f"alfa_humi_{i}", f"{prefix} – vlhkost", PERCENTAGE, SensorDeviceClass.HUMIDITY,avail_key=avail))
            ents.append(FuturaSimpleSensor(coord, f"alfa_co2_{i}", f"{prefix} – CO₂", PARTS_PER_MILLION, avail_key=avail))

    # Performance
    ents.append(FuturaSimpleSensor(coord, "filter_wear", "Zanesení filtrů", PERCENTAGE))
    ents.append(FuturaSimpleSensor(coord, "power", "Příkon", UnitOfPower.WATT))
    ents.append(FuturaSimpleSensor(coord, "heat_recovering", "Zpětně získávané teplo", UnitOfPower.WATT))
    ents.append(FuturaSimpleSensor(coord, "heating_power", "Výkon topení dohřevu", UnitOfPower.WATT))
    ents.append(FuturaSimpleSensor(coord, "air_flow", "Vzduchové množství", UnitOfVolumeFlowRate.CUBIC_METERS_PER_HOUR))
    ents.append(FuturaSimpleSensor(coord, "fan_power_supply",  "Výkon ventilátoru přívod", PERCENTAGE, state_class=SensorStateClass.MEASUREMENT))
    ents.append(FuturaSimpleSensor(coord, "fan_power_exhaust", "Výkon ventilátoru odtah", PERCENTAGE, state_class=SensorStateClass.MEASUREMENT))
    ents.append(FuturaSimpleSensor(coord, "fan_rpm_supply",    "Otáčky ventilátoru přívod", "rpm", state_class=SensorStateClass.MEASUREMENT))
    ents.append(FuturaSimpleSensor(coord, "fan_rpm_exhaust", "Otáčky ventilátoru odtah", "rpm", state_class=SensorStateClass.MEASUREMENT))
    ents.append(FuturaSimpleSensor(coord, "rtc_batt_voltage", "Napětí baterie RTC", UnitOfElectricPotential.MILLIVOLT, SensorDeviceClass.VOLTAGE))

    # Config / helpers
    ents.append(FuturaSimpleSensor(coord, "mode_raw", "Režim (raw)"))
    ents.append(FuturaSimpleSensor(coord, "mode_text", "Režim větrání (text)"))
    ents.append(FuturaSimpleSensor(coord, "temp_set_raw", "Požadovaná teplota (raw)", UnitOfTemperature.CELSIUS, SensorDeviceClass.TEMPERATURE))
    ents.append(FuturaSimpleSensor(coord, "humi_set_raw", "Požadovaná vlhkost (raw)", PERCENTAGE, SensorDeviceClass.HUMIDITY))

    # Times
    ents.append(FuturaSimpleSensor(coord, "boost_remaining_s", "Boost – zbývá (s)"))
    ents.append(FuturaSimpleSensor(coord, "boost_remaining_min", "Boost – zbývá (min)"))
    ents.append(FuturaSimpleSensor(coord, "circulation_remaining_s", "Cirkulace – zbývá (s)"))
    ents.append(FuturaSimpleSensor(coord, "circulation_remaining_min", "Cirkulace – zbývá (min)"))
    ents.append(FuturaSimpleSensor(coord, "night_remaining_s", "Noc – zbývá (s)"))
    ents.append(FuturaSimpleSensor(coord, "night_remaining_h", "Noc – zbývá (h)"))
    ents.append(FuturaSimpleSensor(coord, "party_remaining_s", "Party – zbývá (s)"))
    ents.append(FuturaSimpleSensor(coord, "party_remaining_h", "Party – zbývá (h)"))
    ents.append(FuturaSimpleSensor(coord, "overpressure_remaining_s", "Přetlak – zbývá (s)"))
    ents.append(FuturaSimpleSensor(coord, "away_begin_ts", "Dovolená – začátek (unix)"))
    ents.append(FuturaSimpleSensor(coord, "away_end_ts", "Dovolená – konec (unix)"))
    ents.append(FuturaSimpleSensor(coord, "away_begin_text", "Dovolená – začátek"))
    ents.append(FuturaSimpleSensor(coord, "away_end_text", "Dovolená – konec"))

    async_add_entities(ents, True)
