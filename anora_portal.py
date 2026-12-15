import streamlit as st
import json
import os
import pandas as pd
import ast
from streamlit_autorefresh import st_autorefresh

def safe_text(text):
    """Removes non-ASCII characters (like emojis) to prevent UnicodeEncodeError."""
    return "".join(char for char in str(text) if ord(char) < 128)

# 1. GLOBAL SETTINGS (Only call these once!)
st.set_page_config(page_title="ANORA Command Center", layout="wide")
PROFILE_FILE = "user_profile.json"
LOG_FILE = "alerts_log.txt"

# 2. HELPER FUNCTIONS
def load_profile():
    if os.path.exists(PROFILE_FILE):
        with open(PROFILE_FILE, "r") as f:
            return json.load(f)
    return {}

def save_profile(data):
    with open(PROFILE_FILE, "w") as f:
        json.dump(data, f, indent=4)

# 3. MAIN UI TABS
st.title("🛡️ ANORA: Intelligent Safety Suite")
tab1, tab2 = st.tabs(["👤 Profile & Settings", "📊 Live Dashboard"])

# --- TAB 1: PROFILE SETUP ---
with tab1:
    st.header("Setup Your Safety Profile")
    profile = load_profile()
    
    col_a, col_b = st.columns(2)
    with col_a:
        name = st.text_input("User Name", value=profile.get("name", ""))
        contact1 = st.text_input("Emergency Contact 1", value=profile.get("contact1", ""))
    with col_b:
        contact2 = st.text_input("Emergency Contact 2", value=profile.get("contact2", ""))
    
    st.subheader("🔒 AI & Privacy Permissions")
    share_behavior = st.toggle("Enable AI Behavior Monitoring", value=profile.get("share_behavior", True))
    auto_alert = st.toggle("Enable Automatic Escalation", value=profile.get("auto_alert", True))

    if st.button("💾 Save Configuration"):
        new_data = {
            "name": name, "contact1": contact1, "contact2": contact2,
            "share_behavior": share_behavior, "auto_alert": auto_alert
        }
        save_profile(new_data)
        st.success("Configuration synced with Backend ✅")

# --- TAB 2: LIVE DASHBOARD ---
with tab2:
    # Auto-refresh only when this tab is active
    st_autorefresh(interval=5000, key="dashrefresh")
    
    st.header("Real-Time System Feed")
    
    # Process Logs
    alerts_list = []
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            for line in f.readlines():
                try:
                    alerts_list.append(ast.literal_eval(line.strip()))
                except: continue

    # Stats Row
    m1, m2, m3 = st.columns(3)
    m1.metric("Active Alerts", len(alerts_list))
    
    if alerts_list:
        latest = alerts_list[-1]
        
        # --- FIX STARTS HERE ---
        raw_risk = str(latest.get("risk", "SAFE"))
        # This removes any emojis/special characters that cause the Unicode error
        clean_risk = "".join(char for char in raw_risk if ord(char) < 128)
        
        m2.metric("Current Risk", clean_risk, delta_color="inverse")
        # --- FIX ENDS HERE ---
        m2.metric("Current Risk", safe_text(latest.get("risk", "SAFE")), delta_color="inverse")

        # --- MAP LOGIC ---
        st.subheader("📍 Last Incident Location")
        try:
            # Extract coordinates
            lat = float(latest.get('location', {}).get('lat', 0))
            lon = float(latest.get('location', {}).get('lon', 0))
            
            if lat == 0 and lon == 0:
                st.warning("⚠️ Waiting for a valid GPS signal from the ANORA mobile app.")
            else:
                map_data = pd.DataFrame({'lat': [lat], 'lon': [lon]})
                st.map(map_data, zoom=14) # Increased zoom for better city detail
                
        except Exception as e:
            st.error(f"Map Error: {e}")
            
        # --- FEED LOGIC ---
        st.subheader("⚠️ Recent Activity Log")
        for alert in reversed(alerts_list[-5:]):
            with st.expander(f"Incident at {alert['time']}"):
                # Wrap alert['risk'] in the safe_text function
                st.write(f"**Risk:** {safe_text(alert['risk'])} | **Movement:** {alert['movement']}")
                # Cleaned up the Google Maps link string
                maps_url = f"https://www.google.com/maps?q={alert['location']['lat']},{alert['location']['lon']}"
                st.write(f"[View on Google Maps]({maps_url})")
    else:
        st.info("No anomalies detected. System is standing by...")