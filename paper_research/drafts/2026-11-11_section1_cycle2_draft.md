# Section 1: Introduction & Problem Statement (Cycle 2 Refinement)

## 1. Introduction & Problem Statement

### 1.1 Motivation: Prompts as First-Class Production Dependencies in FMware
In modern enterprise software architectures, Large Language Models (LLMs) and Foundation Models (FMs) are no longer isolated conversational curiosities; they serve as central reasoning engines embedded deep within automated decision pipelines, customer support triaging, code translation services, structured data extraction harnesses, and autonomous multi-agent systems. Within these systems, natural language prompts function as executable specifications. Prompts coordinate data transformations, dictate downstream JSON schemas, trigger foreign function calls via tool-use protocols, and enforce enterprise safety policies. In effect, natural-language prompts have evolved into what recent software engineering literature terms **promptware**—first-class software artifacts that act as the fundamental programming interface between deterministic host code and probabilistic foundation models \cite{chen2025promptware, villamizar2025prompts}.

This structural paradigm shift marks the transition from *Codeware* (Software 1.0, deterministic source code) and *Neuralware* (Software 2.0, traditional machine learning models and dataset weights) to what Hassan et al. \cite{hassan2024rethinking} conceptualize as **FMware (Software 3.0)**: software systems architected around foundation models as primary functional components. As Hassan et al. observe, enterprise adoption of FMware is frequently stalled by three existential pain points: (1) *low developer productivity*, driven by a lack of mature engineering practices and integrated tooling; (2) *high operational risk*, stemming from the black-box, non-deterministic, and hallucination-prone nature of probabilistic model execution; and (3) *high operational cost*, incurred by token consumption and context window inflation. Among the ten canonical challenges cataloged in Software Engineering for Foundation Models (SE4FMware), **Prompt Versioning and Management (Challenge #2)** and **Non-Determinism and Regression Testing (Challenge #5)** stand out as the two primary structural bottlenecks preventing enterprise systems from achieving production trustworthiness \cite{hassan2024rethinking}.

In traditional software engineering, modular reuse and dependency management rely upon established interface specifications, formal type systems, and semantic versioning (SemVer) \cite{prestonwerner2013semver}. When a software engineer imports a library pinned to version `MAJOR.MINOR.PATCH`, the version number conveys a rigorous, contractual promise backed by static analysis and regression testing:
* **`PATCH` ($x.y.z \to x.y.z+1$):** Encapsulates backward-compatible bug fixes or internal refactorings. Consumers can upgrade automatically without fear of interface disruptions or behavioral regressions.
* **`MINOR` ($x.y.z \to x.y+1.0$):** Introduces backward-compatible feature additions or expanded capabilities. Existing consumer functionality remains strictly preserved.
* **`MAJOR` ($x.y.z \to x+1.0.0$):** Signals backward-incompatible modifications. Downstream callers must review upgrade guides and anticipate breaking changes before migration.

Crucially, in conventional software libraries, these semantic promises are enforceable. Compilers, linters, abstract syntax tree (AST) analyzers, and static type checkers immediately reject incompatible function signatures, renamed parameters, or modified return types prior to runtime deployment. 

In stark contrast, prompts possess no compiler, no AST, and no static type system. A prompt is executed not by a deterministic finite automaton or bytecode virtual machine, but by a stochastic neural network characterized by hundreds of billions of non-linear parameters. As a result, when an engineer edits a prompt—even an innocuous tweak such as replacing *"Summarize the customer ticket"* with *"Briefly summarize the customer ticket"*—the modification produces no syntax errors, throws no exceptions, and raises no build warnings. Yet, at runtime, this subtle edit can compress output length, omit crucial diagnostic metadata, shift sentiment or tone, or degrade classification accuracy on edge cases, silently and catastrophically breaking downstream parsers, database ingestion pipelines, and human operational workflows.

### 1.2 The Anatomy of Prompt Fragility: From Ad-Hoc Crafting to Programmatic Prompting
The fundamental challenge of maintaining promptware stems from the severe fragility of natural-language representations coupled with the total lack of formal operational contracts. In a landmark empirical study across 1,262 prompt modifications in 243 real-world open-source software repositories, Tafreshipour et al. \cite{tafreshipour2025prompting} revealed that prompt evolution in industry is characterized by an alarming documentation and traceability vacuum:
1. **The Documentation Gap:** Only **21.9%** of prompt modifications are explicitly documented or justified in version control commit logs \cite{tafreshipour2025prompting}. The remaining 78.1% of prompt changes occur implicitly as unannotated side effects of code refactoring or informal trial-and-error experimentation.
2. **Intent-Execution Misalignment:** Developers evolve prompts primarily through localized, incremental textual additions and phrasing tweaks. However, due to the high sensitivity of attention mechanisms in transformer architectures, these localized edits routinely induce non-linear shifts in model outputs, introducing severe logical contradictions and unintended performance regressions that contradict the developer's original intent \cite{tafreshipour2025prompting, villamizar2025prompts}.
3. **The In-IDE Tooling and Versioning Vacuum:** In an empirical study evaluating prompt management inside developer environments, Li et al. \cite{li2025promptwithme} demonstrated that prompt authoring remains overwhelmingly fragmented across untyped scratchpads, ephemeral chat dialogues, and raw string literals hardcoded directly into application source code. While emerging developer plugins (e.g., *Prompt-with-Me* \cite{li2025promptwithme}) introduce structured prompt template extraction and parameterization, they possess no formal compatibility semantics or automated versioning gates to verify whether template modifications preserve backward compatibility across software releases.
4. **The Arbitrary Versioning Dilemma and Prompt Debt:** Current MLOps and LLMOps registries (e.g., Langfuse, PromptLayer, MLflow, Weights & Biases) provide monotonic sequence numbers (e.g., `v1, v2, v3`) or commit hashes (e.g., `git rev-parse HEAD`), but provide no semantics regarding compatibility. When enterprise teams attempt to apply SemVer strings to prompt repositories, the assigned version bumps are entirely subjective guesses made by individual prompt authors. A `PATCH` increment may silently drop required JSON output keys, while a `MAJOR` bump may reflect nothing more than a stylistic preference that alters zero operational behavior.

As Dingler \cite{dingler2026programmatic} demonstrates, this breakdown reflects a category mistake: the industry has conflated **prompt engineering**—an exploratory, interactive Human-Computer Interaction (HCI) skill evaluated via ad-hoc single outputs—with the rigorous software engineering discipline required for production systems. To eliminate unmanaged "prompt debt," Dingler argues that the discipline must transition to **Programmatic Prompting**, treating prompts as formal behavioral interfaces governed by five essential pillars: (i) prompts as managed, version-controlled software artifacts; (ii) explicit interface specifications and typed output contracts; (iii) systematic compositional typing; (iv) distribution-grounded regression-driven evaluation loops; and (v) disciplined operations and controlled semantic evolution \cite{dingler2026programmatic}.

Consequently, without a mathematically sound semantic versioning standard, enterprise software systems currently treat prompts as untyped, volatile black boxes. Downstream systems cannot safely declare automated dependency constraints (e.g., `^1.2.0` or `~2.1.0`), preventing enterprise teams from practicing automated continuous integration, dependency vendoring, or safe continuous deployment.

### 1.3 The Core Insight: Decidable Interfaces vs. Stochastic Behaviour
Why has formal semantic versioning eluded prompt engineering? We observe that the concept of a "breaking change" in prompt-driven software has historically conflated two fundamentally distinct phenomena:
1. **Syntactic and Structural Interface Incompatibility:** Whether downstream software components can structurally invoke the prompt and consume its generated response without throwing runtime parsing, parameter mismatch, or schema validation exceptions.
2. **Behavioural and Quality Degradation:** Whether the prompt, when interpreted by a specific foundation model, preserves task accuracy, safety alignment, and non-inferior task performance across the domain input distribution.

The first phenomenon is **decidable, deterministic, and verifiable statically** at commit time without invoking the underlying LLM. The second phenomenon is **undecidable statically**, highly non-linear, and inherently stochastic—demanding rigorous **statistical estimation under a pinned measurement context**.

Based on this foundational insight, we propose **PromptSemVer**, a formal semantic versioning framework that decomposes prompt compatibility into a dual-contract architecture:

```
                            Prompt Modification (PR)
                                      │
                                      ▼
                      ┌───────────────────────────────┐
                      │ Part A: PromptABI Invariance  │
                      │  (Decidable, 0 Model Calls)   │
                      └───────────────┬───────────────┘
                                      │
                         ┌────────────┴────────────┐
                         │ Pass                    │ Fail (Violates Variance)
                         ▼                         ▼
        ┌─────────────────────────────────┐   ┌────────────────────────┐
        │  Part B: Behavioural Contract   │   │  Immediate Verdict:    │
        │ (Statistically Estimated via    │   │         MAJOR          │
        │  Paired Non-Inferiority & Gate) │   └────────────────────────┘
        └────────────────┬────────────────┘
                         │
        ┌────────────────┼────────────────────────┐
        │                │                        │
        ▼                ▼                        ▼
 ┌─────────────┐  ┌─────────────┐  ┌──────────────────────────────┐
 │    PATCH    │  │    MINOR    │  │       NOT CERTIFIED          │
 │ (In-Margin) │  │(Non-Inferior│  │ (Underpowered: n < n_needed) │
 └─────────────┘  │+ New Feats) │  └──────────────────────────────┘
                  └─────────────┘
```

#### Part A: Decidable Interface Contracts (`PromptABI`)
Every production prompt defines an Application Binary/Behavioural Interface (`PromptABI`), comprising:
* An **Input Contract** $\mathcal{I}$: A mapped schema of accepted variable parameters, each defined by an identifier, an expected data type, and a boolean requirement flag: $\mathcal{I} = \{ (x_i, T_i, \text{req}_i) \}$.
* An **Output Contract** $\mathcal{O}$: The formal specification of the generated output, such as a discrete set of enumerated categorical labels $\mathcal{L} = \{l_1, \dots, l_k\}$ or a rigid JSON Schema $\mathcal{S}$.
* A **Tool-Use Manifest** $\mathcal{T}$: The set of callable external function signatures made accessible to the model.
* A **Model Execution Constraint** $\mathcal{C}$: System requirements including context length window, minimum token capacities, and decoding constraints.

Drawing upon classic programming language type theory and behavioral subtyping (the Liskov Substitution Principle \cite{liskov1994behavioral}), `PromptABI` enforces strict variance rules:
* **Contravariance on Inputs:** An updated prompt may broaden the inputs it accepts (e.g., adding optional parameters with default values or loosening type restrictions), but it **must not** remove existing input variables, add new mandatory parameters without defaults, or restrict existing input types ($\mathcal{I}_{\text{old}} \subseteq \mathcal{I}_{\text{new}}$ in terms of caller satisfaction). Any such change immediately breaks backward compatibility for existing callers.
* **Covariance on Outputs:** An updated prompt may narrow or enrich its output domain, but it **must not** delete or rename existing output labels ($\mathcal{O}_{\text{new}} \supseteq \mathcal{O}_{\text{old}}$ in consumer guarantee) or violate the downstream structural JSON schema that existing parsers depend upon.
* **Subset Preservation on Tools:** An updated prompt may offer additional tool signatures, but removing a previously supplied tool signature violates caller expectations ($\mathcal{T}_{\text{old}} \subseteq \mathcal{T}_{\text{new}}$).

Because `PromptABI` evaluation relies exclusively on schema diffing and static constraint checking, **it executes in $\mathcal{O}(1)$ time with zero model inference calls**, immediately flagging breaking changes prior to running costly evaluation suites.

#### Part B: Statistically Certified Behavioural Contracts
When a prompt modification passes the `PromptABI` compatibility check, backward compatibility is not yet guaranteed: the natural-language instructions within the prompt body may still induce catastrophic behavioral regressions. However, because LLM execution is probabilistic, behavior cannot be certified deterministically.

PromptSemVer introduces a rigorous statistical certification framework evaluated over a pinned **Measurement Context** $\mathcal{M}$:
$$\mathcal{M} = \langle \text{Model}, \text{Decoding Hyperparameters}, \mathcal{D}_{\text{eval}}, \pi_{\text{seed}} \rangle$$
where $\mathcal{D}_{\text{eval}} = \{(x_i, y_i)\}_{i=1}^n$ represents a fixed, golden regression test suite, and $\pi_{\text{seed}}$ defines the evaluation seed policy.

Given an existing baseline prompt $P_{\text{old}}$ and a candidate prompt $P_{\text{new}}$, both versions are executed across identical evaluation inputs $\mathcal{D}_{\text{eval}}$. We measure paired performance differences:
$$\hat{d} = \frac{b - c}{n}$$
where $b$ denotes cases where $P_{\text{new}}$ succeeds and $P_{\text{old}}$ fails, and $c$ denotes cases where $P_{\text{old}}$ succeeds and $P_{\text{new}}$ fails. We compute the paired standard error and 95% confidence interval using the score interval for paired binary proportions (McNemar's framework):
$$\mathrm{SE}(\hat{d}) = \frac{\sqrt{(b + c) - (b - c)^2 / n}}{n}, \qquad \mathrm{CI}_{95}(\hat{d}) = \left[ \hat{d} - z_{0.975} \cdot \mathrm{SE}(\hat{d}),\; \hat{d} + z_{0.975} \cdot \mathrm{SE}(\hat{d}) \right]$$

To eliminate false certifications caused by underpowered, small-sample evaluation suites, PromptSemVer introduces an automated **Sample-Size Power Gate**. Certification requires:
$$n \ge n_{\text{needed}} = \left\lceil \frac{(z_{0.975} + z_{1-\beta})^2 \cdot p_{\text{disc}}}{\tau^2} \right\rceil$$
where $p_{\text{disc}} = \max\left(\frac{b + c}{n}, p_{\text{floor}}\right)$, and $p_{\text{floor}}$ represents the baseline replicate discordance measured by executing $P_{\text{old}}$ against itself under different sampling runs.

Under this statistical framework:
* **`PATCH`:** Granted if and only if `PromptABI` is compatible, the sample size passes the power gate ($n \ge n_{\text{needed}}$), and the 95% confidence interval falls entirely within the tight equivalence margin $[-\tau_p, +\tau_p]$, certifying quality invariance without safety regression.
* **`MINOR`:** Granted if and only if `PromptABI` is compatible, $n \ge n_{\text{needed}}$, the lower confidence bound rules out a regression exceeding the non-inferiority margin ($\hat{d}_{\text{lo}} \ge -\tau_m$), and newly introduced capability test cases pass.
* **`MAJOR`:** Declared if `PromptABI` is violated, OR if an empirical regression is statistically established ($\hat{d}_{\text{hi}} < -\tau_m$), OR if safety guardrails are violated.
* **`NOT CERTIFIED`:** Assigned whenever the evaluation suite is underpowered ($n < n_{\text{needed}}$ or $\hat{d}_{\text{lo}} < -\tau_m \le \hat{d}_{\text{hi}}$ due to excessive variance), actively halting CI/CD deployment until adequate test coverage is supplied.

### 1.4 Proof of Concept Validation
To demonstrate the concrete mechanics and operational necessity of PromptSemVer, we developed an executable proof of concept (`promptsemver_poc.py`). In a simulated customer ticket triage domain with baseline accuracy $p \approx 0.90$, non-inferiority margin $\tau_m = 0.03$, patch equivalence margin $\tau_p = 0.02$, and replicate noise floor $p_{\text{floor}} \approx 0.104$, the pipeline evaluated four representative prompt edit scenarios across an underpowered suite ($n=100$) and an adequately powered suite ($n=3000$):

| Edit Scenario | Description | $n$ | Measured Diff ($\hat{d}$) | 95% CI | Verdict | Rationale & Mechanism |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **E1** | Rename output label `escalate` $\to$ `escalation` | 100 | — | — | **`MAJOR`** | **ABI Incompatible:** Output label removed. Zero model calls required. |
| **E2** | Neutral phrasing revision | 100 | $+0.020$ | $[-0.035, +0.075]$ | **`NOT CERTIFIED`** | **Power Gate Triggered:** Underpowered ($n < n_{\text{needed}} = 2041$). |
| **E2** | Neutral phrasing revision | 3000 | $-0.001$ | $[-0.013, +0.012]$ | **`PATCH`** | **Equivalence Certified:** CI tightly bounded within $\pm 0.02$. |
| **E3** | Added `billing` label + refined few-shots | 100 | $+0.020$ | $[-0.035, +0.075]$ | **`NOT CERTIFIED`** | **Power Gate Triggered:** Underpowered ($n < n_{\text{needed}} = 2041$). |
| **E3** | Added `billing` label + refined few-shots | 3000 | $+0.038$ | $[+0.026, +0.050]$ | **`MINOR`** | **Non-Inferiority Certified:** Significant improvement, no regression. |
| **E4** | Harmful prompt rewording | 100 | $-0.090$ | $[-0.164, -0.016]$ | **`NOT CERTIFIED`** | **Power Gate Triggered:** CI spans below margin; requires $n \ge 2944$. |
| **E4** | Harmful prompt rewording | 3000 | $-0.094$ | $[-0.108, -0.081]$ | **`MAJOR`** | **Regression Established:** CI strictly below $-\tau_m = -0.03$. |

The empirical results underscore the severe danger of conventional "vibe testing" at small sample sizes: at $n=100$, an edit with a massive 9.4% true regression (E4) cannot be statistically separated from a benign edit (E2) or an improvement (E3), falsely returning overlapping confidence intervals. Only through PromptSemVer's dual architecture and power gate is the enterprise protected from shipping breaking behavioral regressions into production.

### 1.5 Research Questions
This paper provides a formal, empirical, and architectural investigation into prompt semantic versioning, guided by four central research questions:

* **RQ1 (Current Practice & Semantic Drift):** How consistently do declared version numbers and commit descriptions in production prompt repositories reflect actual software-breaking changes, and how does practitioner versioning compare to expert consensus (measured via Cohen's $\kappa$)?
* **RQ2 (Decidable vs. Behavioural Efficacy):** What proportion of real-world breaking prompt changes can be intercepted at zero inference cost by `PromptABI` structural type checks alone, and how accurately does statistical behavioural certification capture remaining breaking regressions?
* **RQ3 (Sample Complexity & Eval Economics):** What are the minimum evaluation suite sizes ($n_{\text{needed}}$) required to certify prompt patches and minor enhancements across varying levels of model stochasticity and intrinsic discordance noise floors?
* **RQ4 (Model Relativity & Cross-Model Portability):** To what extent are PromptSemVer certifications portable across foundation model releases and model families, and how does underlying model drift affect previously certified prompt contracts?

### 1.6 Contributions
In summary, this paper makes the following key contributions:
1. **The PromptSemVer Dual-Contract Formalism:** We formulate the first rigorous semantic versioning specification for natural-language prompts, cleanly dividing compatibility into a compile-free, decidable structural interface (`PromptABI`) and a model-relative statistical behavioral contract.
2. **Resolution of Foundational FMware Challenges:** We directly resolve Challenge #2 (Prompt Versioning and Management) and Challenge #5 (Non-Determinism and Regression Testing) established in the Software Engineering for Foundation Models (SE4FMware) literature \cite{hassan2024rethinking}, operationalizing the shift from ad-hoc prompt engineering to programmatic prompting \cite{dingler2026programmatic, li2025promptwithme}.
3. **Statistical Certification with Power Gating:** We formulate a paired non-inferiority hypothesis testing framework with an automated sample-size power gate that accounts for intrinsic LLM replicate noise floors, preventing underpowered evaluations from certifying brittle prompt updates.
4. **Automated CI/CD Quality Gating Architecture:** We design an end-to-end, policy-as-code architecture that integrates with Git-based PR workflows and artifact registries, converting prompt promotion from an intuition-driven "vibe check" into an automated, mathematically certified pipeline.
5. **Empirical Evaluation and Open-Source Artifacts:** We provide both simulated validation and real-world repository empirical evaluations demonstrating the precision, sample complexity, and cross-model sensitivity of PromptSemVer.
