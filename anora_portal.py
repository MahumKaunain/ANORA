import ast
import datetime
import json
import os

import pandas as pd
import streamlit as st
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="ANORA Command Center", layout="wide")

PROFILE_FILE = "user_profile.json"
LOG_FILE = "alerts_log.txt"


# --- HELPERS ---
def safe_text(text):
    """Removes non-ASCII characters (like emojis) for plain-text display."""
    return "".join(ch for ch in str(text) if ord(ch) < 128).strip()


def load_profile():
    try:
        with open(PROFILE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_profile(data):
    with open(PROFILE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def read_alerts():
    """Reads alerts_log.txt. Handles JSON lines and older Python-dict lines."""
    alerts = []
    if not os.path.exists(LOG_FILE):
        return alerts
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                alerts.append(json.loads(line))
                continue
            except json.JSONDecodeError:
                pass
            try:
                item = ast.literal_eval(line)
                if isinstance(item, dict):
                    alerts.append(item)
            except (ValueError, SyntaxError):
                pass
    return alerts


def coords(alert):
    loc = alert.get("location") or {}
    try:
        return float(loc.get("lat") or 0), float(loc.get("lon") or 0)
    except (TypeError, ValueError):
        return 0.0, 0.0


# --- LAYOUT ---
st.title("🛡️ ANORA: Intelligent Safety Suite")
page = st.sidebar.radio("Page", ["👤 Profile & Settings", "📊 Live Dashboard"])

# --- PAGE 1: PROFILE ---
if page == "👤 Profile & Settings":
    st.header("Setup Your Safety Profile")
    profile = load_profile()

    with st.form("profile_form"):
        col_a, col_b = st.columns(2)
        with col_a:
            name = st.text_input("User Name", value=profile.get("name", ""))
            contact1 = st.text_input("Emergency Contact 1 (Pushbullet email)",
                                     value=profile.get("contact1", ""))
        with col_b:
            contact2 = st.text_input("Emergency Contact 2 (Pushbullet email)",
                                     value=profile.get("contact2", ""))

        st.subheader("🔒 Consent & Privacy")
        consent = st.checkbox("I consent to behaviour-based safety monitoring",
                              value=profile.get("consent", False))
        share_behavior = st.toggle("Enable AI Behaviour Monitoring",
                                   value=profile.get("share_behavior", False))
        share_location = st.toggle("Allow Location Sharing",
                                   value=profile.get("share_location", False))
        auto_alert = st.toggle("Enable Automatic Escalation",
                               value=profile.get("auto_alert", False))

        submitted = st.form_submit_button("💾 Save Configuration")

    if submitted:
        profile.update({
            "name": name.strip(),
            "contact1": contact1.strip(),
            "contact2": contact2.strip(),
            "consent": consent,
            "share_behavior": share_behavior and consent,
            "share_location": share_location and consent,
            "auto_alert": auto_alert and consent,
        })
        save_profile(profile)
        if consent:
            st.success("Configuration saved ✅")
        else:
            st.warning("Saved, but monitoring stays OFF until you tick the consent box.")

# --- PAGE 2: DASHBOARD ---
else:
    if st.sidebar.toggle("Live refresh (every 5 s)", value=True):
        st_autorefresh(interval=5000, key="dashrefresh")

    st.header("Real-Time System Feed")
    alerts = read_alerts()
    today = datetime.date.today().isoformat()

    m1, m2, m3 = st.columns(3)
    m1.metric("Total Alerts", len(alerts))
    m2.metric("Alerts Today", sum(1 for a in alerts if str(a.get("time", "")).startswith(today)))
    m3.metric("Latest Risk", safe_text(alerts[-1].get("risk", "SAFE")) if alerts else "SAFE")

    if not alerts:
        st.info("No anomalies detected. System is standing by...")
    else:
        st.subheader("📍 Last Incident Location")
        lat, lon = coords(alerts[-1])
        if lat == 0 and lon == 0:
            st.warning("⚠️ Location was not shared for the last alert.")
        else:
            st.map(pd.DataFrame({"lat": [lat], "lon": [lon]}), zoom=14)

        st.subheader("⚠️ Recent Activity Log")
        for alert in reversed(alerts[-10:]):
            with st.expander(f"Incident at {alert.get('time', '?')}"):
                st.write(f"**Risk:** {safe_text(alert.get('risk', ''))} | "
                         f"**Movement:** {alert.get('movement', '?')}")
                if alert.get("note"):
                    st.write(f"**Note:** {alert['note']}")
                notified = alert.get("notified")
                if notified is not None:
                    st.write(f"**Notified:** {', '.join(notified) if notified else 'nobody (escalation off)'}")
                a_lat, a_lon = coords(alert)
                if not (a_lat == 0 and a_lon == 0):
                    st.write(f"[View on Google Maps](https://www.google.com/maps?q={a_lat},{a_lon})")
