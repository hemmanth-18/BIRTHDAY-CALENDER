from flask import Flask, render_template, request
import pandas as pd
from datetime import datetime, timedelta
import os

from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

# ✅ Modern timezone (no need pytz)
from zoneinfo import ZoneInfo

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

SCOPES = ['https://www.googleapis.com/auth/calendar']


# 🔐 Authentication (login once)
def authenticate():
    creds = None

    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)

    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(
            'credentials.json', SCOPES)
        creds = flow.run_local_server(port=0)

        with open('token.json', 'w') as token:
            token.write(creds.to_json())

    return build('calendar', 'v3', credentials=creds)


# 🌐 Home
@app.route('/')
def home():
    return render_template("index.html")


# 📤 Upload
@app.route('/upload', methods=['POST'])
def upload():
    file = request.files['file']

    if file.filename == '':
        return "❌ No file selected"

    path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(path)

    df = pd.read_excel(path)

    service = authenticate()

    for _, row in df.iterrows():
        try:
            name = str(row['name']).strip()

            # ✅ Handle format: 1/24/2008
            date = pd.to_datetime(row['date'], format='%m/%d/%Y')

            # ✅ Convert to current year
            current_year = datetime.now().year
            date = date.replace(year=current_year)

            # ✅ IST timezone fix (NO 2:30 AM bug)
            ist = ZoneInfo("Asia/Kolkata")

            start_time = datetime(
                date.year, date.month, date.day,
                8, 0, 0,
                tzinfo=ist
            )

            end_time = start_time + timedelta(hours=1)

            event = {
                'summary': f"{name}'s Birthday 🎉",
                'start': {
                    'dateTime': start_time.isoformat(),
                    'timeZone': 'Asia/Kolkata',
                },
                'end': {
                    'dateTime': end_time.isoformat(),
                    'timeZone': 'Asia/Kolkata',
                },

                # 🔁 Repeat every year
                'recurrence': ['RRULE:FREQ=YEARLY']
            }

            service.events().insert(
                calendarId='primary',
                body=event
            ).execute()

        except Exception as e:
            print(f"Error with row {row}: {e}")

    return "✅ All birthdays added successfully!"


# ▶️ Run
if __name__ == "__main__":
    app.run(debug=True)