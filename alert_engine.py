"""ANORA alert engine: sends the pushes, finds nearby helpers and writes the alert log.

The Pushbullet token is read from the PUSHBULLET_TOKEN environment variable
(put it in a .env file next to this script). It is never written in the code.
"""
import datetime
import json
import math
import os
import sqlite3

import requests
from dotenv import load_dotenv

load_dotenv()

PUSHBULLET_TOKEN = os.environ.get("PUSHBULLET_TOKEN", "").strip()
PUSH_URL = "https://api.pushbullet.com/v2/pushes"

COMMUNITY_DB = "community.db"
PROFILE_FILE = "user_profile.json"
LOG_FILE = "alerts_log.txt"

HELPER_RADIUS_KM = 5.0
MAX_HELPERS = 3


# --- 1. HELPERS ---
def load_profile():
    try:
        with open(PROFILE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def haversine_km(lat1, lon1, lat2, lon2):
    """Real distance in km between two GPS points."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def write_log(entry):
    """The ONLY place that writes alerts_log.txt (one JSON object per line)."""
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


# --- 2. COMMUNITY DATABASE ---
def get_nearby_members(lat, lon, radius_km=HELPER_RADIUS_KM, limit=MAX_HELPERS):
    """Closest helpers within radius_km, nearest first."""
    if not os.path.exists(COMMUNITY_DB):
        print("⚠️ community.db not found. Run: python database_setup.py")
        return []

    conn = sqlite3.connect(COMMUNITY_DB)
    try:
        rows = conn.execute(
            "SELECT name, email, latitude, longitude FROM community_members"
        ).fetchall()
    finally:
        conn.close()

    nearby = []
    for name, email, m_lat, m_lon in rows:
        dist = haversine_km(lat, lon, m_lat, m_lon)
        if dist <= radius_km:
            nearby.append({"name": name, "email": email, "distance_km": round(dist, 2)})

    nearby.sort(key=lambda m: m["distance_km"])
    return nearby[:limit]


# --- 3. NOTIFICATIONS ---
def send_push(title, body, email=None):
    """Push a note. With email: to that Pushbullet user. Without: to your own devices."""
    if not PUSHBULLET_TOKEN:
        print("⚠️ PUSHBULLET_TOKEN is not set (.env file). Push skipped.")
        return False

    payload = {"type": "note", "title": title, "body": body}
    if email:
        payload["email"] = email

    try:
        response = requests.post(
            PUSH_URL,
            json=payload,
            headers={"Access-Token": PUSHBULLET_TOKEN},
            timeout=5,
        )
    except requests.RequestException as e:
        print(f"❌ PUSH ERROR: {e}")
        return False

    if response.status_code == 200:
        print(f"✅ Push delivered to {email or 'own devices'}")
        return True
    print(f"❌ Pushbullet returned {response.status_code}: {response.text[:200]}")
    return False


# --- 4. MAIN ENTRY ---
def trigger_alert(data, movement, risk, override_note="", notify=True):
    """Send the alert (if notify) and log it. Returns the log entry."""
    print("🚨 trigger_alert: building alert...")

    try:
        lat = float(data.get("latitude") or 0)
        lon = float(data.get("longitude") or 0)
    except (TypeError, ValueError):
        lat, lon = 0.0, 0.0
    has_gps = not (lat == 0 and lon == 0)

    profile = load_profile()
    user_name = profile.get("name") or "User"
    maps_url = f"https://www.google.com/maps?q={lat},{lon}" if has_gps else "Location not shared"

    lines = [
        "🚨 ANORA EMERGENCY ALERT 🚨",
        "---------------------------",
        f"👤 User: {user_name}",
        f"⚠️ Risk Level: {risk}",
        f"📉 Movement Score: {movement:.2f}",
    ]
    if override_note:
        lines.append(f"❗ NOTE: {override_note}")
    lines += ["---------------------------", f"🗺️ Map: {maps_url}"]
    message = "\n".join(lines)

    notified = []
    if notify:
        # A. Emergency contacts (their Pushbullet emails from the profile)
        contacts = [c.strip() for c in (profile.get("contact1"), profile.get("contact2")) if c and c.strip()]
        if contacts:
            for contact in contacts:
                if send_push("🛡️ ANORA ALERT", message, email=contact):
                    notified.append(contact)
        elif send_push("🛡️ ANORA ALERT", message):
            notified.append("own devices")

        # B. Community helpers (closest 3 within 5 km), only if location is known
        if has_gps:
            for helper in get_nearby_members(lat, lon):
                if not helper["email"]:
                    print(f"ℹ️ {helper['name']} is nearby but has no Pushbullet email.")
                    continue
                body = (
                    f"Neighbour {user_name} may need help about "
                    f"{helper['distance_km']} km from you.\nMap: {maps_url}"
                )
                if send_push("🚨 COMMUNITY EMERGENCY", body, email=helper["email"]):
                    notified.append(helper["name"])
        else:
            print("ℹ️ No location shared, so community helpers were not contacted.")
    else:
        print("ℹ️ Automatic escalation is OFF in the profile: alert logged only.")

    entry = {
        "time": datetime.datetime.now().isoformat(sep=" ", timespec="seconds"),
        "movement": round(movement, 2),
        "risk": risk,
        "note": override_note,
        "notified": notified,
        "location": {"lat": lat, "lon": lon},
    }
    write_log(entry)
    return entry
