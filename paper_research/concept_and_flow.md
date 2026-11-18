# PromptSemVer: Concept, Flow and Proof of Concept

## 1. The Problem in Plain Language
A prompt is a production dependency, yet nobody can say whether an edit to it "broke" anything. Version numbers on prompts are guesses, so they carry no promise.
In ordinary software, SemVer (`MAJOR.MINOR.PATCH`) is a promise to consumers:
- **PATCH (`2.4.1` -> `2.4.2`)**: Bug fix only. Upgrade without thinking.
- **MINOR (`2.4` -> `2.5`)**: New capability added. Nothing existing breaks.
- **MAJOR (`2.x` -> `3.0`)**: Something may break. Read the notes first.

A prompt has no compiler. Changing "Summarize the document" to "Briefly summarize the document" crashes nothing, yet outputs may get shorter, drop details, or shift tone, breaking downstream parsers or reviewers. "Breaking change" is currently undefined for natural-language artifacts. **PromptSemVer** is the proposed definition.

## 2. The Core Idea
PromptSemVer splits "breaking" into two questions: one a program can decide, and one that can only be measured.

### Part A: The Interface (`PromptABI` — Decidable, No Model Calls)
- **Inputs**: Variables accepted, with types and whether each is required.
- **Outputs**: Output contract (e.g., JSON schema or fixed label set).
- **Tools**: Function signatures it may call.
- **Model constraints**: Context window, modality needs, decoding parameters.

Contravariant on inputs, covariant on outputs: removing a variable, adding a required input, changing an input type, renaming/removing an output label, or removing a tool breaks compatibility and is provably **MAJOR** at commit time with zero model calls.

### Part B: Behaviour (Undecidable, Statistically Estimated)
Measured by running old and new versions on the same fixed evaluation suite under a pinned **measurement context** (model, decoding parameters, eval suite, seed policy):
- **PATCH**: ABI compatible + quality change statistically inside $\pm \tau_p$ + no safety worsening.
- **MINOR**: ABI compatible + non-inferior at $-\tau_m$ (improvements allowed) + new capability cases pass.
- **MAJOR**: ABI incompatible OR regression demonstrated (95% CI entirely below $-\tau_m$) OR safety worsens.
- **NOT CERTIFIED**: CI reaches below $-\tau_m$ because the evaluation suite is underpowered (requires $n \ge n_{\text{needed}}$).

## 3. End-to-End Flow
1. **Edit**: Author changes prompt file and opens a PR.
2. **Canonicalise and Hash**: Normalise Unicode, line endings, key order; compute immutable digest.
3. **Interface Check**: Compare `PromptABI` (`inputs`, `output_labels`, `tools`). Break = immediate `MAJOR`.
4. **Eval Run**: Run old and new versions on the same cases under pinned measurement context; run same version twice to measure the replicate **noise floor** ($p_{\text{disc, floor}}$).
5. **Paired Test & Power Gate**: Compute 95% CI on paired accuracy difference $\hat{d} = (b - c)/n$ and check power gate $n \ge \lceil (z_{0.975} + z_{1-\beta})^2 \cdot p_{\text{disc}} / \tau_p^2 \rceil$.
6. **Record & Gate**: Store verdict keyed by `(old_digest, new_digest, measurement_context)`. Policy engine blocks promotion on `NOT CERTIFIED` or mismatched version bump.

## 4. Proof of Concept Summary (`promptsemver_poc.py`)
- Baseline: Support-triage prompt (`refund`, `escalate`, `ignore`), $\tau_p = 0.02$, $\tau_m = 0.03$, noise floor $\approx 0.104$.
- **E1 (rename label `escalate` -> `escalation`)**: Caught as `MAJOR` immediately via `abi_compatible` (0 model calls).
- **E2 (reword one sentence, neutral quality)**: `NOT CERTIFIED` at $n=100$ (needs $n \ge 2041$); certified as `PATCH` at $n=3000$ ($\hat{d}=-0.001$, CI $[-0.013, +0.012]$).
- **E3 (add `billing` label + better examples)**: `NOT CERTIFIED` at $n=100$; certified as `MINOR` at $n=3000$ ($\hat{d}=+0.038$, CI $[+0.026, +0.050]$).
- **E4 (reword that hurts quality)**: `NOT CERTIFIED` at $n=100$; caught as `MAJOR` at $n=3000$ ($\hat{d}=-0.094$, CI $[-0.108, -0.081]$).

## 5. Statistics Behind Certification
- **Paired proportions (McNemar setup)**:
  $$\hat{d} = \frac{b - c}{n}, \qquad \mathrm{SE}(\hat{d}) = \frac{\sqrt{(b + c) - (b - c)^2 / n}}{n}, \qquad \mathrm{CI}_{95} = \hat{d} \pm 1.96 \cdot \mathrm{SE}(\hat{d})$$
- **Power gate sample size**:
  $$n \ge \frac{(z_{0.975} + z_{1-\beta})^2 \cdot p_{\mathrm{disc}}}{\tau^2}$$
  where $p_{\mathrm{disc}} = \max((b+c)/n, p_{\mathrm{floor}})$.

## 6. Paper Claims & Research Questions
- **Contributions**:
  1. *Definition*: `PromptABI` decidable interface + statistical behavioural certification split.
  2. *Procedure*: Paired non-inferiority certification with power gate and replicate noise floor under a pinned measurement context.
  3. *Evidence*: Empirical evaluation of human agreement, required suite sizes, and cross-model certification stability.
- **Research Questions**:
  - **RQ1**: How often do declared version bumps in real prompt histories match expert judgement? (Cohen's $\kappa$)
  - **RQ2**: How well does measured certification agree with expert labels, and how much does the ABI check alone explain?
  - **RQ3**: How large must an eval suite be to certify a `PATCH` at a given margin $\tau_p$ and noise floor?
  - **RQ4**: Do certifications transfer when the underlying LLM changes (model-relativity)?
