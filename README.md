# VEVOR EM6200-48L integration for Home Assistant

A Home Assistant integration for the VEVOR EM6200-48L inverter and its EYBond-style Wi-Fi dongle. It reads telemetry directly over your local network and creates native Home Assistant sensor entities completely locally, with no cloud connection required.

## Features

The integration provides sensors for:
- Inverter operating state
- PV power, voltage, and current
- Battery power, voltage, and current
- Grid power, voltage, and frequency
- Load power, apparent power, and load percentage
- Output voltage and current
- DC-DC and inverter temperatures

## Requirements

- Home Assistant and the inverter Wi-Fi dongle must be on the same local network.
- The Home Assistant host must be able to send UDP broadcasts on port `58899` and accept inbound TCP connections on port `8899`.
- If Home Assistant runs in a container or virtual machine, its network must allow LAN broadcasts and inbound connections on these ports (e.g., host networking).

## Installation (HACS / Marketplace)

Once this integration is published in the default catalog:

1. Open **HACS → Integrations** (or **Settings → Marketplace** in Home Assistant 2026.11+).
2. Search for **VEVOR EM6200-48L** and open its page.
3. Select **Download**, then restart Home Assistant.

## Manual installation (Custom Repository)

If the integration is not yet available in the default catalog, you can add this repository manually as a custom repository:

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Giorgio811&repository=ha-vevor-em6200-48l&category=integration)

Or do it manually:

1. Open **HACS** (or **Settings → Marketplace**) and open the top-right menu (**⋮**) → **Custom repositories**.
2. Add the URL `https://github.com/Giorgio811/ha-vevor-em6200-48l` and select **Integration** as the category.
3. Follow the normal installation steps above (**Download** and restart Home Assistant).

## Configuration

Choose a polling interval from 1 to 60 seconds (the default is 2 seconds). The integration broadcasts the Home Assistant server address to the dongle over UDP, listens for its TCP connection on port `8899`, and polls the inverter registers locally.

## Compatibility

This integration uses the local Modbus-over-TCP framing typical of EYBond-style Wi-Fi dongles for the VEVOR EM6200-48L (and may also work with compatible OEM units using the same register map). This is an independent project and is not affiliated with VEVOR.
