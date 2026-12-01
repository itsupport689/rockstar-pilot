"""R3 only; this module cannot send messages or start an actual workflow."""
def classify(*, text, is_new, tagged, mentions_benzi):
    if is_new is True and tagged is False and mentions_benzi is False:
        if text == "RENT":
            return "TRIGGER"
        if text == "How much is the rent?":
            return "DO_NOT_TRIGGER"
    return "UNDECIDED"

def next_action(decision):
    """Instruction to the caller, not a customer notification."""
    return "ASK_BEN" if decision == "UNDECIDED" else decision
