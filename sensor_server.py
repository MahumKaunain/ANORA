from flask import Flask, request, jsonify
import math
import pandas as pd
from sklearn.ensemble import IsolationForest
import datetime
import joblib
import os
from ubea_engine import get_risk_level
from alert_engine import trigger_alert
from misuse_engine import validate_alert
from alert_system import check_grace_period, escalate_alert
import json

app = Flask(__name__)

# 🔹 Global storage
data_log = []

recent_results = []
recent_risks = []

model = None

def load_user_preferences():
    try:
        with open("user_profile.json", "r") as f:
            return json.load(f)
    except:
        return {"share_behavior": True, "share_location": True, "auto_alert": True}
    
def train_model():
    global model

    if len(data_log) < 20:
        return "Not enough data"

    df = pd.DataFrame(data_log, columns=["movement", "hour"])

    model = IsolationForest(contamination=0.1)
    model.fit(df)

    # 💾 SAVE MODEL
    joblib.dump(model, "uba_model.pkl")

    print("✅ Model trained and saved")
    return "Model trained and saved"

model = None

if os.path.exists("uba_model.pkl"):
    model = joblib.load("uba_model.pkl")
    print("✅ Model loaded from file")
      
@app.route("/behavior", methods=["POST"])
def behavior():
    global model
    global recent_results
    global recent_risks
    
    # 1. GET DATA ONCE AT THE VERY START
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data received"}), 400

    # 2. LOAD PREFERENCES
    pref = load_user_preferences() 
    
    # 3. PRINT IMMEDIATELY (So you can see it's working!)
    print("\n" + "="*40)
    print(f"📡 SENSOR DATA AT: {data.get('timestamp')}")
    
    # CHECK 1: Behavior Monitoring Consent
    if not pref.get("share_behavior", True):
        print("🔒 Monitoring DISABLED via User Profile.")
        return jsonify({"status": "OFFLINE", "message": "Monitoring disabled."})

    # CHECK 2: Location Privacy
    if not pref.get("share_location", True):
        data["latitude"] = 0.0
        data["longitude"] = 0.0
        print("🛡️ Privacy Mode: GPS Masked.")

    # 🔹 Extract Variables
    ax, ay, az = data["ax"], data["ay"], data["az"]
    timestamp = data["timestamp"]

    # 🔹 Fix timestamp & Calculate Movement
    time_obj = datetime.datetime.strptime(timestamp, "%I:%M:%S %p")
    hour = time_obj.hour
    raw_movement = math.sqrt(ax**2 + ay**2 + az**2)
    movement = abs(raw_movement - 9.8)

    print(f"Movement: {movement:.2f}")

    # 🔹 ML Prediction
    if model is None:
        result = "LEARNING"
    else:
        df_model = pd.DataFrame([[movement, hour]], columns=["movement", "hour"])
        prediction = model.predict(df_model)
        result = "ANOMALY 🚨" if prediction[0] == -1 else "NORMAL ✅"

    # 🔹 UBEA RISK
    risk = get_risk_level(movement, hour, data["latitude"], data["longitude"])
    print(f"Result: {result} | Risk: {risk}")
    
    # 4. MEMORY MANAGEMENT
    recent_results.append(result)
    recent_risks.append(risk)
    recent_results = recent_results[-5:]
    recent_risks = recent_risks[-5:]

    # 5. PASSIVE DETECTION LOGIC
    is_continuous_danger = len(recent_results) >= 3 and all(r == "ANOMALY 🚨" for r in recent_results[-3:])
    
    # 6. TRIGGER ALERT LOGIC (Combined into one clean block)
    # Calculate Grace Status
    trigger_condition = (is_continuous_danger and "HIGH" in risk)
    grace_status = check_grace_period(trigger_condition)
    
    alert_msg = None # Rename this to avoid confusion
    
    if grace_status == "TRIGGER":
        # 1. This runs your timer logic
        alert_msg = escalate_alert(data, movement, risk) 
        
        # 2. THIS IS THE MISSING LINK! 
        # We call the function from alert_engine.py
        trigger_alert(data, movement, risk) 
        
        print("🚨 ALERT ESCALATED!")
        
    elif "WAITING" in grace_status:
        alert_msg = grace_status # This stores "WAITING_9s", etc.
        print(f"⏳ Grace Period: {alert_msg}")
    
    return jsonify({
        "movement": movement,
        "status": result,
        "risk": risk,
        "alert": alert_msg  # <--- MAKE SURE THIS IS alert_msg
    })
    
# 🔹 Train API
@app.route("/train", methods=["GET"])
def train():
    status = train_model()
    return jsonify({"message": status})

if __name__ == "__main__":
    app.run(port=5000, debug=False)