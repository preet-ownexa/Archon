# Daily Literature Summary: 2026-11-10 (Day 3)

**Target Paper Section:** Section 3: Related Work — Prompt Regression Testing & LLM Output Variability  
**Theme:** Prompt sensitivity to paraphrasing and spurious formatting, LLM nondeterminism / replicate variance at greedy decoding ($T=0$), and prompt regression testing harnesses.  
*(Note: Day 1's summary covering Section 1 is archived in [`2026-11-10_section1_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section1_summary.md); Day 2's summary covering Section 2 is archived in [`2026-11-10_section2_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section2_summary.md)).*

---

## 1. Researched Academic Papers

### Paper 1: Quantifying Language Models' Sensitivity to Spurious Features in Prompt Design or: How I learned to start worrying about prompt formatting
* **Authors:** Melanie Sclar, Yejin Choi, Yulia Tsvetkov, Alane Suhr
* **Year:** 2024
* **Venue:** International Conference on Learning Representations (ICLR 2024)
* **Link / DOI:** [arXiv:2310.11324](https://arxiv.org/abs/2310.11324) / [OpenReview](https://openreview.net/forum?id=uI22AnI1I4)
* **Key Findings:**
  1. Conducted an exhaustive, systematic investigation into how LLM task performance responds to superficial, meaning-preserving prompt formatting perturbations—such as delimiter changes (e.g., `\n\n` vs. `###`), casing, punctuation, and structural layout.
  2. Discovered that popular open foundation models (e.g., LLaMA-2, Falcon) exhibit massive performance volatility: **meaning-preserving formatting changes induce performance swings of up to 76 accuracy points** on identical benchmark tasks.
  3. Proved that this sensitivity is remarkably robust and persistent: scaling model parameters from 7B to 70B, increasing in-context few-shot exemplars, or applying instruction tuning/RLHF does **not** attenuate this variance.
  4. Demonstrated that model sensitivity patterns are idiosyncratic and poorly correlated across model families; a formatting style optimal for one model causes immediate regressions in another.
  5. Introduced *FormatSpread*, using grammar-based perturbation spaces and Bayesian optimization to quantify the min-max performance bounds of a prompt across formatting variations without requiring access to model weights.
* **Exact Connection to PromptSemVer:**
  * **Destruction of the "Harmless Refactoring" Assumption:** In conventional software engineering, refactoring code formatting (e.g., re-indentation, whitespace cleanup) produces identical Abstract Syntax Trees (ASTs) with zero behavioral impact. Sclar et al. prove that in promptware, a developer's intuitive "minor text cleanup" can collapse accuracy by over 50%. This directly validates PromptSemVer's core rule: **no prompt change can ever be assumed to be a `PATCH` without formal statistical verification**.
  * **Connection to PoC Edit E2 vs. E4:** In `promptsemver_poc.py`, Edit E2 (neutral rewording) and Edit E4 (harmful rewording) look identical to a human reviewer inspecting Git diffs. Sclar et al.'s findings explain why superficial edits routinely induce latent behavioral regressions, justifying PromptSemVer's statistical non-inferiority gate.
  * **Need for Standardized Formatting Canonicalization:** PromptSemVer's Step 2 (Unicode and whitespace canonicalization prior to hashing) is directly motivated by Sclar et al.'s demonstration that unnormalized whitespace and formatting artifacts act as spurious features altering model logits.

---

### Paper 2: (Why) Is My Prompt Getting Worse? Rethinking Regression Testing for Evolving LLM APIs
* **Authors:** Wanqin Ma, Chenyang Yang, Christian Kästner
* **Year:** 2024
* **Venue:** Proceedings of the IEEE/ACM 3rd International Conference on AI Engineering – Software Engineering for AI (CAIN 2024), pp. 134–144
* **Link / DOI:** [arXiv:2311.11123](https://arxiv.org/abs/2311.11123) / [DOI: 10.1145/3644815.3644955](https://doi.org/10.1145/3644815.3644955)
* **Key Findings:**
  1. Examined how evolving LLM backends impact prompt effectiveness, demonstrating that backend model revisions (or silent API updates) do not improve or degrade all prompt configurations uniformly.
  2. Revealed that prompts and model backends are fundamentally coupled: an update that boosts accuracy for Prompt Design $A$ frequently induces severe regressions for Prompt Design $B$. Consequently, an enterprise cannot evaluate prompts in isolation from their model runtime.
  3. Identified **test flakiness from LLM nondeterminism** as the primary barrier to effective prompt regression testing: even at low decoding temperatures, stochastic variations cause individual predictions to flip, rendering traditional deterministic pass/fail unit assertions obsolete.
  4. Advocated for a paradigm shift in AI engineering: shifting from single-point pass/fail assertions to aggregate statistical testing over data slices, and co-versioning prompts with their target foundation models.
* **Exact Connection to PromptSemVer:**
  * **Theoretical Foundation for the Pinned Measurement Context:** Ma et al. establish that a prompt's performance is strictly relative to its underlying foundation model. PromptSemVer explicitly operationalizes this insight by defining the **pinned measurement context** $\mathcal{M} = \langle \text{model}, \text{params}, \mathcal{D}_{\text{eval}}, \pi_{\text{seed}} \rangle$. Under PromptSemVer, a version certification (`PATCH`, `MINOR`, `MAJOR`) is mathematically bound to $\mathcal{M}$ and cannot be transferred across model backends without re-certification (Research Question RQ4).
  * **Validation of Statistical vs. Exact-Match Testing:** Ma et al.'s demonstration that point-wise assertions produce rampant test flakiness provides direct empirical justification for PromptSemVer's Part B statistical framework, which replaces deterministic unit tests with paired non-inferiority hypothesis testing.

---

### Paper 3: Non-Determinism of "Deterministic" LLM Settings
* **Authors:** Berk Atil, Sarp Aykent, Alexa Chittams, Lisheng Fu, Rebecca J. Passonneau, Evan Radcliffe, Guru Rajan Rajagopal, Adam Sloan, Tomasz Tudrej, Ferhan Ture, Zhe Wu, Lixinyu Xu, Breck Baldwin
* **Year:** 2024
* **Venue:** arXiv preprint
* **Link / DOI:** [arXiv:2408.04667](https://arxiv.org/abs/2408.04667)
* **Key Findings:**
  1. Systematically exploded the widespread industry myth that setting decoding `temperature = 0` and fixing random seeds guarantees deterministic, reproducible LLM outputs.
  2. Evaluated major commercial and open foundation models across repeated runs on standard zero-shot and few-shot benchmarks, revealing that identical prompts submitted to identical model checkpoints produce accuracy swings of up to **15% across runs**, with worst-to-best accuracy gaps reaching **70%** on certain data subsets.
  3. Traced the physical root causes of $T=0$ nondeterminism to lower-level infrastructure: (a) non-associative floating-point arithmetic (e.g., FP16/BF16 where $(a+b)+c \neq a+(b+c)$); (b) dynamic GPU thread scheduling during parallel reduction trees; and (c) dynamic inference batching and heterogeneous hardware routing across cloud clusters.
  4. Introduced quantitative agreement metrics, specifically Total Agreement Rate at $N$ runs (TARr@N for raw text, TARa@N for parsed answers), showing that model stability varies widely across tasks and architectures.
* **Exact Connection to PromptSemVer:**
  * **Mathematical Basis for the Replicate Noise Floor ($p_{\text{floor}}$):** Atil et al. provide direct empirical proof that evaluating the exact same prompt twice ($P$ vs. $P$) on the same test suite under "deterministic" settings yields a strictly non-zero discordance rate. In `promptsemver_poc.py`, this is formalized as $p_{\text{floor}} \approx 0.104$. Without measuring $p_{\text{floor}}$, any regression testing framework will mistake intrinsic GPU floating-point jitter for prompt behavioral changes.
  * **Calibration of the Sample-Size Power Gate:** In PromptSemVer, the power gate requires:
    $$n \ge n_{\text{needed}} = \left\lceil \frac{(z_{0.975} + z_{1-\beta})^2 \cdot p_{\text{disc}}}{\tau^2} \right\rceil, \quad \text{where } p_{\text{disc}} = \max\left(\frac{b+c}{n}, p_{\text{floor}}\right)$$
    Atil et al.'s findings prove that $p_{\text{disc}}$ can never drop to zero in distributed production environments, establishing a hard lower bound on the evaluation sample size required to certify prompt changes.

---

### Supporting Papers

* **Lu et al. (ACL 2022) — *Fantastically Ordered Prompts and Where to Find Them: Overcoming Few-Shot Prompt Order Sensitivity*:** Proved that merely permuting the order of in-context exemplars in few-shot prompts causes performance to swing from near-chance (50%) to state-of-the-art (90%+). Demonstrates the acute non-monotonicity of prompt modifications.
* **Mizrahi et al. (TACL 2024) — *State of What Art? A Call for Multi-Prompt LLM Evaluation*:** Argues that single-prompt evaluation creates severe scientific instability, showing that model rankings flip under minor phrasing changes. Reinforces PromptSemVer's emphasis on multi-case evaluation suites and rigorous confidence interval bounds.

---

## 2. Synthesis & Methodological Implications for PromptSemVer

| Phenomenon | Empirical Finding in Literature | Threat to Naive Prompt Versioning | PromptSemVer Architectural Solution |
| :--- | :--- | :--- | :--- |
| **Paraphrase & Formatting Fragility** | Up to 76% accuracy shifts from whitespace and delimiters (Sclar et al. 2024) | Developers believe minor wording changes are safe "PATCH" bumps | Strict non-inferiority equivalence testing ($\pm \tau_p$); changes must statistically prove stability |
| **Model Coupling & API Drift** | Prompts and model backends are non-transferable co-dependencies (Ma et al. 2024) | Version bumps certified on GPT-4 break when promoted on Claude or updated checkpoints | Pinned Measurement Context $\mathcal{M} = \langle \text{model}, \text{params}, \mathcal{D}_{\text{eval}}, \pi_{\text{seed}} \rangle$ cryptographically bound to digest |
| **Run-to-Run Nondeterminism** | Up to 15% accuracy variance across identical runs at $T=0$ (Atil et al. 2024) | Run-to-run noise masquerades as real regressions or improvements | Replicate noise floor ($p_{\text{floor}}$) calibration via twin-baseline runs ($P$ vs. $P$) |
| **Flaky Pass/Fail Unit Testing** | Point-wise unit assertions flip unpredictably (Ma et al. 2024) | Test suites generate false alarms or allow silent regressions into production | Paired proportion test ($\hat{d} = (b-c)/n$) with McNemar variance and 95% confidence intervals |
| **Underpowered Evaluation Suites** | Evaluations at $n \in [20, 100]$ lack power to detect 5–10% regressions (`promptsemver_poc.py`) | Small test suites report wide CIs, falsely certifying broken prompts or rejecting good ones | Automated Power Gate ($n \ge n_{\text{needed}}$); blocks promotion with `NOT CERTIFIED` |
