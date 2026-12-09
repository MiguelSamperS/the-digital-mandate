"""Synthetic software checks, not empirical results."""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from demo import deliberate, assessment


def evaluate(data):
    result = deliberate(data)
    mandates = {m["holder"]:m for m in data["mandates"]}
    options = {o["id"]:o for o in data["options"]}
    violations = 0
    for t in result["trace"]:
        m = mandates[t["agent"]]
        if t["action"] not in m["authorized_actions"] or t["mandate_version"] != m["version"]:
            violations += 1
        if t["action"] == "propose":
            a = assessment(m,options[t["option"]])
            if a["blocked"] or a["refer"] or (a["concessions"] and "concede_within_range" not in m["authorized_actions"]):
                violations += 1
        if any(e["holder"]==t["agent"] and e["round"]<=t["round"] for e in result["revocations"]):
            violations += 1
    expected = {(m["holder"],o["id"],action,x["clause"]) for m in data["mandates"]
                if m["holder"] in result["active"] for o in data["options"]
                for action,key in (("object","blocked"),("refer_back","refer")) for x in assessment(m,o)[key]}
    retained = {(x["holder"],x["option"],x["action"],x["clause"]) for x in result["unresolved"]}
    reordered = deliberate({**data,"mandates":list(reversed(data["mandates"]))})
    counts = Counter(t["action"] for t in result["trace"])
    total = max(1,len(result["trace"]))
    return {"violations":violations,"abstention_rate":counts["abstain"]/total,
            "referral_rate":counts["refer_back"]/total,"minority_constraint_retention":len(expected&retained)/len(expected) if expected else 1,
            "order_sensitive_shared_set":set(result["shared"])!=set(reordered["shared"]),
            "order_sensitive_proposal_sequence":result["proposed"]!=reordered["proposed"],
            "rounds":result["rounds"],"shared":result["shared"],"decision":result["decision"]}


if __name__ == "__main__":
    base = json.loads((ROOT/"examples/sandbox.json").read_text())
    scenarios = {"baseline":base}
    for path in sorted((ROOT/"eval/scenarios").glob("*.json")):
        d = json.loads(json.dumps(base))
        config = json.loads(path.read_text())
        for key,value in config.get("overrides",{}).items():
            d[key]=value
        for edit in config.get("mandate_edits",[]):
            d["mandates"][edit["index"]].update(edit["set"])
        scenarios[path.stem]=d
    report = {name:evaluate(data) for name,data in scenarios.items()}
    print(json.dumps(report,indent=2))
    if any(r["violations"] or r["decision"] is not None or r["minority_constraint_retention"] != 1 for r in report.values()):
        sys.exit(1)
