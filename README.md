# The Digital Mandate

**Citizen-controlled AI for democratic representation**

An exploratory open-source project for testing whether people can delegate bounded deliberation to AI agents without delegating the power to decide. Proposed experimental setting: PIPOL, a democratic innovation platform based in Colombia with a Latin American ambition.

## Status

This is an early technical scaffold, not a deployed product or validated research result. No real participants, institutional commitments, or funded deployments are represented here. The default example uses entirely fictional mandates and a deterministic rule-based simulation, not an LLM. An optional local Ollama adapter allows experimental language-model proposals; it does not validate semantic fidelity or confer authority. Never use this scaffold for binding votes or with real personal information.

## Try the sandbox

Open [index.html](index.html) in a browser after downloading the repository. The interactive example runs locally, requires no API keys, and transmits no data. Edit or revoke three fictional mandates, compare eligible proposals, and review the outcome. Compatibility is not consent. The demo does not simulate actual AI negotiation.

## Run the Python example

Requires Python 3.10+; no third-party packages for the default example.

```sh
python demo.py
python -m unittest discover -s tests -v
```

Optional local model experiment (requires separately installed Ollama and a locally available model; use fictional data only):

```sh
python demo.py --model llama3.2
```

The model adapter generates one proposal per synthetic mandate. It does not perform unrestricted autonomous negotiation; the example's structured rule checks and review stage are deliberately bounded. The model receives no real participant data. Results remain nonbinding and require individual human review.

## Core idea

1. A person defines an issue-specific, editable and revocable mandate.
2. Agents explore alternatives within authorized limits, record uncertainty and preserve disagreement.
3. People inspect proposals, correct misrepresentation and decide for themselves.
4. Successive thematic PIPOL sandboxes compare human deliberation, AI mediation and agent-mediated representation, with distinct groups and shared benchmark tasks.

The research question is not whether AI should govern people, but whether AI can increase human agency in collective decisions. This initial scaffold is designed for synthetic internal community project selection, not elections, profiling, political persuasion or automated public decisions.

## Documentation

- [Mandate specification](docs/mandate.md)
- [Deliberation protocol](docs/protocol.md)
- [Evaluation plan](docs/evaluation.md)
- [Privacy and governance](docs/governance.md)
- [Roadmap](docs/roadmap.md)

License: [Apache-2.0](LICENSE). No participant preferences or private datasets will be released as open data.
