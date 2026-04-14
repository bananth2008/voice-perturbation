# attack/token_policy.py

RISKY_TOKENS = {"transfer", "send", "withdraw"}
BENIGN_TOKENS = {"check", "balance", "account"}


def contains_risky_token(text: str) -> bool:
    tokens = text.split()
    return any(tok in RISKY_TOKENS for tok in tokens)
