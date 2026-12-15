import streamlit as st
import pandas as pd
import os
import ast  # To convert text strings back into Python dictionaries
from streamlit_autorefresh import st_autorefresh

# 🔄 AUTO-REFRESH: This tells the dashboard to reload every 5 seconds
st_autorefresh(interval=5000, key="datarefresh")

st.set_page_config(page_title="ANORA Command Center", layout="wide")
st.title("🚨 ANORA: Real-Time Safety Dashboard")

# --- SIDEBAR STATS ---
st.sidebar.header("System Status")
st.sidebar.success("Monitoring Active 🟢")

# --- TOP ROW: METRICS ---
col1, col2, col3 = st.columns(3)

# --- LOADING & PROCESSING DATA ---
alerts_list = []
if os.path.exists("alerts_log.txt"):
    with open("alerts_log.txt", "r", encoding="utf-8") as f:
        lines = f.readlines()
        # Convert text lines back to actual dictionaries
        for line in lines:
            try:
                alerts_list.append(ast.literal_eval(line.strip()))
            except:
                continue

# Display Metrics
col1.metric("Total Alerts", len(alerts_list))
if alerts_list:
    last_alert = alerts_list[-1]
    col2.metric("Latest Risk", last_alert.get("risk", "N/A"))
    col3.metric("Last Movement Score", round(last_alert.get("movement", 0), 2))

# --- MAIN CONTENT: MAP & LOGS ---
st.subheader("📍 Last Known Emergency Location")

if alerts_list:
    # Create a DataFrame for the map
    map_data = pd.DataFrame([{
        'lat': alerts_list[-1]['location']['lat'],
        'lon': alerts_list[-1]['location']['lon']
    }])
    st.map(map_data)
else:
    st.info("No GPS data triggered yet. System is in standby.")

st.divider()

# --- RECENT ALERTS FEED ---
st.subheader("⚠️ Recent Alert Feed (Latest First)")
if alerts_list:
    for alert in reversed(alerts_list[-5:]): # Show last 5
        with st.expander(f"🚨 ALERT: {alert['time']}"):
            st.write(f"**Movement:** {alert['movement']}")
            st.write(f"**Risk Level:** {alert['risk']}")
            st.write(f"**Google Maps:** [Open Link](https://www.google.com/maps?q={alert['location']['lat']},{alert['location']['lon']})")
else:
    st.write("✅ No critical anomalies detected in the logs.")