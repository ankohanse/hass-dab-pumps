import logging

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from pydabpumps import DabPumpsParams, DabPumpsStatus, DabPumpsStatusCode
from .const import BINARY_SENSOR_CODES_ALL, BINARY_SENSOR_VALUES_ALL
from .const import SWITCH_CODES_ALL, SWITCH_VALUES_ALL
from .const import BUTTON_CODES_ALL
from .const import TIME_KEY_PARTS_ALL
from .coordinator import DabPumpsCoordinatorFactory
from .data import ParamFlags, ParamInfo

_LOGGER = logging.getLogger(__name__)


class DabPumpsEntityHelper:
    """My custom helper to provide common functions."""
    
    def __init__(self, hass: HomeAssistant, config_entry: ConfigEntry):
        """
        Get entity helper for a config entry.
        The entry is short lived (only during init) and does not contain state data,
        therefore no need to cache it in hass.data
        """
        self._coordinator = DabPumpsCoordinatorFactory.create(hass, config_entry)
        self._entity_registry = entity_registry.async_get(hass)

        # Prepare translations of known lists
        self.BUTTON_CODES = BUTTON_CODES_ALL
        self.SWITCH_CODES = SWITCH_CODES_ALL
        self.BINARY_SENSOR_CODES = BINARY_SENSOR_CODES_ALL

        self.SWITCH_VALUES = [ self._coordinator.translate_string(v) for v in SWITCH_VALUES_ALL ]
        self.BINARY_SENSOR_VALUES = [ self._coordinator.translate_string(v) for v in BINARY_SENSOR_VALUES_ALL ]

        self.TIME_KEY_PARTS = TIME_KEY_PARTS_ALL
        
    
    async def async_setup_entry(self, target_platform, target_class, async_add_entities: AddEntitiesCallback):
        """
        Setting up the adding and updating of sensor and binary_sensor entities
        """    
        # Get data from the coordinator
        (device_map, device_config_map, device_state_map) = self._coordinator.data
        
        if not device_map or not device_config_map or not device_state_map:
            # If data returns False or is empty, log an error and return
            _LOGGER.warning(f"Failed to fetch sensor data - authentication failed or no data.")
            return
        
        _LOGGER.debug(f"Create {target_class.__name__} entities for installation '{self._coordinator.install_name}'")

        # Iterate all statuses to create sensor entities
        entities = []
        valid_unique_ids: dict[str,tuple[Platform,str]] = {}

        for device in device_map.values():
            # skip devices that are not in this installation
            if device.install_id != self._coordinator.install_id:
                continue

            config = device_config_map.get(device.config_id)
            state = device_state_map.get(device.serial)
            if config is None or state is None:
                continue

            for key, params in config.meta_params.items():
                status = state.status.get(key)

                platform_class_name = self._get_entity_platform(key, params, status)

                if platform_class_name != target_class.__name__:
                    # This status will be handled via another platform class or is completely suppressed
                    continue
                
                # Create a Sensor, Binary_Sensor, Number, Select, Switch or other entity for this status
                entity = None                
                try:
                    entity = target_class(self._coordinator, key, device, params, status)
                    entities.append(entity)
                    
                    valid_unique_ids[entity.unique_id] = (target_platform, target_class.__name__)

                except Exception as  ex:
                    _LOGGER.warning(f"Could not instantiate {target_class.__name__} entity class for {key}. Details: {ex}")

        # Remember valid unique_ids per platform so we can do an entity cleanup later
        self._coordinator.set_valid_unique_ids(valid_unique_ids)

        # Now add the entities to the entity_registry
        _LOGGER.info(f"Add {len(entities)} {target_class.__name__} entities for installation '{self._coordinator.install_name}'")
        if entities:
            async_add_entities(entities)

        
    def _get_entity_platform(self, key: str, params: DabPumpsParams, status: DabPumpsStatus) -> str:
        """
        Determine what platform an entry should be added into.
        Returns the class name that handles that platform
        """
        
        # Find the datapoint containing info about how to handle this param
        info = ParamInfo.find(params.group, key)

        if ParamFlags.HIDDEN_AS_DISABLED in info.flg and status.code in [DabPumpsStatusCode.HIDDEN]:
            status.code = DabPumpsStatusCode.DISABLED

        # Could it be a button/switch/select/number config or control entity? 
        # Needs to have all of:
        # - allowed as visible and modifyable entity in the Datapoints
        # - change rights for the user role
        if info is not None and info.vis and info.mod and self._coordinator.user_role in params.change:

            # Is it a a button?
            if params.type == 'enum':
                # With exactly 1 possible value that are of 'press' type it becomes a button
                # These usually do not have a current status code, so don't check for it
                if len(params.values or []) == 1:
                    if all(c in self.BUTTON_CODES for c,v in params.values.items()):
                        return "DabPumpsButton"

            # All options below must have an actual status code, otherwise we suppress it
            if status is None or status.code in [DabPumpsStatusCode.HIDDEN]:
                return None
                
            # Is it a a switch/select ?
            if params.type == 'enum':
                # With exactly 2 possible values that are of ON/OFF type it becomes a switch
                if len(params.values or []) == 2:
                    if all(c in self.SWITCH_CODES and v in self.SWITCH_VALUES for c,v in params.values.items()):
                        return "DabPumpsSwitch"

                # With more values or not of ON/OFF type it becomes a Select
                return "DabPumpsSelect"
                
            # Is it a numeric type?
            elif params.type == 'measure':
                # Some specific entities become a Time (i.e. SleepModeStartTime, HolidayModeLocalTimeStart, HolidayModeLocalTimeEnd)
                if params.family == 'time':
                    if any(part in key for part in self.TIME_KEY_PARTS):
                        return "DabPumpsTime"
                    else:
                        return "DabPumpsDuration"

                return "DabPumpsNumber"

            elif params.type == 'settings':
                if params.family == 'time' and params.unit == '':
                    return "DabPumpsDateTime"
                
            else:
                # Fallthrough to sensor or binary sensor below
                pass
        
        # Could it be a sensor or binary sensor entity? 
        # Needs to have all of:
        # - not fit or fall through the tests for a button/switch/select/number config or control entity
        # - allowed as visible entity in the Datapoints
        # - have a status value that does not indicate it should be hidden
        # 
        # Note: no need to check view rights for the user role; if we get inside this function then we have a status value for the entity
        if info is not None and info.vis:

            # All options below must have an actual status code, otherwise we suppress it
            if status is None or status.code in [DabPumpsStatusCode.HIDDEN]:
                return None
            
            if params.type == 'enum':
                # Suppress buttons if we only have view rights
                if len(params.values or []) == 1:
                    if all(c in self.BUTTON_CODES for c,v in params.values.items()):
                        return None
        
                # Is it a binary sensor?
                if len(params.values or []) == 2:
                    if all(c in self.BINARY_SENSOR_CODES and v in self.BINARY_SENSOR_VALUES for c,v in params.values.items()):
                        return "DabPumpsBinarySensor"
    
            # Everything else will become a regular sensor
            return "DabPumpsSensor"
        
        # Suppress all params for which we do not have view rights
        return None
    

