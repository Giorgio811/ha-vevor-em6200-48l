from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "vevor_em6200_48l"
PLATFORMS = [Platform.SENSOR]
CONF_POLL_INTERVAL = "poll_interval"
DEFAULT_POLL_INTERVAL = 2
TCP_PORT = 8899
UDP_PORT = 58899
