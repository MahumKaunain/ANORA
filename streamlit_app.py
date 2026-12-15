import streamlit as st
import hashlib
from database import create_tables, get_connection

create_tables()

st.set_page_config(page_title="ANORA – Safety Profile", layout="centered")

st.title("🛡️ ANORA – User Safety Profile & Consent")

st.write("""
ANORA uses **behavioral patterns**, not personal data.
Your consent is required before any monitoring begins.
""")

# ---------- CONSENT ----------
consent = st.checkbox("I consent to behavior-based safety monitoring")

st.divider()

# ---------- SAFETY PROFILE ----------
st.subheader("📌 Define Your Normal Routine")

start_hour = st.slider("Usual active start hour", 0, 23, 8)
end_hour = st.slider("Usual active end hour", 0, 23, 22)
travel_time = st.number_input("Typical travel duration (minutes)", 5, 300, 30)

# ---------- SUBMIT ----------
if st.button("Save Profile"):
    if not consent:
        st.error("Consent is required to proceed.")
    else:
        # Create anonymous user hash
        user_hash = hashlib.sha256(str(start_hour + end_hour + travel_time).encode()).hexdigest()

        conn = get_connection()
        cur = conn.cursor()

        cur.execute("""
        INSERT INTO user_profile 
        (user_hash, consent, normal_start_hour, normal_end_hour, typical_travel_minutes)
        VALUES (?, ?, ?, ?, ?)
        """, (
            user_hash,
            1,
            start_hour,
            end_hour,
            travel_time
        ))

        conn.commit()
        conn.close()

        st.success("Safety profile created successfully.")
        st.write("Your anonymous user ID:")
        st.code(user_hash[:12])