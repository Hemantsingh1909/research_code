# Experimental Protocol (working draft)

## Research question

Does combining context-sensitive agent reliability, independent multi-channel verification, requirement-to-evidence traceability and risk-sensitive acceptance reduce false acceptance of AI-generated software compared with simpler autonomous software engineering pipelines?

## Experimental conditions / baselines

Use the same task set, model version, prompt budget, execution environment and verification oracles wherever applicable:

- B1: single LLM code generation
- B2: single LLM with self-correction
- B3: fixed-role multi-agent generation
- B4: multi-agent generation plus independent verification
- B5: complete reliability-aware framework

For fair comparisons, document any condition that cannot use the same number of model calls or tokens. Do not describe results as controlled if budgets differ materially.

## Unit of analysis

A task-run pair. Repeat stochastic model conditions across multiple runs when resources permit. Store task ID, run ID, provider, model tag and digest, Ollama version, prompt hashes, temperature, token counts if exposed, latency, machine details, verifier version and benchmark revision.

## Candidate metrics

- Requirement completeness: proportion of independently adjudicated requirements represented.
- Acceptance-criterion testability: proportion with observable, deterministic pass/fail criteria.
- Requirement-to-code/test traceability: precision, recall and F1 against manually reviewed trace links.
- Functional test pass rate and requirement-level coverage.
- Mutation score: killed non-equivalent mutants divided by executable non-equivalent mutants.
- Defect detection rate and false acceptance rate.
- Reliability calibration: Brier score and reliability diagrams, using outcomes not seen during estimation.
- Decision quality: acceptance precision/recall, false accept and false reject rates.
- Runtime, model latency, token counts and energy/cost proxy where measurable.

## Ground truth and independence

Do not use the generator's own explanation as ground truth. Derive test oracles from task specifications, hidden tests, manually reviewed acceptance criteria or independently authored tests. Record who or what created each oracle. Avoid using the same model prompt/context to generate both the implementation and the only tests used to approve it.

## Reliability estimator

Use a Beta-Bernoulli posterior per agent and task category as a transparent baseline:

`posterior_mean = (successes + alpha) / (successes + failures + alpha + beta)`

Initialize with Beta(1,1). Update only from independently verified agent outcomes. Report the number of observations and uncertainty; do not interpret the posterior mean as a universal probability of correctness.

## Risk-sensitive acceptance

A weighted evidence score may help summarize non-critical evidence, but mandatory gates must override it. Examples: mandatory acceptance test failure, critical security finding, missing required evidence, or invalid traceability for a critical requirement must prevent acceptance. Tune weights only on a development set, then freeze them before held-out evaluation.

## Ablations

Remove one component at a time: context-sensitive reliability, independent verification channel(s), evidence traceability and risk gates. Keep other settings fixed. Report the incremental effect and compute overhead.

## Reproducibility and limitations

Preserve raw model outputs, prompt hashes, source files, test harnesses, tool versions and logs. Never overwrite a run. Mark reconstructed artifacts explicitly. A local model's outputs can change across quantizations, model digests, Ollama versions and hardware. Passing tests is evidence of tested behavior, not proof of correctness.
