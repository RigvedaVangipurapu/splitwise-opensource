import json
import os
import tempfile

import gspread
from google.oauth2.service_account import Credentials

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

TRANSACTION_HEADERS = ["id", "date", "description", "paid_by", "amount", "split_type", "split_details"]
PEOPLE_HEADERS = ["name"]


def _resolve_credentials_file():
    """Return a path to a valid credentials JSON file.

    Checks (in order):
    1. CREDENTIALS_FILE env var pointing to an existing file
    2. credentials.json in the working directory
    3. GOOGLE_CREDENTIALS_JSON env var containing the JSON content (used in cloud deployments)
    """
    creds_file = os.environ.get("CREDENTIALS_FILE", "credentials.json")
    if os.path.exists(creds_file):
        return creds_file

    raw = os.environ.get("GOOGLE_CREDENTIALS_JSON")
    if raw:
        tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
        tmp.write(raw)
        tmp.close()
        return tmp.name

    raise FileNotFoundError(
        "No credentials found. Provide a credentials.json file or set the "
        "GOOGLE_CREDENTIALS_JSON environment variable. See SETUP.md."
    )


class SheetsClient:
    def __init__(self):
        creds_file = _resolve_credentials_file()
        spreadsheet_id = os.environ.get("SPREADSHEET_ID", "")

        if not spreadsheet_id:
            raise ValueError("SPREADSHEET_ID environment variable is not set. See SETUP.md.")

        creds = Credentials.from_service_account_file(creds_file, scopes=SCOPES)
        self._gc = gspread.authorize(creds)
        self._spreadsheet = self._gc.open_by_key(spreadsheet_id)
        self._init_sheets()

    def _init_sheets(self):
        existing = {ws.title for ws in self._spreadsheet.worksheets()}

        if "Transactions" not in existing:
            ws = self._spreadsheet.add_worksheet("Transactions", rows=1000, cols=10)
            ws.append_row(TRANSACTION_HEADERS)

        if "People" not in existing:
            ws = self._spreadsheet.add_worksheet("People", rows=200, cols=2)
            ws.append_row(PEOPLE_HEADERS)

    # ── People ────────────────────────────────────────────────────────────────

    def get_people(self):
        ws = self._spreadsheet.worksheet("People")
        records = ws.get_all_records()
        return [r["name"] for r in records if r.get("name")]

    def add_person(self, name):
        if name in self.get_people():
            return  # idempotent
        ws = self._spreadsheet.worksheet("People")
        ws.append_row([name])

    # ── Transactions ──────────────────────────────────────────────────────────

    def get_transactions(self):
        ws = self._spreadsheet.worksheet("Transactions")
        records = ws.get_all_records()
        result = []
        for r in records:
            if not r.get("id"):
                continue
            r["split_details"] = json.loads(r["split_details"])
            r["amount"] = float(r["amount"])
            result.append(r)
        return result

    def add_transaction(self, date, description, paid_by, amount, split_type, split_details):
        ws = self._spreadsheet.worksheet("Transactions")
        # ID = number of data rows (excluding header) + 1
        all_values = ws.get_all_values()
        next_id = len(all_values)  # header is row index 0, so data rows count = len - 1, next id = len
        ws.append_row(
            [next_id, date, description, paid_by, amount, split_type, json.dumps(split_details)]
        )
        return next_id

    def delete_transaction(self, txn_id):
        ws = self._spreadsheet.worksheet("Transactions")
        records = ws.get_all_records()
        for i, r in enumerate(records):
            if str(r.get("id")) == str(txn_id):
                ws.delete_rows(i + 2)  # +1 for header, +1 for 1-indexing
                return True
        return False
