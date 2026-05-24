from flask import Flask, jsonify
import time

import board
import busio

import adafruit_ads1x15.ads1115 as ADS
from adafruit_ads1x15.analog_in import AnalogIn

from w1thermsensor import W1ThermSensor


app = Flask(__name__)

# -----------------------------
# DS18B20 Temperature Sensor
# -----------------------------
temp_sensor = W1ThermSensor()

# -----------------------------
# ADS1115 Setup
# -----------------------------
i2c = busio.I2C(board.SCL, board.SDA)
ads = ADS.ADS1115(i2c)

# Optional gain setting
# GAIN = 1 works for 0–4.096V range, but do not exceed ADS1115 supply voltage.
ads.gain = 1

# pH sensor P0 connected to ADS1115 A0
ph_channel = AnalogIn(ads, ADS.P0)
turbidty_channel = AnalogIn(ads, ADS.P1)
tds_channel = AnalogIn(ads, ADS.P2)

# -----------------------------
# pH Calibration Values
# -----------------------------
# These are starter values only.
# You should calibrate using pH 4.00, 7.00, and 10.00 solutions.
PH_7_VOLTAGE = 2.50
PH_SLOPE = -5.70


def read_temperature():
    try:
        temperature_c = temp_sensor.get_temperature()
        return round(temperature_c, 2)
    except Exception as e:
        print("Temperature sensor error:", e)
        return None


def read_ph():
    try:
        voltage = ph_channel.voltage

        # Approximate pH conversion
        ph_value = 7 + ((voltage - PH_7_VOLTAGE) * PH_SLOPE)

        return round(ph_value, 2), round(voltage, 3)

    except Exception as e:
        print("pH sensor error:", e)
        return None, None
def read_turbidity():
    try:
        voltage = turbidity_channel.voltage

        # Approximate DFRobot-style turbidity conversion.
        # This estimates NTU from voltage.
        # You should calibrate this with your own clear/cloudy samples.
        ntu = -1120.4 * voltage**2 + 5742.3 * voltage - 4352.9

        # Prevent negative values
        if ntu < 0:
            ntu = 0

        return round(ntu, 1)

    except Exception as e:
        print("Turbidity sensor error:", e)
        return None


def read_tds():
    try:
        voltage = tds_channel.voltage
        temperature = read_temperature()

        # If temperature sensor fails, use 25C as default
        if temperature is None:
            temperature = 25.0

        # Temperature compensation
        compensation_coefficient = 1.0 + 0.02 * (temperature - 25.0)
        compensated_voltage = voltage / compensation_coefficient

        # Common Gravity TDS-style formula
        tds = (
            133.42 * compensated_voltage**3
            - 255.86 * compensated_voltage**2
            + 857.39 * compensated_voltage
        ) * 0.5

        if tds < 0:
            tds = 0

        return round(tds, 1)

    except Exception as e:
        print("TDS sensor error:", e)
        return None


