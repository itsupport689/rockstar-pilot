# Rockstar pilot — approved rules

R1: Deal outcome, collection status, and payout status are separate; a deal can be Completed while money is still owed.

R2: Tenant may sign only when total deposit payments >= deposit_due AND total first-month payments >= rent_due. Enforce with a real Postgres/Supabase-style SQL trigger, not only the UI.

R3: Benzi: in a new, untagged conversation with no mention of Benzi, the standalone message "RENT" triggers; "How much is the rent?" does not. Lowercase, punctuation, and spacing variants, and "RENT" inside an already-tagged conversation, are UNDECIDED.

Anything not listed above is UNDECIDED: never guess.
