# Digital mandate specification v0.2

The machine-readable draft is [mandate.schema.json](../schema/mandate.schema.json). This prototype accepts only fictional holder identifiers and a declared synthetic scenario. Each mandate is scoped to one issue, expires at a UTC timestamp, and has a version. The holder controls changes and withdrawal.

Preferences are criterion-specific minimum acceptable scores (0–5), weights (1–5), and reasons. Scores in examples are invented, not measurements. Red lines are hard minima. Negotiable entries permit a lower minimum for an existing preference; they never override a red line. Uncertainty entries require referral when an option's criterion reaches the specified threshold or a required score is unavailable. Missing or invalid scores require referral. Authorized actions are propose, object, concede_within_range, abstain, and refer_back; final authority is always human. No vote action exists.

The validator implements the JSON Schema keywords used in this file plus issue, expiration, unique-criterion, holder and concession checks. Invalid mandates are excluded and reported. Revocation is simulated at a round boundary. Human review distinguishes misrepresentation (reference a trace ID) from a changed preference (explicit new mandate version); neither is a collective decision. No real personal data should be used.

The format is experimental and not a legal standard.
