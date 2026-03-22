from collections import defaultdict


def compute_net_balances(transactions):
    """
    Returns a dict of {person: net_amount}.
    Positive = others owe them money.
    Negative = they owe others money.
    """
    balances = defaultdict(float)

    for txn in transactions:
        paid_by = txn["paid_by"]
        amount = float(txn["amount"])
        split_type = txn["split_type"]
        split_details = txn["split_details"]

        # Credit the payer for the full amount
        balances[paid_by] += amount

        # Debit each person their share
        people = list(split_details.keys())

        if split_type == "equal":
            share = amount / len(people)
            for person in people:
                balances[person] -= share

        elif split_type == "custom":
            for person, amt in split_details.items():
                balances[person] -= float(amt)

        elif split_type == "percentage":
            for person, pct in split_details.items():
                balances[person] -= amount * float(pct) / 100

    return {k: round(v, 2) for k, v in balances.items()}


def simplify_debts(net_balances):
    """
    Greedy algorithm: minimize the number of payments to settle all debts.
    Returns list of { from, to, amount }.
    """
    creditors = [[p, v] for p, v in net_balances.items() if v > 0.005]
    debtors = [[p, -v] for p, v in net_balances.items() if v < -0.005]

    creditors.sort(key=lambda x: -x[1])
    debtors.sort(key=lambda x: -x[1])

    settlements = []
    i, j = 0, 0

    while i < len(creditors) and j < len(debtors):
        creditor, credit = creditors[i]
        debtor, debt = debtors[j]

        amount = min(credit, debt)
        settlements.append({"from": debtor, "to": creditor, "amount": round(amount, 2)})

        creditors[i][1] -= amount
        debtors[j][1] -= amount

        if creditors[i][1] < 0.005:
            i += 1
        if debtors[j][1] < 0.005:
            j += 1

    return settlements
