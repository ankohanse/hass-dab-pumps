import logging

from homeassistant.components.number import NumberEntity
from homeassistant.components.number import NumberMode
from homeassistant.components.number import ENTITY_ID_FORMAT
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.core import callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from pydabpumps import DabPumpsDevice, DabPumpsParams, DabPumpsStatus, DabPumpsStatusCode
from .coordinator import DabPumpsCoordinator
from .entity import DabPumpsEntity
from .helper import DabPumpsEntityHelper

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    """
    Setting up the adding and updating of number/duration entities
    """
    await DabPumpsEntityHelper(hass, config_entry).async_setup_entry(Platform.NUMBER, DabPumpsNumber,   async_add_entities)
    await DabPumpsEntityHelper(hass, config_entry).async_setup_entry(Platform.NUMBER, DabPumpsDuration, async_add_entities)


class DabPumpsNumber(CoordinatorEntity, NumberEntity, DabPumpsEntity):
    """
    Representation of a DAB Pumps Number Entity.
    
    Could be a configuration setting that is part of a pump like ESybox, Esybox.mini
    Or could be part of a communication module like DConnect Box/Box2
    """
    
    def __init__(self, coordinator: DabPumpsCoordinator, status_key: str, device: DabPumpsDevice, params: DabPumpsParams, status: DabPumpsStatus) -> None:
        """ 
        Initialize the sensor. 
        """

        CoordinatorEntity.__init__(self, coordinator)
        DabPumpsEntity.__init__(self, coordinator, status_key, device, params)
        
        # Sanity check
        if params.type != 'measure':
            _LOGGER.error(f"Unexpected parameter type ({params.type}) for a number entity")

        # The unique identifiers for this sensor within Home Assistant
        self.entity_id = ENTITY_ID_FORMAT.format(self._attr_unique_id) # Device.name + status_key

        # Reduce tracing during startup. Can enable for specific development debugging
        #_LOGGER.debug(f"Create entity '{self.entity_id}'")

        # Prepare attributes
        if self._params.weight and self._params.weight != 1 and self._params.weight != 0:
            # Convert to float
            attr_min = float(self._params.min) if self._params.min is not None else None
            attr_max = float(self._params.max) if self._params.max is not None else None
            attr_step = self._params.weight
        else:
            # Convert to int
            attr_min = int(self._params.min) if self._params.min is not None else None
            attr_max = int(self._params.max) if self._params.max is not None else None
            attr_step = self.get_number_step()
        
        # update creation-time only attributes
        self._attr_mode = NumberMode.BOX
        self._attr_device_class = self.get_number_device_class()
        self._attr_entity_category = self.get_entity_category()
        self._attr_native_unit_of_measurement = self.get_unit()
        self._attr_native_min_value = attr_min
        self._attr_native_max_value = attr_max
        self._attr_native_step = attr_step

        # Create all value related attributes
        self._update_attributes(status, force=True)
    
    
    @callback
    def _handle_coordinator_update(self) -> None:
        """
        Handle updated data from the coordinator.
        """

        # find the correct status corresponding to this entity
        (_, _, device_state_map) = self._coordinator.data
        
        state = device_state_map.get(self._device.serial) if device_state_map is not None else None
        status = state.status.get(self._status_key) if state is not None else None
        
        # Update any attributes
        if self._update_attributes(status):
            self.async_write_ha_state()
    
    
    def _update_attributes(self, status: DabPumpsStatus, force: bool = False) -> bool:
        """
        Set entity value, unit and icon
        """
        if status is not None and status.value is not None and status.code not in [DabPumpsStatusCode.HIDDEN, DabPumpsStatusCode.DISABLED]:
            attr_val = status.value
        else:
            # No value available
            attr_val = None
        
        # update value if it has changed
        changed = DabPumpsEntity._update_attributes(self, status, force)

        if force or self._attr_native_value != attr_val:
            changed = True
            self._attr_native_value = attr_val
                    
        return changed
    
    
    async def async_set_native_value(self, value: float) -> None:
        """
        Change the selected value
        """

        status = await self._coordinator.async_modify_data(self._device.serial, self._status_key, self.entity_id, value=value)
        if status is not None:
            self._update_attributes(status, force=True)
            self.async_write_ha_state()


class DabPumpsDuration(DabPumpsNumber):
    """
    Representation of a DAB Pumps Number Entity specifically for durations
    (PowerShowerDuration and SleepModeDuration)

    Values are automatically converted and presented as minutes instead of seconds.
    """
    
    def __init__(self, coordinator: DabPumpsCoordinator, status_key: str, device: DabPumpsDevice, params: DabPumpsParams, status: DabPumpsStatus) -> None:
        """ 
        Initialize the sensor. 
        """
        DabPumpsNumber.__init__(self, coordinator, status_key, device, params, status)

        # Override some attributes
        self._attr_native_unit_of_measurement = UnitOfTime.MINUTES
        self._attr_native_min_value = self._attr_native_min_value / 60 if self._attr_native_min_value is not None else None
        self._attr_native_max_value = self._attr_native_min_value / 60 if self._attr_native_max_value is not None else None
        self._attr_native_step = self._attr_native_step / 60 if self._attr_native_step is not None else None
    
    
    def _update_attributes(self, status: DabPumpsStatus, force: bool = False) -> bool:
        """
        Set entity value, unit and icon
        """
        if status is not None and status.value is not None and status.code not in [DabPumpsStatusCode.HIDDEN, DabPumpsStatusCode.DISABLED]:
            attr_val = status.value / 60
        else:
            # No value available
            attr_val = None
        
        # update value if it has changed
        changed = DabPumpsEntity._update_attributes(self, status, force)

        if force or self._attr_native_value != attr_val:
            changed = True
            self._attr_native_value = attr_val
            
        
        return changed
    
    
    async def async_set_native_value(self, native_value: float) -> None:
        """
        Change the selected value
        """

        value = native_value * 60
        status = await self._coordinator.async_modify_data(self._device.serial, self._status_key, self.entity_id, value=value)
        if status is not None:
            self._update_attributes(status, force=True)
            self.async_write_ha_state()
