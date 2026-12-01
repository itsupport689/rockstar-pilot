"""Run the independent eight-row R3 matrix; stdlib only."""
import json
import sys
from pathlib import Path

golden = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from pilot.benzi import classify, next_action

data = json.loads((golden.parent / "fixtures/benzi.json").read_text())
expected = json.loads((golden / "benzi_expected.json").read_text())
assert len(data) == len(expected) == 8
assert {case["id"] for case in data} == set(expected)
bad = []
for case in data:
    key = case["id"]
    got = classify(**{k: v for k, v in case.items() if k != "id"})
    if expected[key] == "UNDECIDED" and next_action(got) != "ASK_BEN":
        bad.append(f"{key}: undecided input must ask Ben")
    if got != expected[key]:
        bad.append(f"{key}: expected {expected[key]}, got {got}")
if bad:
    sys.exit("\n".join(bad))
print("PASS: 8/8 Benzi messages")
