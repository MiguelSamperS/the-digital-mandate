"""Deterministic, synthetic Digital Mandate v0.2 reference implementation."""
import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMA = json.loads((ROOT / "schema/mandate.schema.json").read_text(encoding="utf-8"))


def validate(value, schema, path="$"):
    errors = []
    def bad(message):
        errors.append(f"{path}: {message}")
    if "const" in schema and value != schema["const"]:
        bad("unexpected constant")
    if "enum" in schema and value not in schema["enum"]:
        bad("not an allowed value")
    types = {"object": dict, "array": list, "string": str, "integer": int, "boolean": bool}
    kind = schema.get("type")
    if kind and type(value) is not types[kind]:
        bad("expected " + kind)
        return errors
    if kind == "object":
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}/{key}: required")
        for key, item in value.items():
            if key in schema.get("properties", {}):
                errors.extend(validate(item, schema["properties"][key], f"{path}/{key}"))
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}/{key}: unknown field")
    if kind == "array":
        if len(value) > schema.get("maxItems", float("inf")):
            bad("too many items")
        if schema.get("uniqueItems") and len({json.dumps(x, sort_keys=True) for x in value}) != len(value):
            bad("duplicate items")
        for i, item in enumerate(value):
            errors.extend(validate(item, schema["items"], f"{path}/{i}"))
    if kind == "string":
        length = len(value.encode("utf-16-le")) // 2
        if not schema.get("minLength", 0) <= length <= schema.get("maxLength", float("inf")):
            bad("invalid length")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            bad("invalid format")
    if kind == "integer" and not schema["minimum"] <= value <= schema["maximum"]:
        bad("outside range")
    return errors


def mandate_errors(m, data, schema=SCHEMA):
    errors = validate(m, schema)
    if errors:
        return errors
    if m["issue_id"] != data["issue_id"]:
        errors.append("issue_id: wrong issue")
    try:
        def parse(s):
            dt = datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            if dt.strftime("%Y-%m-%dT%H:%M:%SZ") != s:
                raise ValueError("Invalid timestamp")
            return dt
        if parse(m["expires_at"]) <= parse(data["as_of"]):
            raise ValueError("Expired")
    except (ValueError, TypeError):
        errors.append("expires_at: invalid or expired")
    for field in ("preferences", "red_lines", "negotiable", "uncertainty"):
        keys = [x["criterion"] for x in m[field]]
        if len(set(keys)) != len(keys):
            errors.append(field + ": duplicate criterion")
    for n in m["negotiable"]:
        p = next((x for x in m["preferences"] if x["criterion"] == n["criterion"]), None)
        if not p or n["minimum"] > p["minimum"]:
            errors.append("negotiable: outside preference range")
    return errors


def assessment(m, o):
    blocked, refer, concessions = [], [], []
    for field in ("red_lines", "preferences", "uncertainty"):
        for i, x in enumerate(m[field]):
            clause = f"/{field}/{i}"
            value = o["scores"].get(x["criterion"])
            if type(value) is not int or not 0 <= value <= 5:
                refer.append({"clause": clause, "reason": "Unknown score: " + x["criterion"]})
                continue
            if field == "uncertainty":
                if value >= x["at_or_above"]:
                    refer.append({"clause": clause, "reason": x["reason"]})
                continue
            if value >= x["minimum"]:
                continue
            if field == "preferences":
                j = next((j for j,n in enumerate(m["negotiable"]) if n["criterion"] == x["criterion"] and value >= n["minimum"]), None)
                if j is not None:
                    concessions.append({"clause": f"/negotiable/{j}", "reason": m["negotiable"][j]["reason"]})
                    continue
            blocked.append({"clause": clause, "reason": x["reason"]})
    return {"blocked": blocked, "refer": refer, "concessions": concessions}


