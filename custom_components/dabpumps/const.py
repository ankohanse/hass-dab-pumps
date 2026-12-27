"""Constants for the DAB Pumps integration."""
from datetime import datetime, timezone
import logging

from homeassistant.const import CONF_PASSWORD
from homeassistant.const import Platform

_LOGGER: logging.Logger = logging.getLogger(__package__)

# Base component constants
DOMAIN = "dabpumps"
NAME = "DAB Pumps"
ISSUE_URL = "https://github.com/ankohanse/hass-dab-pumps/issues"

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.DATETIME,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SWITCH,
    Platform.TIME,
]

HUB = "Hub"
API = "Api"
COORDINATOR = "Coordinator"

DEFAULT_USERNAME = ""
DEFAULT_PASSWORD = ""
DEFAULT_POLLING_INTERVAL = 60
DEFAULT_LANGUAGE = "auto"

CONF_INSTALL_ID = "install_id"
CONF_INSTALL_NAME = "install_name"
CONF_OPTIONS = "options"

MSG_LANGUAGE = 'language'

STORE_KEY_CACHE = "cache"
STORE_WRITE_PERIOD_CACHE = 300 # seconds

DIAGNOSTICS_REDACT = { CONF_PASSWORD, 'client_secret' }

ATTR_PRODUCT_DESCRIPTION = "Product Description"
ATTR_DESTINATION_NAME = "Destination Name"
ATTR_LAST_UPDATED = "Last Updated"
ATTR_SOURCE_NAME = "Source Name"
ATTR_UNIQUE_ID = "Internal Unique ID"
ATTR_PRODUCT_NAME = "Device Name"
ATTR_PRODUCT_VENDOR = "Vendor"
ATTR_PRODUCT_SERIAL = "Vendor Product Serial"
ATTR_PRODUCT_VERSION = "Vendor Firmware Version"
ATTR_PRODUCT_BUILD = "Vendor Product Build"
ATTR_PRODUCT_FEATURES = "Vendor Product Features"
ATTR_PRODUCT_INSTALL = "Installation Name"

# Extra attributes that are restored from the previous HA run
ATTR_STORED_CODE = "code"
ATTR_STORED_VALUE = "value"

LANGUAGE_AUTO = "auto"
LANGUAGE_AUTO_FALLBACK = "en"
LANGUAGE_MAP = {
    "auto": "Auto",
    "cs": "Czech",
    "nl": "Dutch",
    "en": "English",
    "fr": "French",
    "de": "German",
    "it": "Italian",
    "pl": "Polish",
    "ro": "Romanian",
    "ru": "Russian",
    "sk": "Slovenian",
    "es": "Spanish",
    "sf": "Swedish",
    # "": "Turkish",
    # "": "Thai"
}

LANGUAGE_TEXT_AUTO ="Auto (use system setting: {0})"
LANGUAGE_TEXT_FALLBACK ="Auto (use default: {0})"

BINARY_SENSOR_CODES_ON = ['1']
BINARY_SENSOR_CODES_OFF = ['0']
BINARY_SENSOR_CODES_ALL = BINARY_SENSOR_CODES_ON + BINARY_SENSOR_CODES_OFF
BINARY_SENSOR_VALUES_ALL = ['active', 'Active', 'disactive', 'Inactive']

SWITCH_CODES_ON = ['1']
SWITCH_CODES_OFF = ['0']
SWITCH_CODES_ALL = SWITCH_CODES_ON + SWITCH_CODES_OFF
SWITCH_VALUES_ALL = ['Enable', 'Disable']

BUTTON_CODES_ALL = ['0', '1']

TIME_KEY_PARTS_ALL = ['StartTime', 'TimeStart', 'EndTime', 'TimeEnd']

API_RETRY_ATTEMPTS = 2
API_RETRY_DELAY = 30    # seconds

COORDINATOR_RELOAD_DELAY = 1*60*60 # 1 hour in seconds
COORDINATOR_RELOAD_DELAY_MAX = 24*60*60 # 24 hours in seconds

STATUS_VALIDITY_PERIOD = 15*60 # 15 minutes in seconds

# Global helper functions
utcnow = lambda: datetime.now(timezone.utc)
utcmin = lambda: datetime.min.replace(tzinfo=timezone.utc)


