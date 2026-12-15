# misuse_engine.py

def validate_alert(recent_results, recent_risks):

    # Count anomalies
    anomaly_count = recent_results.count("ANOMALY 🚨")

    # Count high risks
    high_risk_count = sum(1 for r in recent_risks if "HIGH" in r)

    # 🔹 Decision logic
    if anomaly_count >= 3 and high_risk_count >= 2:
        return True   # REAL danger
    else:
        return False  # Possible misuse / false alarm