# Raspberry Pi Water Monitoring System

This project is a smart water monitoring system built with a Raspberry Pi.

## Project Description

The system uses four sensors to monitor water quality:

- pH sensor
- TDS sensor
- Turbidity sensor
- Temperature sensor

The Raspberry Pi reads the sensor data using a Python program and displays the results on a local website that can be accessed by entering the Raspberry Pi hostname in a web browser.

## Main Components

- Raspberry Pi
- ADS1115 analog-to-digital converter
- pH sensor
- TDS sensor
- Turbidity sensor
- Temperature sensor
- Water container/canister
- Standard water lines and fittings

## Features

- Reads live water quality data and statistics
- Displays pH, TDS, Turbidity, and Temperature
- Shows results on a local web page
- Supports sensor calibration
- Designed for a water monitoring prototype

## How It Works

1. Water enters the container from a wall water line.
2. Sensors measure the water condition.
3. Raspberry Pi reads the sensor values.
4. Python program processes the data.
5. Website displays the readings in real time.
