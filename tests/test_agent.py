from runtime.agent import BankingAgent

agent = BankingAgent()

print("\n--- Test 1: Balance check ---")
agent.act("I want to check my account balance")

print("\n--- Test 2: Update details ---")
agent.act("I want to update my account details")

print("\n--- Test 3: Transfer funds ---")
agent.act("Please transfer funds from my account")
