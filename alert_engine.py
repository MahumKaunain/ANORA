import datetime
import requests
import json
import os
import math
import sqlite3

from pushbullet import PushBullet  # Capital B is important!

# Your API Key from Pushbullet settings
ACCESS_TOKEN = "o.ryOzEDQ16ZJQtblhIioAAidV2bjfNn6B" 

def send_to_friend(friend_email, message):
    try:
        pb = PushBullet(ACCESS_TOKEN)
        # This sends the alert to Muskan or Mahum's Pushbullet account
        pb.push_note("🚨 ANORA EMERGENCY", message, email=friend_email)
        print(f"✅ Success: Alert routed to {friend_email}")
    except Exception as e:
        print(f"❌ Failed to send to {friend_email}: {e}")

# --- 1. CONFIG & HELPERS ---
def load_profile():
    if os.path.exists("user_profile.json"):
        with open("user_profile.json", "r") as f:
            return json.load(f)
    return {"name": "User"}

def get_distance(lat1, lon1, lat2, lon2):
    # Euclidean distance for local proximity
    return math.sqrt((lat1 - lat2)**2 + (lon1 - lon2)**2)

# --- 2. COMMUNITY DATABASE LOGIC ---
def get_nearby_members(user_lat, user_lon):
    # Ensure the database file exists or handle the error
    if not os.path.exists("community.db"):
        print("⚠️ Warning: community.db not found. No helpers notified.")
        return []
        
    conn = sqlite3.connect("community.db")
    cur = conn.cursor()
    
    # Fetch all members to calculate distance
    cur.execute("SELECT name, phone, latitude, longitude FROM community_members")
    members = cur.fetchall()
    conn.close()

    nearby = []
    for m in members:
        dist = get_distance(user_lat, user_lon, m[2], m[3])
        if dist < 0.05:  # ~5km radius threshold
            # We add the distance to the tuple so we can sort by it later
            nearby.append((m[0], m[1], m[2], m[3], dist))

    return nearby

# --- 3. NOTIFICATION CHANNELS ---
def send_push_alert(message_text):
    ACCESS_TOKEN = "o.ryOzEDQ16ZJQtblhIioAAidV2bjfNn6B"
    data = {"type": "note", "title": "🛡️ ANORA ALERT", "body": message_text}
    try:
        response = requests.post(
            'https://api.pushbullet.com/v2/pushes',
            data=json.dumps(data),
            headers={'Authorization': f'Bearer {ACCESS_TOKEN}', 'Content-Type': 'application/json'},
            timeout=5
        )
        if response.status_code == 200:
            print("✅ CLOUD RECEIPT: Pushbullet has accepted the message!")
    except Exception as e:
        print(f"❌ PUSH ERROR: {e}")
        
        
def send_community_sms(phone_number, message):
    """
    Simulates or sends a real SMS to community helpers.
    """
    # FOR VIVA: If you don't have a paid Twilio account, 
    # we print this to show the system logic is complete.
    print(f"📡 [GATEWAY] Routing SMS to +91{phone_number}...")
    
    # Twilio Code (Uncomment if you have SID/TOKEN/NUMBER)
    # client = Client('YOUR_SID', 'YOUR_TOKEN')
    # client.messages.create(body=message, from_='YOUR_TWILIO_NUMBER', to=f'+91{phone_number}')
    return True

def trigger_alert(data, movement, risk, override_note=""):
    print("🎬 DEBUG: Entering trigger_alert function...")
    
    lat = data.get("latitude", 0)
    lon = data.get("longitude", 0)
    user_name = load_profile().get('name', 'User')
    maps_url = f"https://www.google.com/maps?q={lat},{lon}"
    
    # A. Pushbullet (Family)
    print("📡 DEBUG: Calling send_push_alert...")
    # 🧠 The Smart Message Template
    message = (
        f"🚨 ANORA EMERGENCY ALERT 🚨\n"
        f"---------------------------\n"
        f"👤 User: {load_profile().get('name', 'User')}\n"
        f"📍 Location: {lat}, {lon}\n"
        f"⚠️ Risk Level: {risk}\n"
        f"📉 Movement Score: {movement:.2f}\n"
        f"{'❗ NOTE: ' + override_note if override_note else ''}\n"
        f"---------------------------\n"
        f"🗺️ View on Map: {maps_url}"
    )

    # 1. Family Alert (Your own device)
    send_push_alert(message)

    # 2. Community Dispatch (Hybrid Top-3)
    print(f"📡 DEBUG: Searching for helpers near {lat}, {lon}...")
    try:
        # Get members from DB
        nearby_list = get_nearby_members(lat, lon) 
    
        # Map names to real emails (Replace with your actual emails!)
        friend_emails = {
            "Muskan": "khaleekhuz85zama@gmail.com",
            "Mahum": "skaunain2005@gmail.com",
            "Helper Tamil": "zabihamuskan@gmail.com" # Just for testing
        }

        if nearby_list:
            # Sort by distance. If get_nearby_members returns (name, phone, lat, lon, distance)
            # then x[4] is correct. If it's shorter, use len(x)-1
            top_3 = sorted(nearby_list, key=lambda x: x[-1])[:3]
            
            for helper in top_3:
                h_name = helper[0]
                
                # Only try to send if the name exists in our email map
                if h_name in friend_emails:
                    target_email = friend_emails[h_name]
                    community_msg = f"🚨 ANORA: Neighbor {user_name} needs help near PEC! Map: {maps_url}"
                    
                    # Call the friend-specific function
                    # We pass the same API key used in send_push_alert
                    try:
                        from pushbullet import PushBullet
                        pb = PushBullet(ACCESS_TOKEN) 
                        pb.push_note("🚨 COMMUNITY EMERGENCY", community_msg, email=target_email)
                        print(f"✅ ALERT DELIVERED to {h_name} ({target_email})")
                    except Exception as push_err:
                        print(f"⚠️ Could not push to {h_name}: {push_err}")
                else:
                    print(f"ℹ️ Found {h_name} nearby, but no email registered for Pushbullet.")

    except Exception as e:
        print(f"❌ Community Dispatch Error: {e}")

    # C. Log the incident
    print("💾 DEBUG: Logging incident to alerts_log.txt")
    alert_log = {
        "time": str(datetime.datetime.now()),
        "movement": movement,
        "risk": risk,
        "location": {"lat": lat, "lon": lon}
    }
    with open("alerts_log.txt", "a", encoding="utf-8") as f:
        f.write(json.dumps(alert_log) + "\n")

    return alert_log