"""UBEA: User Behaviour Environment Analytics - rates risk from movement, time and location.

Demo mode: put ANORA_DEMO_MODE=1 in your .env file to treat every hour as night,
so the alert flow can be shown during a daytime demo.
"""
import os

from dotenv import load_dotenv

load_dotenv()

DEMO_MODE = os.environ.get("ANORA_DEMO_MODE", "0").strip() == "1"

HIGH = "HIGH RISK 🚨"
MEDIUM = "MEDIUM RISK ⚠️"
LOW = "LOW RISK ✅"


def get_risk_level(movement, hour, latitude, longitude):
    risk_score = 0

    # 🔹 Movement risk
    if movement > 12:
        risk_score += 2
    elif movement > 9:
        risk_score += 1

    # 🔹 Time risk (late night / early morning)
    if DEMO_MODE or hour >= 22 or hour <= 5:
        risk_score += 2

    # 🔹 Location risk (unknown location adds a little risk)
    if latitude == 0 and longitude == 0:
        risk_score += 1

    # 🔹 Final decision
    if risk_score >= 4:
        return HIGH
    if risk_score >= 2:
        return MEDIUM
    return LOW
