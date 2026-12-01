# VEVOR EM6200-48L integration for Home Assistant

A Home Assistant integration for the VEVOR EM6200-48L inverter and its EYBond-style Wi-Fi dongle. It reads telemetry directly over the local network and creates native Home Assistant sensor entities. No MQTT broker or MQTT integration is required.

## Features

The integration provides sensors for inverter state, PV power, voltage and current, battery power, voltage and current, grid power, voltage and frequency, load power and percentage, output voltage and current, apparent power, and DC-DC and inverter temperatures.

## Requirements

- Home Assistant and the inverter Wi-Fi dongle must be on the same local network.
- The Home Assistant host must be able to receive UDP broadcasts on port `58899` and accept inbound TCP connections on port `8899`.
- For Home Assistant running in a container or virtual machine, its network must pass LAN broadcasts and inbound connections on these ports.

## Installation with HACS

Once this integration is published in the HACS default store:

1. Open **HACS → Integrations**.
2. Search for **VEVOR EM6200-48L** and open its page.
3. Select **Download**, then restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration** and select **VEVOR EM6200-48L**.

## Manual installation

Copy the `custom_components/vevor_em6200_48l` folder into the `custom_components` directory of your Home Assistant configuration. Restart Home Assistant, then add **VEVOR EM6200-48L** from **Settings → Devices & services → Add integration**.

## Configuration

Choose a polling interval from 1 to 60 seconds; the default is 2 seconds. The integration broadcasts the Home Assistant server address to the dongle, listens for its TCP connection on port `8899`, and requests the same register range as the tested reader.

## Protocol and compatibility

The communication framing, register addresses, scaling, and sensor mapping follow the tested `sumry.py` reader. The integration identifies the device as the VEVOR EM6200-48L. This is an independent integration and is not affiliated with VEVOR.
