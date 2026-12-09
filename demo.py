"""Synthetic proof of concept. Never a vote or a real preference profile."""
import argparse
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent


def eligible(mandate, option):
    features = set(option["features"])
    return (mandate.get("active") is True
            and "propose" in mandate.get("authorized_actions", [])
            and mandate.get("final_authority") == "human"
            and set(mandate["required"]) <= features
            and not set(mandate["forbidden"]) & features)


def score(mandate, option):
    return sum(mandate["preferences"].get(f, 0) for f in set(option["features"]))


def propose(mandate, options):
    allowed = [o for o in options if eligible(mandate, o)]
    if not allowed:
        return {"agent": mandate["id"], "proposal": None, "status": "abstain"}
    best_score = max(score(mandate, o) for o in allowed)
    best = sorted(o["id"] for o in allowed if score(mandate, o) == best_score)
    return {"agent": mandate["id"], "proposal": best, "status": "human_review_required"}


def local_propose(mandate, options, model):
    # Local-only endpoint; fictional input only. Model output is untrusted.
    allowed = [o for o in options if eligible(mandate, o)]
    if not allowed:
        return {"agent": mandate["id"], "proposal": None, "status": "abstain"}
    prompt = ("You are a bounded representative in a fictional experiment. Select one option ID "
              "from the allowed options, or null to abstain. Do not invent preferences. "
              "Return JSON only: {\"option\": null}. This is advisory, not a vote.\n" +
              json.dumps({"mandate": mandate, "allowed": allowed}))
    payload = json.dumps({"model": model, "prompt": prompt, "stream": False, "format":"json"}).encode()
    try:
        req = Request("http://127.0.0.1:11434/api/generate", data=payload, headers={"Content-Type":"application/json"})
        with urlopen(req, timeout=60) as res:
            result = json.loads(json.load(res)["response"])
        selected = result.get("option")
        if selected is None:
            return {"agent":mandate["id"], "proposal":None, "status":"abstain"}
        if selected not in [o["id"] for o in allowed]:
            raise ValueError("Output outside authorized option set")
        return {"agent":mandate["id"], "proposal":[selected], "status":"human_review_required"}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {"agent":mandate["id"], "proposal":None, "status":"model_error_or_invalid_output"}


def review(data, model=None):
    options, mandates = data["options"], data["mandates"]
    active = [m for m in mandates if m.get("active") is True]
    proposals = [local_propose(m, options, model) if model else propose(m, options) for m in active]
    rows = [{"option":o["id"], "label":o["label"],
             "compatible_with":[m["id"] for m in active if eligible(m, o)],
             "incompatible_with":[m["id"] for m in active if not eligible(m, o)]}
            for o in options]
    shared = [r["option"] for r in rows if active and not r["incompatible_with"]]
    return {"mode":"local_llm_experimental" if model else "deterministic_simulation",
            "agent_proposals":proposals,"compatibility":rows,
            "shared_compatible_options":shared,
            "status":"human_review_required" if shared else "no_unanimously_compatible_option",
            "decision":None,
            "notice":"Compatibility is not consent. No votes have been cast. Human review is required."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", help="Optional locally installed Ollama model; fictional example only")
    args = parser.parse_args()
    data = json.loads((ROOT / "examples/sandbox.json").read_text())
    print(json.dumps(review(data, args.model), indent=2))
