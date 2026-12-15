import time
import json

# Internal state to track if we are currently in a countdown
alert_state = {
    "pending": False,
    "start_time": None
}

GRACE_PERIOD = 10  # Seconds the user has to press "I AM SAFE"

def check_grace_period(is_anomaly):
    global alert_state

    if is_anomaly:
        if not alert_state["pending"]:
            # Start the clock
            alert_state["pending"] = True
            alert_state["start_time"] = time.time()
            return "PENDING"
        
        # Calculate elapsed time
        elapsed = time.time() - alert_state["start_time"]
        if elapsed < GRACE_PERIOD:
            remaining = int(GRACE_PERIOD - elapsed)
            return f"WAITING_{remaining}s"
        else:
            alert_state["pending"] = False
            return "TRIGGER"
    else:
        # ONLY reset if the user is safe for a while, 
        # but for now, let's just clear it if no anomaly is present
        alert_state["pending"] = False
        return "SAFE"

def escalate_alert(data, movement, risk):
    """Logs the alert and prepares it for the dashboard/email"""
    try:
        with open("user_profile.json", "r") as f:
            profile = json.load(f)
        
        contacts = [profile.get("contact1"), profile.get("contact2")]
        
        # Log to file for the Streamlit Dashboard
        log_entry = {
            "time": data.get("timestamp"),
            "movement": round(movement, 2),
            "risk": risk,
            "contacts_notified": contacts,
            "location": {"lat": data.get("latitude"), "lon": data.get("longitude")}
        }
        
        with open("alerts_log.txt", "a") as f:
            f.write(str(log_entry) + "\n")
            
        return "Alert Escalated to Contacts"
    except Exception as e:
        return f"Escalation Error: {e}"
    
    
def verify_safety(user_response, anomaly_count, risk_score, continuous_anomalies):
    """
    ANORA Multi-Layer Verification Logic
    """
    confirmed_danger = False
    override_reason = ""

    # LAYER 1 & 4: Continuous Behavior Check
    # If anomalies continue AFTER they said "OK", we override.
    if user_response == "OK" and continuous_anomalies:
        confirmed_danger = True
        override_reason = "Behavioral Override: Anomalies detected post-response."

    # LAYER 2: Location Risk
    # Even if they say "OK", if they are in a high-risk zone and suspicious...
    elif user_response == "OK" and risk_score > 3:
        confirmed_danger = True
        override_reason = "Environmental Override: High-risk zone detected."

    # LAYER 3: The "Suspicious" State
    elif anomaly_count >= 3 and user_response != "OK":
        confirmed_danger = True
        override_reason = "Confirmed Anomaly: No safety response received."

    return confirmed_danger, override_reason