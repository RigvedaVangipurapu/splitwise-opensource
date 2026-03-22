# Setup Guide

## 1. Google Cloud — Service Account

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a new project (or use an existing one)
3. Enable the **Google Sheets API**:
   - Search "Google Sheets API" → Enable
4. Create a Service Account:
   - IAM & Admin → Service Accounts → Create Service Account
   - Give it any name (e.g. `splitwise-bot`)
   - Role: **Editor** (or just "Viewer" + direct sheet sharing below)
   - Create and download a **JSON key** → save as `credentials.json` in this project root

## 2. Google Sheet

1. Create a new Google Sheet at [sheets.google.com](https://sheets.google.com)
2. Copy the **Spreadsheet ID** from the URL:
   ```
   https://docs.google.com/spreadsheets/d/  <THIS_IS_YOUR_ID>  /edit
   ```
3. Share the sheet with your service account's email address
   (found in `credentials.json` under `"client_email"`)
   — give it **Editor** access

## 3. Project Config

Create a `.env` file in the project root:
```
SPREADSHEET_ID=your_spreadsheet_id_here
CREDENTIALS_FILE=credentials.json
```

## 4. Install and Run

```bash
pip install -r requirements.txt
python app.py
```

Open [http://localhost:5000](http://localhost:5000)

On first run, the app automatically creates two worksheets in your sheet:
- `Transactions`
- `People`

## Security Notes

- Never commit `credentials.json` or `.env` to version control
- Add both to `.gitignore`:
  ```
  credentials.json
  .env
  ```
