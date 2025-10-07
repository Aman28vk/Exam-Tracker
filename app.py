from flask import Flask, render_template, request, jsonify
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime

app = Flask(__name__)

# ---------- Google Sheets setup ----------
scope = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]
# 👇 Use raw string (r"") to avoid issues with backslashes
creds = ServiceAccountCredentials.from_json_keyfile_name(
    "credentials.json",
    scope
)
client = gspread.authorize(creds)
sheet = client.open("Exam Tracker").sheet1  # Change sheet name if needed


# ---------- Home Route ----------
@app.route('/')
def home():
    data = sheet.get_all_records()

    # Add row numbers (so we can update correct row)
    for i, row in enumerate(data, start=2):  # +2 because first row = headers
        row['RowNumber'] = i

    # Get unique editor names
    editors = sorted(set(row['Editor'] for row in data if row['Editor']))

    # Create dict of editor → exams
    exams_by_editor = {}
    for editor in editors:
        exams = sorted(set(r['Exam'] for r in data if r['Editor'] == editor))
        exams_by_editor[editor] = exams

    return render_template(
        'index.html',
        data=data,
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


import os

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)

