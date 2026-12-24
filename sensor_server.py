"""ANORA backend: receives phone sensor data, detects anomalies and raises alerts.

Endpoints
  POST /behavior   sensor reading from the phone (ax, ay, az, timestamp, latitude, longitude)
  POST /safe       the "I AM SAFE" button (GET also works, for MIT App Inventor)
  GET  /train      train the anomaly model on the readings collected so far
"""
import datetime
import json
import math
import os

import joblib
import pandas as pd
from flask import Flask, jsonify, request
from sklearn.ensemble import IsolationForest

from alert_engine import trigger_alert
from alert_system import (check_grace_period, in_cooldown, mark_safe,
                          record_trigger, said_safe_recently, verify_safety)
from misuse_engine import validate_alert
from ubea_engine import get_risk_level

app = Flask(__name__)

MODEL_FILE = "uba_model.pkl"
PROFILE_FILE = "user_profile.json"
ANOMALY = "ANOMALY 🚨"
NORMAL = "NORMAL ✅"
MIN_TRAIN_ROWS = 20
AUTO_TRAIN_AT = 50     # train automatically once this many readings are collected
MAX_LOG_ROWS = 5000

# Monitoring stays OFF until the user saves a profile with consent.
DEFAULT_PREFS = {"consent": False, "share_behavior": False,
                 "share_location": False, "auto_alert": False}

data_log = []          # [movement, hour] rows used for training
recent_results = []
recent_risks = []
model = None

if os.path.exists(MODEL_FILE):
    model = joblib.load(MODEL_FILE)
    print("✅ Model loaded from file")


def load_user_preferences():
    prefs = dict(DEFAULT_PREFS)
    try:
        with open(PROFILE_FILE, "r", encoding="utf-8") as f:
            prefs.update(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    return prefs


def parse_hour(timestamp):
    for fmt in ("%I:%M:%S %p", "%H:%M:%S"):
        try:
            return datetime.datetime.strptime(str(timestamp).strip(), fmt).hour
        except ValueError:
            continue
    return datetime.datetime.now().hour


def train_model():
    global model
    if len(data_log) < MIN_TRAIN_ROWS:
        return f"Not enough data ({len(data_log)}/{MIN_TRAIN_ROWS} readings)"

    df = pd.DataFrame(data_log, columns=["movement", "hour"])
    new_model = IsolationForest(contamination=0.1, random_state=42)
    new_model.fit(df)
    joblib.dump(new_model, MODEL_FILE)
    model = new_model
    print(f"✅ Model trained on {len(data_log)} readings and saved")
    return f"Model trained on {len(data_log)} readings and saved"


@app.route("/behavior", methods=["POST"])
def behavior():
    data = request.get_json(silent=True, force=True)
    if not data:
        return jsonify({"error": "No JSON data received"}), 400

    pref = load_user_preferences()
    print("\n" + "=" * 40)
    print(f"📡 SENSOR DATA AT: {data.get('timestamp')}")

    # CHECK 1: consent + behaviour monitoring
    if not (pref.get("consent") and pref.get("share_behavior")):
        print("🔒 Monitoring OFF (no consent saved in the profile).")
        return jsonify({"status": "OFFLINE", "message": "Monitoring disabled."})

    # CHECK 2: location privacy
    if not pref.get("share_location"):
        data["latitude"], data["longitude"] = 0.0, 0.0
        print("🛡️ Privacy mode: GPS masked.")

    # Validate input
    try:
        ax, ay, az = float(data["ax"]), float(data["ay"]), float(data["az"])
        lat = float(data.get("latitude") or 0)
        lon = float(data.get("longitude") or 0)
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "ax, ay, az must be numbers"}), 400
    data["latitude"], data["longitude"] = lat, lon

    hour = parse_hour(data.get("timestamp", ""))
    movement = abs(math.sqrt(ax ** 2 + ay ** 2 + az ** 2) - 9.8)
    print(f"Movement: {movement:.2f}")

    # Collect training data (this was missing before)
    data_log.append([movement, hour])
    del data_log[:-MAX_LOG_ROWS]
    if model is None and len(data_log) >= AUTO_TRAIN_AT:
        train_model()

    # ML prediction
    if model is None:
        result = "LEARNING"
    else:
        df_model = pd.DataFrame([[movement, hour]], columns=["movement", "hour"])
        result = ANOMALY if model.predict(df_model)[0] == -1 else NORMAL

    # UBEA risk
    risk = get_risk_level(movement, hour, lat, lon)
    print(f"Result: {result} | Risk: {risk}")

    # Short-term memory (last 5 readings)
    recent_results.append(result)
    recent_risks.append(str(risk))
    del recent_results[:-5]
    del recent_risks[:-5]

    anomaly_count = recent_results.count(ANOMALY)
    is_continuous = len(recent_results) >= 3 and all(r == ANOMALY for r in recent_results[-3:])
    high_risk = "HIGH" in str(risk).upper()
    validated = validate_alert(recent_results, recent_risks)   # misuse / false-alarm filter
    trigger_condition = is_continuous and high_risk and validated

    alert_msg = None

    def fire(reason):
        trigger_alert(data, movement, risk, override_note=reason,
                      notify=bool(pref.get("auto_alert")))
        record_trigger()
        print("🚨 ALERT ESCALATED!")
        return "Alert Escalated to Contacts"

    if said_safe_recently():
        # User already pressed I AM SAFE: double-check their behaviour
        if trigger_condition and not in_cooldown():
            danger, reason = verify_safety(True, anomaly_count, high_risk, is_continuous)
            if danger:
                alert_msg = fire(reason)
    else:
        grace_status = check_grace_period(trigger_condition)
        if grace_status == "TRIGGER":
            danger, reason = verify_safety(False, anomaly_count, high_risk, is_continuous)
            if danger:
                alert_msg = fire(reason)
        elif grace_status.startswith("WAITING"):
            alert_msg = grace_status
            print(f"⏳ Grace period: {alert_msg}")
        elif grace_status == "COOLDOWN":
            alert_msg = "ALERT_ALREADY_SENT"

    return jsonify({
        "movement": movement,
        "status": result,
        "risk": risk,
        "alert": alert_msg,
    })


@app.route("/safe", methods=["POST", "GET"])
def safe():
    mark_safe()
    # Clear history so anomalies must start fresh after the user's answer
    recent_results.clear()
    recent_risks.clear()
    print("🟢 User pressed I AM SAFE: countdown cancelled.")
    return jsonify({"status": "SAFE_CONFIRMED"})


@app.route("/train", methods=["GET"])
def train():
    return jsonify({"message": train_model()})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
