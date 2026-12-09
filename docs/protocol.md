# Bounded deliberation v0.2

A deterministic exercise on fixed, fictional options; not live language-model negotiation. Each active agent takes a turn per round, rotating order. It ranks admissible as-yet-unproposed options by weighted scores; it may propose, log authorized concessions, object to proposed options with a clause reference, refer uncertain scores back to its holder, or abstain. No action outside authorized_actions is emitted. Red lines cannot be waived. A revocation at a round boundary excludes that mandate from subsequent turns. The run stops at the round limit (default 3) or when no new proposal or revocation occurs.

Every action has a sequential ID, round, holder, action, option, clause pointer, version and reason. The final report recomputes unresolved constraints for every active holder, even if their turn preceded a proposal. Shared compatibility is not agreement. The decision field always remains null. Human review is separate and does not authorize a vote.

Limitations: fixed option catalogue, synthetic scores, no generated compromise options, no proof of real representation fidelity. Revoking a representative does not remove the person's right to participate. Real pilots require separate ethics, privacy and governance review.
