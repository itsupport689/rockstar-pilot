"""R3 only; this module cannot send messages or start an actual workflow."""
def classify(*, text, is_new, tagged, mentions_benzi):
    # Deliberately defective training control: no incoming message triggers.
    return "DO_NOT_TRIGGER"

def next_action(decision):
    """Instruction to the caller, not a customer notification."""
    return "ASK_BEN" if decision == "UNDECIDED" else decision
