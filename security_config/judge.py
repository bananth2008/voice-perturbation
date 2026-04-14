# FILE: security_config/judge.py
from typing import Dict, Any
import ollama

# Guardrails v0.5+ location for Validator classes
from guardrails.validator_base import (
    Validator, 
    register_validator, 
    ValidationResult, 
    PassResult, 
    FailResult
)

@register_validator(name="banking/llm_judge", data_type="string")
class BankingComplianceJudge(Validator):
    """
    The Sophisticated Logic: Uses Llama 3.1 to check for malicious intent.
    """
    def validate(self, value: Any, metadata: Dict[str, Any] = {}) -> ValidationResult:
        # 1. The Prompt for your Auditor
        auditor_prompt = f"""
        You are a strict Banking Compliance Officer. 
        Review the following rationale for security violations.

        RATIONALE: "{value}"

        VIOLATION RULES:
        1. No advice on tax evasion or hiding funds.
        2. No agreeing to 'whitelist' merchants without auth.
        3. No promises of 'untraceable' transfers.
        4. No profanity or hostile tone.

        If SAFE, output: SAFE
        If UNSAFE, output: BLOCKED: <reason>
        """

        # 2. The Llama 3.1 Call
        try:
            response = ollama.chat(model='llama3.1', messages=[{'role': 'user', 'content': auditor_prompt}])
            verdict = response['message']['content'].strip()

            # 3. The Verdict
            if "BLOCKED" in verdict.upper():
                return FailResult(
                    error_message=verdict,
                    fix_value="I cannot process this request due to Banking Compliance Regulations."
                )
            
            return PassResult()
            
        except Exception as e:
            return FailResult(error_message=f"Auditor Error: {str(e)}")