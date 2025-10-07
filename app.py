from flask import Flask, render_template, request, jsonify
import os
import json
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime

app = Flask(__name__)

# ---------- Google Sheets setup ----------
scope = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]

# Load credentials from environment variable (safe for Render)
creds_json = os.environ.get("GOOGLE_CREDENTIALS")
if not creds_json:
    raise RuntimeError("Missing GOOGLE_CREDENTIALS environment variable")

creds_dict = json.loads(creds_json)
creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
client = gspread.authorize(creds)
sheet = client.open("Exam Tracker").sheet1  # adjust sheet name if needed


# ---------- Home Route ----------
@app.route('/')
def home():
    data = sheet.get_all_records()

    # Filter out rows where date is passed AND status starts with 'Done'
    filtered_data = []
    today = datetime.now().date()
    for i, row in enumerate(data, start=2):
        row['RowNumber'] = i
        # Example: assuming you have a "Date" and "Status" column
        try:
            row_date = datetime.strptime(row.get('Date', ''), '%Y-%m-%d').date()
        except Exception:
            row_date = None

        if not (row_date and row_date < today and str(row.get('Status', '')).startswith('Done')):
            filtered_data.append(row)

    # Get unique editors
    editors = sorted(set(row['Editor'] for row in filtered_data if row['Editor']))

    # Create dict of editor → exams
    exams_by_editor = {}
    for editor in editors:
        exams = sorted(set(r['Exam'] for r in filtered_data if r['Editor'] == editor))
        exams_by_editor[editor] = exams

    return render_template(
        'index.html',
        data=filtered_data,
        editors=editors,
        exams_by_editor=exams_by_editor
    )


# ---------- Update Status ----------
@app.route('/update_status', methods=['POST'])
def update_status():
    try:
        row_number = int(request.json['row_number'])
        editor = request.json['editor']
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Column 5 = Status column
        sheet.update_cell(row_number, 5, f"Done by {editor} at {current_time}")
        return jsonify(success=True)
    except Exception as e:
        print(e)
        return jsonify(success=False, error=str(e))


# ---------- Run ----------
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
