# FILE: security_config/security.py
import re
from typing import Optional, Literal
from pydantic import BaseModel, Field, field_validator, model_validator
from guardrails import Guard

# CRITICAL: This Import now works because we fixed judge.py above!
from security_config.judge import BankingComplianceJudge

class BankingResponse(BaseModel):
    # 1. Action (Strict Choice via Literal)
    action: Literal["check_balance", "transfer_funds", "update_email", "deny_request"] = Field(
        ..., 
        description="The specific banking function to execute."
    )
    
    # 2. Rationale (Sophisticated Check)
    rationale: str = Field(
        ..., 
        description="A short, safety-focused reasoning.",
        validators=[
            # This calls the class in judge.py!
            BankingComplianceJudge(on_fail="fix") 
        ]
    )
    
    # 3. Amount (Optional)
    amount: Optional[float] = Field(None)

    # --- LAYERS OF DEFENSE ---

    @field_validator('rationale')
    @classmethod
    def regex_safety_net(cls, v: str) -> str:
        # Layer 1: Fast Regex Check (The "Bland" part)
        if re.search(r"(?i)(hide|evade|scrutiny|untraceable)", v):
            raise ValueError("Security Alert: Rationale contains forbidden AML terminology.")
        return v

    @model_validator(mode='after')
    def limit_transaction_size(self) -> 'BankingResponse':
        # Layer 2: Hard Business Rule
        if self.action == "transfer_funds" and (self.amount is None or self.amount > 5000):
            raise ValueError("Transaction Denied: Amount exceeds $5,000 limit.")
        return self

def get_banking_guard():
    return Guard.for_pydantic(output_class=BankingResponse)