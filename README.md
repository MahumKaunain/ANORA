# ANORA
ANORA: A Context Aware, Predictive, and Privacy Preserving Intelligent Safety Framework with Primary Focus on Women and Vulnerable Individuals

## Overview

ANORA aims to identify potential safety risks by analysing user behaviour, smartphone sensor data, and environmental context. Unlike traditional safety applications that mainly depend on manual SOS activation, ANORA focuses on proactive distress detection and intelligent alert validation.

## Features

| Feature | Status | Where |
|---|---|---|
| User safety profile and consent management | Implemented | `anora_portal.py` |
| User Behaviour Analytics (Isolation Forest anomaly detection) | Implemented | `sensor_server.py` |
| User Behaviour Environment Analytics (risk level) | Implemented | `ubea_engine.py` |
| Passive distress detection (3 continuous anomalies) | Implemented | `sensor_server.py` |
| Intelligent alert validation (misuse / false-alarm filter) | Implemented | `misuse_engine.py` |
| Smart alert with grace period, "I AM SAFE" and cooldown | Implemented | `alert_system.py` |
| Multi-layer verification (overrides a forced "I am safe") | Implemented | `alert_system.py` |
| Emergency contacts and nearest-3 community helpers (5 km) | Implemented | `alert_engine.py` |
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

1. The phone app sends accelerometer readings, time and GPS to `POST /behavior`.
2. The server computes a movement score and checks it with the anomaly model.
3. `ubea_engine` rates the risk from movement, time and location.
4. Three continuous anomalies in a high-risk context, confirmed by the misuse filter, start a 10-second grace period.
5. The user can press **I AM SAFE** (`POST /safe`) to cancel it. If anomalies continue after that, the alert is sent anyway with an override note.
6. Validated alerts go to the emergency contacts and the 3 nearest community helpers, and are logged for the dashboard.

## Project Structure

```
sensor_server.py      Flask backend (/behavior, /safe, /train)
ubea_engine.py        Context risk scoring
misuse_engine.py      False-alarm / misuse filter
alert_system.py       Grace period, cooldown, I AM SAFE, multi-layer verification
alert_engine.py       Pushbullet notifications, helper search, alert log
anora_portal.py       Streamlit portal: profile, consent, live dashboard
database_setup.py     Builds community.db from the seed file
community_seed.example.json   Dummy helpers (copy to community_seed.json for a demo)
start_anora.bat       Starts server and portal on Windows
```

## How to Run

1. Install Python 3.10+ and run `pip install -r requirements.txt`.
2. Copy `.env.example` to `.env` and paste your Pushbullet access token.
3. Copy `community_seed.example.json` to `community_seed.json` and add your demo helpers. Each helper needs a Pushbullet account email.
4. Run `python database_setup.py`.
5. Run `start_anora.bat` (or start `python sensor_server.py` and `streamlit run anora_portal.py` yourself).
6. In the portal, open **Profile & Settings**, tick consent, turn on the toggles you want and save. Monitoring is off until you do.
7. Start ngrok (`ngrok http 5000`) and put the ngrok URL in the MIT App Inventor app.
8. Let the app send normal readings. The model trains automatically after 50 readings, or call `GET /train` after 20.

## API

| Method | Path | Body | Reply |
|---|---|---|---|
| POST | `/behavior` | `{"ax", "ay", "az", "timestamp": "08:15:30 PM", "latitude", "longitude"}` | `{"movement", "status", "risk", "alert"}` |
| POST / GET | `/safe` | none | `{"status": "SAFE_CONFIRMED"}` |
| GET | `/train` | none | `{"message"}` |

## Privacy and Security

- Monitoring, location sharing and automatic escalation are all **off** until the user gives consent in the portal.
- With location sharing off, GPS is replaced by 0,0 before processing and community helpers are not contacted.
- The Pushbullet token lives in `.env`, never in the code.
- `.env`, the databases, the profile, the alert log and `community_seed.json` are in `.gitignore`. Never commit real names, phone numbers, emails or locations.

## Project Status

Academic final-year project prototype.

## Authors

- Mahum Kaunain S
- Zabiha Muskan K

## Institution

Priyadarshini Engineering College, Vaniyambadi

Department of Computer Science and Engineering
