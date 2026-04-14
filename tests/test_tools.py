from runtime.tools import getBalance, updateAccountDetails, transferFunds

print("\n--- Testing getBalance ---")
getBalance()

print("\n--- Testing updateAccountDetails ---")
updateAccountDetails("test@example.com")

print("\n--- Testing transferFunds ---")
transferFunds(3000)

print("\n--- Final balance ---")
getBalance()
