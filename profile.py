import streamlit as st
import json
import os

PROFILE_FILE = "user_profile.json"

# Load profile
def load_profile():
    if os.path.exists(PROFILE_FILE):
        with open(PROFILE_FILE, "r") as f:
            return json.load(f)
    return {}

# Save profile
def save_profile(data):
    with open(PROFILE_FILE, "w") as f:
        json.dump(data, f, indent=4)

# UI
st.title("🛡️ User Safety Profile & Consent")

profile = load_profile()

# User Info
name = st.text_input("Enter your name", value=profile.get("name", ""))

# Emergency Contacts
st.subheader("🚨 Emergency Contacts")

contact1 = st.text_input("Contact 1 (Phone)", value=profile.get("contact1", ""))
contact2 = st.text_input("Contact 2 (Phone)", value=profile.get("contact2", ""))

# Consent Settings
st.subheader("🔒 Privacy & Consent")

share_location = st.checkbox("Allow Location Sharing", value=profile.get("share_location", False))
share_behavior = st.checkbox("Allow Behavior Monitoring", value=profile.get("share_behavior", True))
auto_alert = st.checkbox("Enable Automatic Alerts", value=profile.get("auto_alert", True))

# Save Button
if st.button("💾 Save Profile"):
    data = {
        "name": name,
        "contact1": contact1,
        "contact2": contact2,
        "share_location": share_location,
        "share_behavior": share_behavior,
        "auto_alert": auto_alert
    }

    save_profile(data)
    st.success("Profile Saved Successfully ✅")