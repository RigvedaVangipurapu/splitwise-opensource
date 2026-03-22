# Splitwise Clone

## Overview
Personal expense splitting app. One user tracks shared expenses among a group of people.
Google Sheets is the sole data store (no database). Flask serves the API and a single-page HTML frontend.

## Architecture
```
app.py              Flask routes + API
sheets.py           Google Sheets read/write (via gspread)
debt.py             Net balance computation + debt simplification
templates/
  index.html        Full SPA — vanilla JS, no framework
SETUP.md            Google Sheets API setup guide
```

## API Endpoints
| Method | Path | Description |
|--------|------|-------------|
| GET | /api/people | List all people |
| POST | /api/people | Add a person `{ name }` |
| GET | /api/transactions | List all transactions |
| POST | /api/transactions | Add a transaction (see shape below) |
| DELETE | /api/transactions/:id | Delete a transaction |
| GET | /api/balances | Net balances + simplified settlements |

### Transaction body
```json
{
  "date": "2024-03-22",
  "description": "Dinner",
  "paid_by": "Alice",
  "amount": 100.0,
  "split_type": "equal",
  "split_details": { "Alice": null, "Bob": null }
}
```

## Split Types
| Type | split_details format | Validation |
|------|---------------------|------------|
| equal | `{ "Alice": null, "Bob": null }` | — |
| custom | `{ "Alice": 30.0, "Bob": 70.0 }` | values must sum to amount |
| percentage | `{ "Alice": 30, "Bob": 70 }` | values must sum to 100 |

## Google Sheets Structure
Two worksheets are auto-created on first run:

**Transactions**: `id | date | description | paid_by | amount | split_type | split_details (JSON)`

**People**: `name`

## Debt Simplification Algorithm
`debt.py` uses a greedy pairing approach:
1. Compute each person's net balance (paid − owed)
2. Split into creditors (positive) and debtors (negative)
3. Repeatedly pair the largest debtor with the largest creditor until all balances are settled
4. Result: minimum number of payments to settle all debts

## Configuration

### Local development
Create a `.env` file in the project root:
```
SPREADSHEET_ID=your_google_sheets_id_here
CREDENTIALS_FILE=credentials.json
```
Place `credentials.json` (service account key) in the project root. See `SETUP.md`.

### Cloud deployment (Railway)
Set these environment variables in the Railway dashboard — **do not commit secrets**:
```
SPREADSHEET_ID=your_google_sheets_id_here
GOOGLE_CREDENTIALS_JSON=<full contents of credentials.json>
```
`sheets.py` checks for `credentials.json` first; if absent, reads from `GOOGLE_CREDENTIALS_JSON` and writes it to a temp file. This keeps secrets out of the repo entirely.

## Running locally
```bash
pip install -r requirements.txt
python app.py
# opens at http://localhost:5000
```

## Deploying to Railway
1. Push repo to GitHub (credentials are gitignored)
2. railway.app → New Project → Deploy from GitHub repo
3. Add `SPREADSHEET_ID` and `GOOGLE_CREDENTIALS_JSON` in Railway Variables
4. Railway auto-detects Python via `Procfile` and deploys
5. Get a permanent public URL (e.g. `https://splitwise-xxx.railway.app`)

## PWA (phone home screen install)
Static files in `static/`:
- `manifest.json` — PWA manifest (name, theme color, display mode)
- `icon-192.png`, `icon-512.png` — app icons (solid #1abc9c)

`index.html` includes the manifest link and Apple-specific meta tags.
On iOS: Safari → Share → Add to Home Screen. On Android: Chrome prompts automatically.

## Key Decisions
- No database — Google Sheets is the single source of truth, making data visible/editable directly
- No auth — single-user MVP
- `split_details` stored as JSON in a Sheets cell — simple, self-contained per row
- IDs are row numbers from the sheet (1-indexed, header excluded)
- Debt simplification is recalculated fresh on each `/api/balances` call (no caching)
- Credentials never go in git — loaded from env var in cloud, from file locally
