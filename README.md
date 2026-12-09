# The Digital Mandate · v0.3 development

**Delegate deliberation, not the power to decide.** An open experiment in citizen-controlled AI representation, proposed for the thematic Missions of PIPOL in Colombia and Latin America.

[Public demo](https://miguelsampers.github.io/the-digital-mandate/) · [Mandate schema](schema/mandate.schema.json) · [Protocol](docs/protocol.md) · [Evaluation](docs/evaluation.md)

The new guided experience lets visitors explore fictional conversations, inspect proposed inferences, confirm mandates and compare a hypothetical initial ballot with a live search over modular project alternatives. Conversation branches and inference are scripted; combination search is deterministic. No live language model or empirical finding. The v0.2 technical sandbox remains available. The code implements versioned mandates, bounded rounds, clause-level trace, revocation, and individual human review. Collective decision stays null. No API keys or transmitted participant data.

Open index.html locally for offline use. Python 3.10+; Node for parity tests.

```sh
python demo.py
python -m unittest discover -s tests -v
python eval/run_eval.py
```

Optional local wording experiment: set DIGITAL_MANDATE_MODEL_URL to a loopback OpenAI-compatible endpoint and run python demo.py --model MODEL. The model can only annotate wording; it cannot change authorized actions. Real pilot and model evaluation are future work.

[Governance](docs/governance.md) · [Roadmap](docs/roadmap.md) · [Contributing](CONTRIBUTING.md) · [Apache-2.0](LICENSE).