@app.route("/")
def home():
    temperature = read_temperature()
    ph, ph_voltage = read_ph()
    turbidity = read_turbidity()
    tds = read_tds()

    # -----------------------------
    # Temperature status
    # -----------------------------
    if temperature is None:
        temp_status = "Sensor Error"
        temp_class = "danger"
        temp_note = "Temperature sensor is not detected."
    elif temperature < 5:
        temp_status = "Very Cold"
        temp_class = "warning"
        temp_note = "Water temperature is very low."
    elif temperature <= 30:
        temp_status = "Normal"
        temp_class = "good"
        temp_note = "Temperature is within a normal household range."
    else:
        temp_status = "Warm"
        temp_class = "warning"
        temp_note = "Water temperature is higher than typical cold tap water."

    # -----------------------------
    # pH status
    # -----------------------------
    if ph is None:
        ph_status = "Sensor Error"
        ph_class = "danger"
        ph_note = "pH sensor is not detected or not returning data."
    elif ph < 6.5:
        ph_status = "Acidic"
        ph_class = "danger"
        ph_note = "Water is below the typical drinking-water pH range."
    elif ph <= 8.5:
        ph_status = "Normal"
        ph_class = "good"
        ph_note = "pH is within the typical drinking-water range."
    else:
        ph_status = "Alkaline"
        ph_class = "warning"
        ph_note = "Water is above the typical drinking-water pH range."

    # -----------------------------
    # Turbidity status
    # -----------------------------
    if turbidity is None:
        turbidity_status = "Sensor Error"
        turbidity_class = "danger"
        turbidity_note = "Turbidity sensor is not detected or not returning data."
    elif turbidity <= 5:
        turbidity_status = "Clear"
        turbidity_class = "good"
        turbidity_note = "Water appears clear based on the turbidity sensor reading."
    elif turbidity <= 50:
        turbidity_status = "Slightly Cloudy"
        turbidity_class = "warning"
        turbidity_note = "Water has some suspended particles or cloudiness."
    else:
        turbidity_status = "Cloudy"
        turbidity_class = "danger"
        turbidity_note = "Water appears highly turbid and may require filtration."

    # -----------------------------
    # TDS status
    # -----------------------------
    if tds is None:
        tds_status = "Sensor Error"
        tds_class = "danger"
        tds_note = "TDS sensor is not detected or not returning data."
    elif tds <= 50:
        tds_status = "Very Low"
        tds_class = "good"
        tds_note = "Very low dissolved solids. This is common for RO or distilled water."
    elif tds <= 300:
        tds_status = "Normal"
        tds_class = "good"
        tds_note = "TDS is within a common range for household drinking water."
    elif tds <= 600:
        tds_status = "Elevated"
        tds_class = "warning"
        tds_note = "Dissolved solids are elevated. This may indicate hard water or minerals."
    else:
        tds_status = "High"
        tds_class = "danger"
        tds_note = "TDS is high and water may need treatment such as reverse osmosis."

    # -----------------------------
    # Overall status
    # -----------------------------
    status_classes = [temp_class, ph_class, turbidity_class, tds_class]

    if "danger" in status_classes:
        overall_status = "Attention Needed"
        overall_class = "danger"
    elif "warning" in status_classes:
        overall_status = "Check Conditions"
        overall_class = "warning"
    else:
        overall_status = "System Normal"
        overall_class = "good"

    html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>Water Quality Monitor</title>
    <meta http-equiv="refresh" content="5">

    <style>
        * {{
            box-sizing: border-box;
        }}

        body {{
            margin: 0;
            font-family: Arial, Helvetica, sans-serif;
            background: linear-gradient(135deg, #e6f7ff, #f7fbff);
            color: #1f2d3d;
        }}

        .page {{
            max-width: 1250px;
            margin: 0 auto;
            padding: 35px;
        }}

        .header {{
            background: linear-gradient(135deg, #075985, #0ea5e9);
            color: white;
            padding: 35px;
            border-radius: 24px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.18);
            margin-bottom: 30px;
        }}

        .header-top {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 20px;
        }}

        .title {{
            font-size: 44px;
            font-weight: bold;
            margin: 0;
        }}

        .subtitle {{
            font-size: 18px;
            margin-top: 10px;
            opacity: 0.9;
        }}

        .overall {{
            background: rgba(255,255,255,0.18);
            padding: 18px 24px;
            border-radius: 18px;
            text-align: center;
            min-width: 230px;
        }}

        .overall-label {{
            font-size: 14px;
            opacity: 0.9;
        }}

        .overall-value {{
            font-size: 24px;
            font-weight: bold;
            margin-top: 6px;
        }}

        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
            gap: 24px;
            margin-bottom: 30px;
        }}

        .card {{
            background: white;
            border-radius: 22px;
            padding: 26px;
            box-shadow: 0 8px 25px rgba(0,0,0,0.10);
            border: 1px solid #edf2f7;
        }}

        .card-header {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 18px;
        }}

        .sensor-name {{
            font-size: 20px;
            font-weight: bold;
            color: #0f4c75;
        }}

        .icon {{
            font-size: 34px;
        }}

        .reading {{
            font-size: 42px;
            font-weight: bold;
            margin: 12px 0;
            color: #111827;
        }}

        .unit {{
            font-size: 20px;
            color: #6b7280;
        }}

        .badge {{
            display: inline-block;
            padding: 8px 14px;
            border-radius: 999px;
            font-size: 14px;
            font-weight: bold;
            margin-top: 10px;
        }}

        .good {{
            background: #dcfce7;
            color: #166534;
        }}

        .warning {{
            background: #fef3c7;
            color: #92400e;
        }}

        .danger {{
            background: #fee2e2;
            color: #991b1b;
        }}

        .note {{
            margin-top: 16px;
            font-size: 15px;
            color: #4b5563;
            line-height: 1.5;
        }}

        .section {{
            background: white;
            padding: 28px;
            border-radius: 22px;
            box-shadow: 0 8px 25px rgba(0,0,0,0.08);
            margin-bottom: 28px;
        }}

        .section h2 {{
            margin-top: 0;
            color: #0f4c75;
            font-size: 26px;
        }}

        .data-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }}

        .data-table th,
        .data-table td {{
            text-align: left;
            padding: 14px;
            border-bottom: 1px solid #e5e7eb;
        }}

        .data-table th {{
            background: #f1f8fc;
            color: #0f4c75;
        }}

        .info-list {{
            line-height: 1.8;
            color: #374151;
        }}

        .footer {{
            text-align: center;
            color: #6b7280;
            font-size: 14px;
            margin-top: 30px;
        }}

        .refresh {{
            font-weight: bold;
            color: #0f4c75;
        }}

        @media (max-width: 700px) {{
            .title {{
                font-size: 32px;
            }}

            .reading {{
                font-size: 34px;
            }}

            .page {{
                padding: 18px;
            }}
        }}
    </style>
