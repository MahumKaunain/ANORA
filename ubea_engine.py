def get_risk_level(movement, hour, latitude, longitude):

    risk_score = 0

    # 🔹 Movement risk
    if movement > 12:
        risk_score += 2
    elif movement > 9:
        risk_score += 1

    # 🔹 Time risk
    if hour >= 22 or hour <= 5:
        risk_score += 2

    # 🔹 Location risk (dummy for now)
    if latitude == 0 and longitude == 0:
        risk_score += 1  # unknown location

    # 🔹 Final decision
    if risk_score >= 4:
        return "HIGH RISK 🚨"
    elif risk_score >= 2:
        return "MEDIUM RISK ⚠️✅"
    else:
        return "HIGH RISK 🚨"