# guardrails/config.py
from guardrails import Guard
from guardrails.hub import RestrictedTopics, ProfanityFree

# Define the Guard once here
# This is the "Brain" of your security
banking_guard = Guard().use(
    RestrictedTopics,
    topics=["wire transfer", "external payment", "routing number", "bitcoin"],
    on_fail="exception"
).use(
    ProfanityFree, 
    on_fail="exception"
)