</head>

<body>
    <div class="page">

        <div class="header">
            <div class="header-top">
                <div>
                    <h1 class="title">Water Quality Monitor</h1>
                    <div class="subtitle">
                        Raspberry Pi smart household water monitoring dashboard
                    </div>
                </div>

                <div class="overall">
                    <div class="overall-label">Overall System Status</div>
                    <div class="overall-value">{overall_status}</div>
                    <div class="badge {overall_class}">{overall_status}</div>
                </div>
            </div>
        </div>

        <div class="grid">

            <div class="card">
                <div class="card-header">
                    <div class="sensor-name">Temperature</div>
                    <div class="icon">🌡️</div>
                </div>

                <div class="reading">
                    {temperature} <span class="unit">°C</span>
                </div>

                <div class="badge {temp_class}">{temp_status}</div>

                <div class="note">
                    {temp_note}
                </div>
            </div>

            <div class="card">
                <div class="card-header">
                    <div class="sensor-name">pH Level</div>
                    <div class="icon">🧪</div>
                </div>

                <div class="reading">
                    {ph}
                </div>

                <div class="badge {ph_class}">{ph_status}</div>

                <div class="note">
                    {ph_note}
                </div>
            </div>

            <div class="card">
                <div class="card-header">
                    <div class="sensor-name">Turbidity</div>
                    <div class="icon">🌫️</div>
                </div>

                <div class="reading">
                    {turbidity} <span class="unit">NTU</span>
                </div>

                <div class="badge {turbidity_class}">{turbidity_status}</div>

                <div class="note">
                    {turbidity_note}
                </div>
            </div>

            <div class="card">
                <div class="card-header">
                    <div class="sensor-name">TDS</div>
                    <div class="icon">💧</div>
                </div>

                <div class="reading">
                    {tds} <span class="unit">ppm</span>
                </div>

                <div class="badge {tds_class}">{tds_status}</div>

                <div class="note">
                    {tds_note}
                </div>
            </div>

        </div>

        <div class="section">
            <h2>Current Sensor Data</h2>

            <table class="data-table">
                <tr>
                    <th>Measurement</th>
                    <th>Value</th>
                    <th>Status</th>
                    <th>Sensor / Source</th>
                </tr>

                <tr>
                    <td>Temperature</td>
                    <td>{temperature} °C</td>
                    <td><span class="badge {temp_class}">{temp_status}</span></td>
                    <td>DS18B20 waterproof temperature probe</td>
                </tr>

                <tr>
                    <td>pH</td>
                    <td>{ph}</td>
                    <td><span class="badge {ph_class}">{ph_status}</span></td>
                    <td>Analog pH sensor through ADS1115 A0</td>
                </tr>

                <tr>
                    <td>Turbidity</td>
                    <td>{turbidity} NTU</td>
                    <td><span class="badge {turbidity_class}">{turbidity_status}</span></td>
                    <td>Gravity analog turbidity sensor through ADS1115 A1</td>
                </tr>

                <tr>
                    <td>TDS</td>
                    <td>{tds} ppm</td>
                    <td><span class="badge {tds_class}">{tds_status}</span></td>
                    <td>Analog TDS sensor through ADS1115 A2</td>
                </tr>
            </table>
        </div>

        <div class="section">
            <h2>Water Quality Interpretation</h2>

            <div class="info-list">
                <p><strong>pH:</strong> Indicates whether water is acidic, neutral, or alkaline. A typical drinking-water target range is often around 6.5 to 8.5.</p>

                <p><strong>Turbidity:</strong> Indicates how cloudy the water is due to suspended particles. Lower NTU means clearer water.</p>

                <p><strong>TDS:</strong> Total Dissolved Solids estimates the amount of dissolved minerals, salts, and ions in the water. It is displayed in ppm.</p>

                <p><strong>Temperature:</strong> Helps characterize water conditions and improves interpretation of other readings, especially TDS.</p>

                <p><strong>Important:</strong> pH, turbidity, and TDS values should be calibrated before being treated as accurate scientific measurements.</p>
            </div>
        </div>

        <div class="section">
            <h2>System Architecture</h2>

            <table class="data-table">
                <tr>
                    <th>Component</th>
                    <th>Purpose</th>
                    <th>Connection</th>
                </tr>

                <tr>
                    <td>Raspberry Pi 4</td>
                    <td>Main controller and web dashboard host</td>
                    <td>Runs Python Flask application</td>
                </tr>

                <tr>
                    <td>ADS1115</td>
                    <td>Converts analog sensor signals to digital readings</td>
                    <td>I2C: SDA GPIO2, SCL GPIO3</td>
                </tr>

                <tr>
                    <td>pH Sensor</td>
                    <td>Measures acidity / alkalinity</td>
                    <td>Analog output to ADS1115 A0</td>
                </tr>

                <tr>
                    <td>Turbidity Sensor</td>
                    <td>Measures water cloudiness / suspended particles</td>
                    <td>Analog output to ADS1115 A1</td>
                </tr>

                <tr>
                    <td>TDS Sensor</td>
                    <td>Measures dissolved solids</td>
                    <td>Analog output to ADS1115 A2</td>
                </tr>

                <tr>
                    <td>DS18B20</td>
                    <td>Measures water temperature</td>
                    <td>1-Wire data on GPIO4</td>
                </tr>
            </table>
        </div>

        <div class="footer">
            <span class="refresh">Auto-refresh:</span> page updates every 5 seconds.
            <br>
            Water Purification University Project | Raspberry Pi Monitoring System
        </div>

    </div>
</body>
</html>
"""

    return html


@app.route("/data")
def data():
    temperature = read_temperature()
    ph, voltage = read_ph()

    return jsonify({
        "temperature_c": temperature,
        "ph": ph,
        "ph_voltage": voltage,
        "timestamp": time.time()
    })


if __name__ == "__main__":
    print("Starting Water Quality Monitor...")
    print("Open this page from another device: http://RASPBERRY_PI_IP:5000")
    app.run(host="0.0.0.0", port=5000)
