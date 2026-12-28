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
    Setting up the adding and updating of number entities
    """
    await DabPumpsEntityHelper(hass, config_entry).async_setup_entry(Platform.NUMBER, DabPumpsNumber, async_add_entities)


class DabPumpsNumber(CoordinatorEntity, NumberEntity, DabPumpsEntity):
    """
    Representation of a DAB Pumps Select Entity.
    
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

        attr_unit = self.get_unit()

        # Prepare attributes
        if self._params.weight and self._params.weight != 1 and self._params.weight != 0:
            # Convert to float
            attr_min = float(self._params.min) if self._params.min is not None else None
            attr_max = float(self._params.max) if self._params.max is not None else None
            attr_step = self._params.weight
            adjust = 1.0
        else:
            # Convert to int
            attr_min = int(self._params.min) if self._params.min is not None else None
            attr_max = int(self._params.max) if self._params.max is not None else None
            attr_step = self.get_number_step()
            adjust = 1

            # Specific handling for a duration in seconds with step of 60. Enter in minutes instead
            if attr_unit == UnitOfTime.SECONDS and attr_step == 60:
                attr_unit = UnitOfTime.MINUTES
                adjust = 60
        
        # update creation-time only attributes
        self._attr_mode = NumberMode.BOX
        self._attr_device_class = self.get_number_device_class()
        self._attr_entity_category = self.get_entity_category()
        self._attr_native_unit_of_measurement = attr_unit
        self._attr_native_min_value = attr_min / adjust if attr_min is not None else None
        self._attr_native_max_value = attr_max / adjust if attr_max is not None else None
        self._attr_native_step = attr_step / adjust if attr_step is not None else None
        self._adjust = adjust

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
            attr_val = status.value / self._adjust
        else:
            # No value available
            attr_val = None
        
        # update value if it has changed
        changed = super()._update_attributes(status, force)

        if force or self._attr_native_value != attr_val:

            self._attr_native_value = attr_val
            self._attr_icon = self.get_icon()
            changed = True
        
        return changed
    
    
    async def async_set_native_value(self, value: float) -> None:
        """
        Change the selected value
        """

        val = value * self._adjust        
        status = await self._coordinator.async_modify_data(self._device.serial, self._status_key, self.entity_id, value=val)
        if status is not None:
            self._update_attributes(status, force=True)
            self.async_write_ha_state()
