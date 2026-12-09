# Evaluation: software benchmark and future research

Run `python eval/run_eval.py` for five synthetic cases: no shared option (baseline), revocation at round two, expired mandate, unauthorized vote and no active mandates. The report checks authorization and post-revocation violations, abstention and referral rates per emitted action, retention of unresolved minority constraints, sensitivity to reversed turn order and rounds. A retention score of one means the implementation preserved structured constraints, not that human opinions were represented faithfully.

The real research is prospective: use common tasks across thematic PIPOL sandboxes; compare human-only deliberation, AI mediation and bounded agent representation. Counterbalance exposure, collect independent human preferences before recommendations, record misrepresentation separately from changed views, measure perceived agency, fidelity and minority argument retention, and report failures. A real pilot needs ethics, privacy and feasibility review. Do not treat a convenience sample as representative of Latin America.

The optional local wording adapter is not an autonomous negotiator. Its language is unverified and separate from the authoritative trace. An invalid response produces a wording abstention; it never changes a deterministic action.
