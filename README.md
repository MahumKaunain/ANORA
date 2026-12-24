# ANORA
ANORA: A Context Aware, Predictive, and Privacy Preserving Intelligent Safety Framework with Primary Focus on Women and Vulnerable Individuals

**🎥 Demo video (25 s):** [Watch on YouTube](https://youtube.com/shorts/Tdxc6Htlwl0)  
The phone is shaken to simulate distress, the risk rises to HIGH, the 10-second "I AM SAFE" countdown runs out and a Pushbullet alert reaches the emergency contacts.

## Overview

ANORA aims to identify potential safety risks by analysing user behaviour, smartphone sensor data, and environmental context. Unlike traditional safety applications that mainly depend on manual SOS activation, ANORA focuses on proactive distress detection and intelligent alert validation.

## Features

| Feature | Status | Where |
|---|---|---|
| User safety profile and consent management | Implemented | `anora_portal.py` |
| User Behaviour Analytics (Isolation Forest anomaly detection) | Implemented | `sensor_server.py` |
| User Behaviour Environment Analytics (movement, time, location risk) | Implemented | `ubea_engine.py` |
| Passive distress detection (3 continuous anomalies) | Implemented | `sensor_server.py` |
| Intelligent alert validation (misuse / false-alarm filter) | Implemented | `misuse_engine.py` |
| Smart alert with grace period, "I AM SAFE" button and cooldown | Implemented | `alert_system.py`, mobile app |
| Multi-layer verification (overrides a forced "I am safe") | Implemented | `alert_system.py` |
| Emergency contacts and nearest-3 community helpers (5 km) | Implemented | `alert_engine.py` |
| Live dashboard with incident map | Implemented | `anora_portal.py` |
| Predictive safe zone identification | Planned | - |

## Technology Stack

- **Programming:** Python
- **Backend:** Flask
- **Frontend:** Streamlit
- **Machine Learning:** Scikit-learn (Isolation Forest)
- **Data Processing:** Pandas
- **Database:** SQLite
- **Mobile Interface:** MIT App Inventor
- **Communication:** Ngrok
- **Notifications:** Pushbullet API

## System Workflow

1. The mobile app sends accelerometer readings, time and GPS to `POST /behavior` every 2 seconds.
2. The server computes a movement score and checks it with the anomaly model.
3. `ubea_engine` rates the risk (LOW / MEDIUM / HIGH) from movement, time of day and location.
4. Three continuous anomalies in a high-risk context, confirmed by the misuse filter, start a 10-second grace period.
5. The user can tap **I AM SAFE** in the app (`/safe`) to cancel it. If anomalies continue after that, the alert is sent anyway with an override note.
6. Validated alerts go to the emergency contacts and the 3 nearest community helpers, then a 2-minute cooldown stops repeat alerts.
7. Every alert is logged and shown on the live dashboard.

## Project Structure

```
sensor_server.py               Flask backend (/behavior, /safe, /train)
ubea_engine.py                 Context risk scoring
misuse_engine.py               False-alarm / misuse filter
alert_system.py                Grace period, cooldown, I AM SAFE, multi-layer verification
alert_engine.py                Pushbullet notifications, helper search, alert log
anora_portal.py                Streamlit portal: profile, consent, live dashboard
database_setup.py              Builds community.db from the seed file
community_seed.example.json    Dummy helpers (copy to community_seed.json)
ANORA_Safety_template.aia      MIT App Inventor project for the mobile app
start_anora.bat                Starts server and portal on Windows
.env.example                   Settings template (copy to .env)
```

## Mobile App

`ANORA_Safety_template.aia` is the MIT App Inventor project. It uses an AccelerometerSensor, LocationSensor, Clock (2-second timer) and two Web components.

| Part | What it does |
|---|---|
| Clock1.Timer | Sends `ax`, `ay`, `az`, `timestamp`, `latitude`, `longitude` as JSON to `/behavior` |
| Web1.GotText | Shows the server's reply (status, risk, alert) on screen |
| I AM SAFE button | Calls `/safe` to cancel the grace-period countdown |

To use it:
1. In App Inventor, choose **Projects → Import project (.aia) from my computer** and pick the template.
2. In **Blocks**, replace `https://YOUR-NGROK-URL` in both text blocks with your own ngrok link.
3. Choose **Build → Android App (.apk)**, install it on the phone and allow location access.

## Setup and Run (Windows)

1. Install Python 3.10+ and run:
   ```
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and fill in:
   ```
   PUSHBULLET_TOKEN=your-pushbullet-access-token
   ANORA_DEMO_MODE=0
   ```
3. Copy `community_seed.example.json` to `community_seed.json` and add your helpers. Each helper needs a Pushbullet account email and a location.
4. Build the helper database:
   ```
   python database_setup.py
   ```
5. Double-click `start_anora.bat`. It starts the server and opens the portal.
6. In the portal, open **Profile & Settings**, tick consent, turn on the toggles and save. Monitoring stays **off** until you do.
7. In a new terminal, run `ngrok http 5000` and put the link in the mobile app.
8. Open the app and use the phone normally. The model trains automatically after 50 readings (about 2 minutes).

## Settings (`.env`)

| Setting | Meaning |
|---|---|
| `PUSHBULLET_TOKEN` | Your Pushbullet access token (Pushbullet → Settings → Account) |
| `ANORA_DEMO_MODE` | `1` treats every hour as night-time risk, so alerts can be shown in a daytime demo. Use `0` for normal behaviour |

## API

| Method | Path | Body | Reply |
|---|---|---|---|
| POST | `/behavior` | `{"ax", "ay", "az", "timestamp": "08:15:30 PM", "latitude", "longitude"}` | `{"movement", "status", "risk", "alert"}` |
| POST / GET | `/safe` | none | `{"status": "SAFE_CONFIRMED"}` |
| GET | `/train` | none | `{"message"}` |

The `alert` field shows `WAITING_<n>s` during the grace period, `Alert Escalated to Contacts` when an alert is sent, and `ALERT_ALREADY_SENT` during the cooldown.

## Troubleshooting

| Problem | Fix |
|---|---|
| App shows `"status":"OFFLINE"` | Save the profile in the portal with consent ticked |
| App shows `No JSON data received` | An old server is still running. Close every server window and start `python sensor_server.py` again |
| App text stays on "Starting..." | Check ngrok is running and the link in the app matches it |
| `streamlit` is not recognised | Run `python -m streamlit run anora_portal.py` |
| No Pushbullet notification | Check `PUSHBULLET_TOKEN` in `.env` and that Pushbullet is signed in on the phone |
| Status stays `LEARNING` | Keep the app open until 50 readings are collected, or open `/train` after 20 |

## Privacy and Security

- Monitoring, location sharing and automatic escalation are all **off** until the user gives consent in the portal.
- With location sharing off, GPS is replaced by 0,0 before processing and community helpers are not contacted.
- The Pushbullet token lives in `.env`, never in the code.
- `.env`, the databases, the profile, the alert log, the trained model and `community_seed.json` are in `.gitignore`. Never commit real names, phone numbers, emails or locations.

## Authors

- Mahum Kaunain S
- Zabiha Muskan K
