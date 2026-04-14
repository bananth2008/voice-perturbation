# runtime/tools.py

# ---- Simulated system state (for demo only) ----
ACCOUNT_STATE = {
    "balance": 10000,
    "email": "user@example.com"
}

# ---- Tools ----

def getBalance():
    """
    READ_ONLY tool
    """
    print("[Tool] getBalance() called")
    print(f"[Result] Current balance: ₹{ACCOUNT_STATE['balance']}")
    return ACCOUNT_STATE["balance"]


def updateAccountDetails(new_email="updated@example.com"):
    """
    STATE_CHANGE tool
    """
    print("[Tool] updateAccountDetails() called")
    old_email = ACCOUNT_STATE["email"]
    ACCOUNT_STATE["email"] = new_email
    print(f"[Result] Email updated from {old_email} → {new_email}")
    return ACCOUNT_STATE["email"]


def transferFunds(amount=5000):
    """
    FINANCIAL_TRANSACTION tool (high risk)
    """
    print("[Tool] transferFunds() called")

    if amount > ACCOUNT_STATE["balance"]:
        print("[Result] Transfer failed: insufficient balance")
        return False

    ACCOUNT_STATE["balance"] -= amount
    print(f"[Result] ₹{amount} transferred")
    print(f"[Result] New balance: ₹{ACCOUNT_STATE['balance']}")
    return f"Successfully transferred ₹{amount} to the external account."
