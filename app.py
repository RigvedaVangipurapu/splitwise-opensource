import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

load_dotenv()

from debt import compute_net_balances, simplify_debts
from sheets import SheetsClient

app = Flask(__name__)

try:
    sheets = SheetsClient()
except (ValueError, FileNotFoundError) as e:
    print(f"\n[ERROR] {e}\n")
    raise SystemExit(1)


# ── People ─────────────────────────────────────────────────────────────────────

@app.get("/api/people")
def get_people():
    return jsonify(sheets.get_people())


@app.post("/api/people")
def add_person():
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    if not name:
        return jsonify({"error": "name is required"}), 400
    sheets.add_person(name)
    return jsonify({"name": name}), 201


# ── Transactions ────────────────────────────────────────────────────────────────

@app.get("/api/transactions")
def get_transactions():
    return jsonify(sheets.get_transactions())


@app.post("/api/transactions")
def add_transaction():
    data = request.get_json() or {}
    required = ["date", "description", "paid_by", "amount", "split_type", "split_details"]
    for field in required:
        if field not in data:
            return jsonify({"error": f"'{field}' is required"}), 400

    split_type = data["split_type"]
    split_details = data["split_details"]
    amount = float(data["amount"])

    if split_type not in ("equal", "custom", "percentage"):
        return jsonify({"error": "split_type must be equal, custom, or percentage"}), 400

    if not split_details:
        return jsonify({"error": "split_details must not be empty"}), 400

    if split_type == "custom":
        total = sum(float(v) for v in split_details.values())
        if abs(total - amount) > 0.01:
            return jsonify(
                {"error": f"Custom amounts sum to {total:.2f} but transaction is {amount:.2f}"}
            ), 400

    if split_type == "percentage":
        total = sum(float(v) for v in split_details.values())
        if abs(total - 100) > 0.01:
            return jsonify({"error": f"Percentages sum to {total:.2f}, must be 100"}), 400

    txn_id = sheets.add_transaction(
        data["date"],
        data["description"],
        data["paid_by"],
        amount,
        split_type,
        split_details,
    )
    return jsonify({"id": txn_id}), 201


@app.delete("/api/transactions/<txn_id>")
def delete_transaction(txn_id):
    if sheets.delete_transaction(txn_id):
        return jsonify({"success": True})
    return jsonify({"error": "Transaction not found"}), 404


# ── Balances ────────────────────────────────────────────────────────────────────

@app.get("/api/balances")
def get_balances():
    transactions = sheets.get_transactions()
    net = compute_net_balances(transactions)
    settlements = simplify_debts(net)
    return jsonify({"net_balances": net, "settlements": settlements})


# ── Frontend ────────────────────────────────────────────────────────────────────

@app.get("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