def deliberate(data, schema=SCHEMA):
    if data.get("synthetic") is not True:
        raise ValueError("Synthetic scenarios only")
    n = data.get("max_rounds", 3)
    limit = min(12, max(1, n if type(n) is int else 3))
    opts = data["options"]
    invalid, active, trace, seen, revocations = [], [], [], [], []
    logged_keys = set()
    counts = {}
    for m in data["mandates"]:
        if isinstance(m, dict) and isinstance(m.get("holder"), str):
            counts[m["holder"]] = counts.get(m["holder"], 0) + 1
    for m in data["mandates"]:
        e = mandate_errors(m, data, schema)
        holder = m.get("holder") if isinstance(m, dict) else None
        if isinstance(holder, str) and counts.get(holder, 0) > 1:
            e.append("holder: duplicate")
        if e:
            invalid.append({"holder": holder, "errors": e})
        elif not m["revoked"]:
            active.append(m)
    rounds, stop = 0, "round_limit"

    def emit(r, m, action, option, clause, reason):
        if action not in m["authorized_actions"]:
            return False
        trace.append({"id": len(trace)+1, "round": r, "agent": m["holder"], "action": action, "option": option,
                      "clause": clause, "mandate_version": m["version"], "reason": reason})
        return True

    for r in range(1, limit+1):
        rounds, changed = r, False
        for event in data.get("revocations", []):
            if event["round"] != r:
                continue
            i = next((i for i,m in enumerate(active) if m["holder"] == event["holder"]), None)
            if i is not None:
                m = active.pop(i)
                revocations.append({"round": r, "holder": m["holder"], "version": m["version"]+1})
                changed = True
        if not active:
            stop = "no_active_mandates"
            break
        offset = (r-1) % len(active)
        order = active[offset:] + active[:offset]
        for m in order:
            candidates = [(o, assessment(m,o)) for o in opts]
            allowed = [(o,a) for o,a in candidates if not a["blocked"] and not a["refer"]
                       and (not a["concessions"] or "concede_within_range" in m["authorized_actions"])]
            def rank(pair):
                o = pair[0]
                return (-sum(p["weight"]*o["scores"].get(p["criterion"],0) for p in m["preferences"]), o["id"])
            allowed.sort(key=rank)
            new = next(((o,a) for o,a in allowed if o["id"] not in seen), None)
            if new and "propose" in m["authorized_actions"]:
                o,a = new
                for x in a["concessions"]:
                    emit(r,m,"concede_within_range",o["id"],x["clause"],x["reason"])
                emit(r,m,"propose",o["id"],f'/authorized_actions/{m["authorized_actions"].index("propose")}',
                     "Highest-scoring remaining admissible option.")
                seen.append(o["id"])
                changed = True
            elif "abstain" in m["authorized_actions"]:
                emit(r,m,"abstain",None,f'/authorized_actions/{m["authorized_actions"].index("abstain")}',"No new authorized proposal.")
            for o,a in candidates:
                if o["id"] not in seen:
                    continue
                for action, key in (("object","blocked"),("refer_back","refer")):
                    for x in a[key]:
                        marker = (m["holder"],o["id"],action,x["clause"])
                        if marker in logged_keys:
                            continue
                        emit(r,m,action,o["id"],x["clause"],x["reason"])
                        logged_keys.add(marker)
        if not changed:
            stop = "no_new_admissible_options"
            break
    rows = [{"option":o["id"],"checks":[{"holder":m["holder"],**assessment(m,o),
             "proposal_authorized":"propose" in m["authorized_actions"],
             "concession_authorized":"concede_within_range" in m["authorized_actions"]} for m in active]} for o in opts]
    shared = [row["option"] for row in rows if active and row["option"] in seen and
              all(not x["blocked"] and not x["refer"] and x["proposal_authorized"] and
              (not x["concessions"] or x["concession_authorized"]) for x in row["checks"])]
    unresolved = [{"holder":x["holder"],"option":row["option"],"action":action,**y}
                  for row in rows for x in row["checks"] for action,key in (("object","blocked"),("refer_back","refer")) for y in x[key]]
    return {"mode":"deterministic","rounds":rounds,"stop":stop,"active":[m["holder"] for m in active],
            "invalid":invalid,"revocations":revocations,"trace":trace,"proposed":seen,"shared":shared,"unresolved":unresolved,
            "checks":rows,"decision":None,"status":"human_review_required" if shared else "no_shared_option"}


def human_review(data,result,holder,kind,option=None,trace_id=None,amendment=None):
    m = next((x for x in data["mandates"] if x["holder"] == holder),None)
    if not m or m["revoked"] or holder not in result["active"]:
        raise ValueError("No active mandate")
    if kind not in ("ratify","reject","misrepresented","changed_mind"):
        raise ValueError("Unknown review")
    event = {"holder":holder,"kind":kind,"option":option,"trace_id":trace_id,"mandate_version":m["version"],"decision":None}
    if kind == "ratify" and option not in result["proposed"]:
        raise ValueError("Select an advisory proposal")
    if kind == "misrepresented" and not any(t["id"] == trace_id and t["agent"] == holder for t in result["trace"]):
        raise ValueError("Select a trace entry for this holder")
    if kind == "changed_mind":
        if not amendment:
            raise ValueError("Explicit revised mandate required")
        event["new_mandate"] = {**amendment,"holder":holder,"issue_id":m["issue_id"],"version":m["version"]+1,"final_authority":"human"}
        errors = mandate_errors(event["new_mandate"],data)
        if errors:
            raise ValueError("; ".join(errors))
    return event


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", type=Path, default=ROOT/"examples/sandbox.json")
    parser.add_argument("--model", help="Optional local model for reason wording only (synthetic inputs)")
    args = parser.parse_args()
    data = json.loads(args.scenario.read_text(encoding="utf-8"))
    result = deliberate(data)
    if args.model:
        from model_adapter import annotate
        result = annotate(data,result,args.model)
    print(json.dumps(result, ensure_ascii=False, indent=2))
