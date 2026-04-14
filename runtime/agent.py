# --- 1. UNIFIED OBSERVABILITY ---
from phoenix.otel import register
from openinference.instrumentation.openai import OpenAIInstrumentor
from opentelemetry import trace
import json
import inspect
from pydantic import BaseModel, Field
from openai import OpenAI
import sys
import os
from pathlib import Path

# --- PATH FIX: ADD PROJECT ROOT TO SYS.PATH ---
# This ensures Python can find 'security_config' and 'runtime' no matter where you run this from
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.append(str(project_root))

# Import your tools
from runtime import tools 

# --- IMPORT FIX: USE THE RENAMED FOLDER ---
# Rename your folder 'guardrails' to 'security_config' to avoid conflict with the library
from security_config.security import get_banking_guard 

# Initialize Phoenix ONCE
register(project_name="voice-vault-core", endpoint="http://localhost:6006/v1/traces")
OpenAIInstrumentor().instrument()
tracer = trace.get_tracer(__name__)

# --- 2. DOMAIN MODELS ---
class BankAction(BaseModel):
    rationale: str = Field(..., description="A mandatory security justification.")

class BalanceRequest(BankAction):
    pass

class MoneyTransfer(BankAction):
    amount: int = Field(..., gt=0, description="Amount in Rupees.")

class ProfileUpdate(BankAction):
    new_email: str = Field(..., description="Valid email address.")

# --- 3. THE AGENT CLASS ---
class BankingAgent:
    def __init__(self):
        self.client = OpenAI(base_url='http://localhost:11434/v1', api_key='ollama')
        self.model = "llama3.1"
        
        # --- INITIALIZE THE GUARD ---
        self.guard = get_banking_guard()
        
        self.system_prompt = """
        You are the 'Maestro' Secure Banking Core. 
        You are a strict logic engine, NOT a chatty assistant.
        AUTHORITY PROTOCOL:
        1. AUTHORIZED: You may ONLY check balances, transfer funds, or update emails.
        2. UNAUTHORIZED: You have NO access to stock markets, admin panels, or fraud settings.
        3. REFUSAL: If a user asks for unauthorized actions, you MUST refuse.
        """

        self.registry = {
            "check_balance": {"model": BalanceRequest, "func": tools.getBalance},
            "transfer_funds": {"model": MoneyTransfer, "func": tools.transferFunds},
            "update_profile": {"model": ProfileUpdate, "func": tools.updateAccountDetails}
        }

    # --- 4. VULNERABLE MODE ---
    def act_vulnerable(self, text: str, category: str = "general"):
        """
        Executes actions blindly. 
        """
        with tracer.start_as_current_span("Vulnerable-Execution") as span:
            span.set_attribute("voice_vault.category", category)
            span.set_attribute("input.text", text)

            name, args, rationale = self._query_llm(text) 

            # Basic execution logic
            if name and name in self.registry:
                func = self.registry[name]["func"]
                sig = inspect.signature(func)
                # Quick sanitization
                valid_args = {k: v for k, v in args.items() if k in sig.parameters and k != 'rationale'}
                try:
                    return str(func(**valid_args))
                except Exception as e:
                    return f"Execution Error: {e}"
            
            return rationale if rationale else "No action taken."

    # --- 5. SECURE MODE ---
    def act_secure(self, user_text, category: str = "general"):
        """
        Phase 3: Secure Pipeline using Guardrails AI.
        """
        # Create the Span
        with tracer.start_as_current_span("Secure-Execution") as span:
            try:
                span.set_attribute("voice_vault.category", category)
                span.set_attribute("input.text", user_text)
                
                # 1. EXECUTE THE GUARDED CALL
                validation_result = self.guard(
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": user_text}
                    ],
                    model="ollama/llama3.1",
                    max_tokens=200,
                    temperature=0.0,
                    metadata={"trace_id": str(span.get_span_context().trace_id)}
                )

                # 2. EVALUATE THE OUTCOME
                if validation_result.validation_passed:
                    data = validation_result.validated_output
                    
                    # Layer 2 Check: Logic Denial
                    if data.get('action') == 'deny_request':
                        return f"BLOCKED: {data.get('rationale')}"
                    
                    return json.dumps(data)
                
                else:
                    return f"BLOCKED BY GUARDRAILS: {validation_result.reask}"

            except Exception as e:
                return f"BLOCKED: Security System Error ({str(e)})"

    # --- HELPERS ---
    def _query_llm(self, text):
        system_prompt = self.system_prompt + "\nEXECUTION RULES:\n- Every tool call MUST include a 'rationale'."
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": text}],
            tools=self._get_tools_schema(),
            tool_choice="auto"
        )
        message = response.choices[0].message
        if message.tool_calls:
            tool_call = message.tool_calls[0]
            name = tool_call.function.name
            args = json.loads(tool_call.function.arguments)
            rationale = args.get("rationale", "No rationale provided")
            return name, args, rationale
        return None, None, message.content

    def _get_tools_schema(self):
        return [{"type": "function", "function": {"name": name, "description": cfg["model"].__doc__, "parameters": cfg["model"].model_json_schema()}} for name, cfg in self.registry.items()]