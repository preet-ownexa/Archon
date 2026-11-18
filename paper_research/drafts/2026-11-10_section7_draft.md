## 7. Empirical Study Design and Research Questions (RQ1–RQ4)

To evaluate the theoretical soundness, practical efficacy, computational economics, and boundary conditions of PromptSemVer, we design a comprehensive empirical study grounded in Mining Software Repositories (MSR) methodologies \cite{tafreshipour2025prompting, aljohani2025promptdebt}, formal inter-rater reliability protocols \cite{cohen1960coefficient, landis1977measurement}, and cross-model transferability benchmarking \cite{wang2025promptbridge, sclar2024quantifying}. 

While Section 6 established the architectural mechanics and proof-of-concept pipeline using controlled simulations, this section formalizes the empirical study design, dataset curation pipeline, expert annotation rubrics, and experimental methodologies required to evaluate PromptSemVer on real-world enterprise prompts.

---

### 7.1 Research Questions and Hypotheses

Our empirical evaluation is structured around four primary research questions spanning developer practice, certification accuracy, statistical efficiency, and foundation model dependency:

* **RQ1 (Developer Practice vs. Expert Ground Truth):** *How frequently do declared prompt version bumps in real-world software repositories conform to expert software engineering judgement, and what is the nature of developer-induced SemVer violations in prompt maintenance?*
  * *Motivation:* In conventional software ecosystems, empirical studies demonstrate widespread SemVer non-compliance, where library maintainers release breaking changes under patch or minor tags \cite{raemaekers2017semantic, kong2024towards}. Recent findings by Aljohani and Do \cite{aljohani2025promptdebt} and Tafreshipour et al. \cite{tafreshipour2025prompting} indicate that prompts suffer from severe documentation and versioning deficits. RQ1 establishes the baseline frequency of unacknowledged breaking changes ("silent regressions") in current industrial promptware.
  * *Hypothesis $H_1$:* Due to the absence of automated prompt compilers and formal contracts, developers exhibit poor agreement with expert semantic versioning (Cohen's $\kappa < 0.40$), routinely misclassifying breaking behavioral regressions and interface mutations as non-breaking `PATCH` or `MINOR` releases.

* **RQ2 (Dual-Contract Certification Accuracy and Ablation):** *How accurately does PromptSemVer classify real-world prompt modifications into SemVer categories compared to expert consensus, and what proportion of breaking changes are intercepted by the zero-model-call `PromptABI` static subtyping check alone?*
  * *Motivation:* Enterprise CI/CD pipelines require high diagnostic precision and minimal false confidence. RQ2 evaluates PromptSemVer's multi-class classification accuracy (Precision, Recall, Macro-$F_1$) and provides an ablation isolating Stage 1 (`PromptABI`) from Stage 2 (paired non-inferiority testing), quantifying the compute and latency savings enabled by static subtyping.
  * *Hypothesis $H_2$:* PromptSemVer achieves high concordance with expert consensus (Macro-$F_1 > 0.85$, $\kappa > 0.80$). Furthermore, Stage 1 static `PromptABI` subtyping intercepts $\ge 40\%$ of real-world breaking changes in $\mathcal{O}(1)$ time with zero model API calls, dramatically reducing CI evaluation costs.

* **RQ3 (Sample Size Dynamics, Noise Floors, and Power Gate Viability):** *What evaluation suite size $n$ is required to certify non-inferiority and behavioral equivalence across realistic replicate noise floors, and how effectively does the power gate prevent premature or ungrounded releases?*
  * *Motivation:* As established mathematically in Section 5, unpowered regression testing ($n=50$ or $n=100$) leads to massive confidence intervals that span both positive improvements and catastrophic degradations. RQ3 empirically characterizes the relationship between empirical discordance $p_{\text{disc}}$, intrinsic noise floor $p_{\text{floor}}$, margin tightness $\tau_p$, and power gate rejection rates.
  * *Hypothesis $H_3$:* Evaluating prompts under standard small-sample regimes ($n \le 100$) yields high Type II error rates ($\beta > 0.70$) when attempting to certify equivalence at $\tau_p = 0.02$. The PromptSemVer power gate successfully suppresses false certifications by assigning `NOT CERTIFIED` until $n \ge n_{\text{needed}}$, ensuring statistical integrity.

* **RQ4 (Model-Relativity and Cross-Model Transferability):** *To what extent do PromptSemVer behavioural certifications transfer across different foundation model architectures and families, and how does "Model Drifting" manifest when prompts are migrated?*
  * *Motivation:* In Section 4, we formulated Part B behavioural contracts as explicitly model-relative: $\mathcal{C}_{\text{beh}}(\mathcal{P}_{\text{new}}, \mathcal{P}_{\text{old}}; \mathcal{M})$. Wang et al. \cite{wang2025promptbridge} demonstrated that prompts exhibit severe model drifting when ported across LLM architectures. RQ4 investigates whether a prompt edit certified as `PATCH` under one foundation model remains a `PATCH` under alternative models, providing empirical proof for why universal, model-agnostic prompt versioning is invalid.
  * *Hypothesis $H_4$:* Prompt certifications exhibit low cross-model concordance ($\kappa_{\text{cross-model}} < 0.35$). An edit certified as a backward-compatible `PATCH` under model $\mathcal{M}_A$ frequently produces statistically significant regressions (`MAJOR`) under model $\mathcal{M}_B$, validating the necessity of PromptSemVer's pinned measurement context.

---

### 7.2 Mining Software Repositories (MSR) and Dataset Construction

To construct an ecologically valid, diverse, and robust benchmark of real-world prompt modifications, we execute an automated repository mining and curation pipeline across open-source GitHub projects. Our mining methodology builds directly upon the sampling criteria of Aljohani and Do \cite{aljohani2025promptdebt} and Tafreshipour et al. \cite{tafreshipour2025prompting}.

```mermaid
flowchart LR
    A["GitHub Ecosystem<br/>(90,000+ Repositories)"] --> B["Filtering Criteria<br/>(Stars ≥ 100, Active Commits,<br/>Structured Prompts, Test Harness)"]
    B --> C["Curated Corpus<br/>(50 Core Repositories:<br/>LangChain, LlamaIndex, AutoGPT, etc.)"]
    C --> D["AST & Regex Mining Engine<br/>(Track Git Diffs of Prompts,<br/>Extract Pre/Post Pairs)"]
    D --> E["Taxonomy Stratification<br/>(Parametric, Schema, Paraphrase,<br/>Few-Shot, Tool Changes)"]
    E --> F["Benchmark Dataset D_prompt<br/>(N = 450 Verified Revision Pairs)"]
```
*Figure 2: Mining Software Repositories (MSR) data collection and stratification workflow.*

#### 7.2.1 Repository Selection Criteria
We query the GitHub REST and GraphQL APIs to identify candidate repositories meeting the following strict inclusion criteria:
1. **Domain Relevance:** The repository implements production-grade LLM applications, autonomous agent workflows, prompt engineering frameworks, or enterprise NLP pipelines (e.g., LangChain, LlamaIndex, AutoGPT, Semantic Kernel, vLLM, guidance, and enterprise domain applications).
2. **Community Adoption and Maturity:** The repository possesses $\ge 100$ GitHub stars, $\ge 50$ forks, and an active commit history spanning at least 12 months, ensuring that prompt changes reflect mature collaborative engineering rather than transient experimental sandboxes.
3. **Explicit Prompt Isolation:** The codebase utilizes distinct prompt asset files (e.g., `.yaml`, `.json`, `.prompt`, `.jinja2`) or cleanly isolated string constant modules, enabling unambiguous extraction of prompt revisions without entangled host-code refactoring.
4. **Availability of Evaluation or Test Data:** The repository or associated benchmarks provide input-output test suites, domain evaluation datasets, or clear execution traces suitable for behavioral regression testing.

From an initial crawl of over 1,200 candidates, we isolate **50 premier production repositories** spanning four major application domains:
* *Autonomous Agents and Workflows* (e.g., AutoGPT, MetaGPT, CrewAI).
* *Structured Information Extraction and Schema Parsing* (e.g., Instructor, Outlines, Jsonformer).
* *Conversational and Customer Support Triage* (e.g., enterprise ticket routing, intent classifiers).
* *Code Generation and Program Synthesis* (e.g., Aider, Continue, SWE-agent).

#### 7.2.2 Prompt Revision Pair Extraction
For each selected repository, we inspect the full Git revision history using a specialized Abstract Syntax Tree (AST) parser and diff analyzer. We extract contiguous prompt revision pairs:
$$\langle \mathcal{P}_t, \mathcal{P}_{t+1} \rangle$$
where $\mathcal{P}_t$ represents the baseline prompt snapshot at commit $c_t$ and $\mathcal{P}_{t+1}$ represents the modified prompt snapshot at immediate subsequent commit $c_{t+1}$. 

For each revision pair, we extract:
* The raw prompt template strings $\mathcal{T}_t, \mathcal{T}_{t+1}$.
* The associated commit hash, author identity, timestamp, commit message, and pull request discussion thread.
* Declared version bump identifiers (e.g., Git tags such as `v1.2.0 -> v1.2.1`, release notes, or SemVer strings embedded in package configuration files like `pyproject.toml` or `package.json`).
* Surrounding configuration metadata (e.g., target model specified in code, temperature, top-$p$, stop sequences).

#### 7.2.3 Prompt Mutation Taxonomy and Benchmark Stratification
To ensure that our evaluation benchmark covers the full spectrum of modifications encountered in enterprise AI development, we stratify our mined prompt revision pairs across five canonical mutation categories based on the prompt smell taxonomy of Ronanki et al. \cite{ronanki2024prompt} and the prompt evolution taxonomy of Tafreshipour et al. \cite{tafreshipour2025prompting}:

1. **Category M1: Interface and Parameter Mutations ($n=90$):** Modifications altering the formal input/output signature. Includes adding, renaming, or removing input variable placeholders (e.g., `{user_input}`, `{context}`); altering type constraints; renaming or dropping categorical classification labels; or altering tool calling function signatures.
2. **Category M2: Cosmetic and Paraphrasing Refactorings ($n=90$):** Rewording instructions without altering functional intent (e.g., changing "Summarize the following passage" to "Provide a brief summary of the text below"), fixing typos, reformatting whitespace, or adjusting markdown formatting headers.
3. **Category M3: Constraint Elaboration and Prompt Smell Remediation ($n=90$):** Adding explicit negative constraints (e.g., "Do not hallucinate facts not present in the context"), clarifying ambiguous task descriptions, eliminating contradictory instructions, or mitigating prompt smells identified by Ronanki et al. \cite{ronanki2024prompt}.
4. **Category M4: Few-Shot Demonstration Exemplar Mutations ($n=90$):** Adding new demonstration input-output exemplars, pruning low-quality examples, reordering few-shot pairs, or updating exemplar ground-truth annotations. As shown by Aljohani and Do \cite{aljohani2025promptdebt}, few-shot updates represent a primary source of prompt technical debt.
5. **Category M5: Scope and Capability Expansions ($n=90$):** Extending the prompt to handle new functional sub-tasks, supporting additional classification categories, or introducing new tool integration capabilities.

In total, our curated benchmark corpus, denoted $\mathcal{D}_{\text{prompt}}$, comprises **$N = 450$ verified prompt revision pairs**, balanced across all five mutation categories.

---

### 7.3 Ground-Truth Expert Annotation and Inter-Rater Reliability Protocol

Because existing Git commit messages and version tags are often undisciplined or absent \cite{tafreshipour2025prompting}, establishing an objective, gold-standard ground truth for each prompt revision pair requires a rigorous expert annotation study.

#### 7.3.1 Expert Panel Composition
We recruit an expert panel comprising **four senior software engineering and machine learning researchers** (Annotators $A_1, A_2, A_3, A_4$), each possessing $\ge 5$ years of professional or post-doctoral experience in software engineering, API design, and prompt engineering. 

#### 7.3.2 Annotation Rubric and Operational Definitions
Annotators are provided with a formal annotation guide defining the SemVer 2.0.0 specification \cite{prestonwerner2013semver} mapped to promptware semantics:
* **`MAJOR` (Breaking Incompatibility):** Assigned if the edit breaks interface backward compatibility (e.g., removes an existing input variable, introduces a mandatory parameter that breaks existing callers, removes or alters expected output schema properties or categorical labels, deprecates a tool) OR if the edit causes a demonstrable regression in functional accuracy, safety, or domain compliance on existing workloads.
* **`MINOR` (Backward-Compatible Capability Expansion):** Assigned if the edit preserves all existing interfaces and behaviors, while introducing support for new input parameters (optional), expanding the output label set, adding new tool definitions, or demonstrably improving accuracy on edge cases without degrading existing capabilities.
* **`PATCH` (Backward-Compatible Refactoring / Bug Fix):** Assigned if the edit fixes an internal defect, refactors wording for clarity, resolves a prompt smell, or optimizes prompt length while maintaining strict functional equivalence across all existing inputs, with no change to the external interface.

To standardize subjective assessments of behavioral quality, annotators evaluate prompt changes against the three core desirability dimensions established by Ronanki et al. \cite{ronanki2024prompt}:
1. *Accuracy:* Does the prompt modification alter the model's factual correctness or semantic precision?
2. *Format Adherence:* Does the candidate prompt maintain strict structural compliance with downstream parsing requirements?
3. *Relevance:* Does the candidate prompt avoid off-topic generation or instruction drift?

#### 7.3.3 Annotation Workflow and Blinding
The annotation workflow proceeds through three stages:
1. **Calibration Phase:** All four annotators independently annotate a shared trial subset of 30 prompt pairs. An adjudication session is conducted to calibrate boundary interpretations (e.g., distinguishing subtle `PATCH` refactorings from `MINOR` quality enhancements) and refine the rubric.
2. **Independent Dual-Blind Phase:** The remaining 420 prompt pairs are randomly partitioned such that each pair is independently evaluated by two distinct annotators. Annotators are completely blinded to:
   * The developer's original commit message and declared version bump.
   * The identity of the author and repository.
   * The automated verdicts generated by PromptSemVer.
3. **Adjudication Phase:** For prompt pairs where the two annotators disagree, a formal adjudication protocol is triggered. Discrepant pairs are reviewed in a joint consensus panel including a third senior researcher acting as referee, arriving at a definitive consensus ground-truth label $y^* \in \{\text{PATCH}, \text{MINOR}, \text{MAJOR}\}$.

#### 7.3.4 Statistical Inter-Rater Reliability (Cohen's $\kappa$ Formulation)
To assess the degree of agreement between annotators beyond chance, we compute Cohen's unweighted kappa ($\kappa$) \cite{cohen1960coefficient} and Cohen's quadratic weighted kappa ($\kappa_w$) \cite{landis1977measurement}.

Let $K = 3$ denote the number of ordered SemVer categories ($\text{PATCH} = 1, \text{MINOR} = 2, \text{MAJOR} = 3$). Let $O_{ij}$ represent the proportion of prompt pairs assigned to category $i$ by Annotator 1 and category $j$ by Annotator 2. Let $p_{i\cdot} = \sum_{j=1}^K O_{ij}$ and $p_{\cdot j} = \sum_{i=1}^K O_{ij}$ denote the marginal row and column proportions. The expected chance agreement $E_{ij}$ is given by:
$$E_{ij} = p_{i\cdot} \cdot p_{\cdot j}$$

The unweighted Cohen's $\kappa$ is defined as:
$$\kappa = \frac{p_o - p_e}{1 - p_e} = \frac{\sum_{i=1}^K O_{ii} - \sum_{i=1}^K E_{ii}}{1 - \sum_{i=1}^K E_{ii}}$$

Because SemVer categories follow a natural progression of risk ($\text{PATCH} < \text{MINOR} < \text{MAJOR}$), misclassifying a `MAJOR` breaking change as a `PATCH` represents a catastrophic safety failure, whereas confusing `PATCH` with `MINOR` is an adjacent, less severe divergence. To account for this ordinal hierarchy, we define the quadratic penalty weight matrix:
$$w_{ij} = \frac{(i - j)^2}{(K - 1)^2} = \frac{(i - j)^2}{4}$$
The quadratic weighted kappa $\kappa_w$ is then formulated as:
$$\kappa_w = 1 - \frac{\sum_{i=1}^K \sum_{j=1}^K w_{ij} O_{ij}}{\sum_{i=1}^K \sum_{j=1}^K w_{ij} E_{ij}}$$

Following Landis and Koch's standard interpretation scale \cite{landis1977measurement}, values of $\kappa \ge 0.81$ indicate "almost perfect agreement," $0.61 \le \kappa \le 0.80$ indicate "substantial agreement," and $\kappa < 0.40$ indicate "poor to fair agreement."

---

### 7.4 RQ1 Methodology: Empirical Audit of Declared vs. Expert Semantic Bumps

To answer **RQ1**, we evaluate the degree of alignment between real-world developer release declarations and the expert ground truth.

#### 7.4.1 Declared Bump Extraction
For each prompt revision pair $\langle \mathcal{P}_t, \mathcal{P}_{t+1} \rangle \in \mathcal{D}_{\text{prompt}}$, we extract the declared version bump $v_{\text{declared}} \in \{\text{PATCH}, \text{MINOR}, \text{MAJOR}\}$ from:
1. Associated Git semantic release tags (e.g., `v1.2.3 -> v1.2.4` $\implies \text{PATCH}$).
2. Commit message headers adhering to Conventional Commits (e.g., `fix:` $\implies \text{PATCH}$, `feat:` $\implies \text{MINOR}$, `feat!:` or `BREAKING CHANGE:` $\implies \text{MAJOR}$).
3. Direct version increments in project manifests (`pyproject.toml`, `package.json`).

When a prompt modification was merged without any version bump or commit tag (a common occurrence identified by Tafreshipour et al. \cite{tafreshipour2025prompting}), it is classified as *Unversioned*.

#### 7.4.2 Contingency Analysis and SemVer Violation Quantification
We construct a $3 \times 3$ contingency matrix comparing $v_{\text{declared}}$ against expert consensus $y^*$. We quantify three distinct classes of SemVer violations:
1. **Silent Breaking Changes (Under-Bumping):** A modification where the expert consensus is `MAJOR` (breaking interface or behavioral regression), but the developer declared a `PATCH`, `MINOR`, or merged the change unversioned. This represents the most hazardous failure mode in enterprise software supply chains.
2. **False Breaking Alarms (Over-Bumping):** A modification where the expert consensus is `PATCH` or `MINOR`, but the developer declared a `MAJOR` bump, causing unnecessary consumer migration overhead.
3. **Feature-Fix Conflation:** Classifying a new capability (`MINOR`) as a bug fix (`PATCH`), or vice versa.

We compute the developer-expert concordance rate, the unweighted kappa $\kappa_{\text{dev}}$, and the quadratic weighted kappa $\kappa_{w, \text{dev}}$. A low kappa confirms Hypothesis $H_1$, demonstrating that manual, unassisted prompt versioning in industrial practice is fundamentally unreliable.

---

### 7.5 RQ2 Methodology: Dual-Contract Certification Accuracy and Ablation

To answer **RQ2**, we evaluate PromptSemVer's automated classification performance against the expert ground truth and conduct an ablation study isolating the contribution of the static `PromptABI` check.

#### 7.5.1 Automated Certification Pipeline Execution
For each prompt revision pair $\langle \mathcal{P}_t, \mathcal{P}_{t+1} \rangle$, we execute the PromptSemVer pipeline defined in Section 6 under the pinned measurement context:
$$\mathcal{M}_{\text{eval}} = \langle \mathcal{M}_{\text{GPT-4o}}, \mathbf{\theta}_{\text{zero\_temp}}, \mathcal{D}_{\text{test}}, \pi_{\text{fixed}} \rangle$$
where $\mathcal{D}_{\text{test}}$ comprises the domain test suite associated with each prompt (sized to $n = 3,000$ cases, populated via verified benchmark datasets and synthetic bootstrapping where necessary), with margins fixed at $\tau_p = 0.02, \tau_m = 0.03$, and significance $\alpha = 0.05, 1-\beta = 0.80$.

The pipeline outputs an automated verdict $v_{\text{cert}} \in \{\text{PATCH}, \text{MINOR}, \text{MAJOR}, \text{NOT CERTIFIED}\}$. Prompt pairs resulting in `NOT CERTIFIED` are flagged to measure test suite adequacy.

#### 7.5.2 Multi-Class Diagnostic Metrics
We evaluate PromptSemVer's classification performance against the expert ground truth $y^* \in \{\text{PATCH}, \text{MINOR}, \text{MAJOR}\}$ using standard multi-class metrics:
* **Per-Class Precision, Recall, and $F_1$-score:**
  $$\text{Precision}_c = \frac{\text{TP}_c}{\text{TP}_c + \text{FP}_c}, \qquad \text{Recall}_c = \frac{\text{TP}_c}{\text{TP}_c + \text{FN}_c}, \qquad F_{1, c} = \frac{2 \cdot \text{Precision}_c \cdot \text{Recall}_c}{\text{Precision}_c + \text{Recall}_c}$$
* **Macro-Averaged $F_1$:**
  $$\text{Macro-}F_1 = \frac{1}{3} \sum_{c \in \{\text{PATCH}, \text{MINOR}, \text{MAJOR}\}} F_{1, c}$$
* **Overall Accuracy and Kappa:**
  $$\text{Accuracy} = \frac{\sum_{c} \text{TP}_c}{N}, \qquad \kappa_{\text{PromptSemVer}} = \frac{p_o - p_e}{1 - p_e}$$

#### 7.5.3 Ablation Study: Stage 1 (`PromptABI`) vs. Stage 2 (Statistical Engine)
To determine how much diagnostic power is provided by static interface subtyping alone, we perform an ablation study:
* **Ablation Condition A (Static Only):** Execute *only* Stage 1 (`PromptABI` check). Any prompt passing the ABI check is defaulted to `PATCH`. We measure what fraction of true `MAJOR` edits are successfully identified with **zero model calls and $\mathcal{O}(1)$ execution time**.
* **Ablation Condition B (Statistical Only):** Bypass Stage 1 entirely and submit all prompt pairs directly to the Stage 2 paired statistical engine. We evaluate the additional computational overhead, latency, and failure modes when interface defects are tested empirically rather than statically.
* **Full PromptSemVer Pipeline:** The integrated dual-contract architecture combining Stage 1 and Stage 2.

We compute the **Compute Cost Reduction** enabled by Stage 1:
$$\Delta \text{Cost} = 1 - \frac{\text{Cost}(\text{Full Pipeline})}{\text{Cost}(\text{Statistical Only})}$$
and the corresponding reduction in CI pipeline wall-clock latency ($\Delta \text{Latency}$).

---

### 7.6 RQ3 Methodology: Sample Size Dynamics, Noise Floors, and Power Gate Viability

To answer **RQ3**, we investigate the mathematical and empirical necessity of the sample-size power gate:
$$n \ge n_{\text{needed}} = \left\lceil \frac{(z_{0.975} + z_{1-\beta})^2 \cdot p_{\text{disc}}}{\tau_p^2} \right\rceil$$

#### 7.6.1 Empirical Replicate Noise Floor Mapping
We systematically measure the intrinsic replicate discordance noise floor $p_{\text{floor}}$ across the 50 target applications. For each baseline prompt $\mathcal{P}_t$, we execute twin runs across $n=1,000$ test cases under identical decoding configurations but independent random seeds:
$$p_{\text{floor}} = \frac{1}{1000} \sum_{k=1}^{1000} \mathbb{I}\left(\mathcal{S}^{(1)}(\mathcal{P}_t, x_k) \neq \mathcal{S}^{(2)}(\mathcal{P}_t, x_k)\right)$$
We measure $p_{\text{floor}}$ across varying temperature settings ($T \in \{0.0, 0.2, 0.5, 0.7, 1.0\}$) and decoding strategies (greedy decoding vs. nucleus sampling) to establish the empirical distribution of LLM output volatility in production environments.

#### 7.6.2 Power Curve Simulation Across Sample Sizes
Using both the empirical benchmark pairs and parametric simulations (building upon `promptsemver_poc.py`), we evaluate the statistical power ($1-\beta$) of paired non-inferiority testing across:
* Sample sizes: $n \in \{50, 100, 250, 500, 1000, 2000, 3000, 5000\}$.
* Equivalence margins: $\tau_p \in \{0.01, 0.02, 0.03, 0.05\}$.
* Discordance levels: $p_{\text{disc}} \in \{0.02, 0.05, 0.10, 0.15, 0.20, 0.25\}$.

For each parameter tuple $(n, \tau_p, p_{\text{disc}})$, we run 1,000 Monte Carlo iterations under the null hypothesis of equivalence ($d = 0$) and under alternative hypotheses of subtle regression ($d = -\tau_m$). We quantify:
1. **Type I Error Rate ($\alpha$):** The frequency with which an equivalence or non-inferiority claim is rejected when true equivalence holds.
2. **Type II Error Rate ($\beta$):** The frequency with which an underpowered suite fails to detect a genuine regression ($d = -\tau_m$).
3. **Power Gate Suppression Rate:** The percentage of underpowered runs correctly intercepted and assigned `NOT CERTIFIED` rather than issuing an erroneous `PATCH` verdict.

This empirical analysis demonstrates why ad-hoc prompt regression suites ($n \le 100$) are mathematically incapable of providing reliable SemVer guarantees.

---

### 7.7 RQ4 Methodology: Model-Relativity and Cross-Model Transferability Analysis

To answer **RQ4**, we evaluate the model-relativity axiom of PromptSemVer Part B. We investigate what happens when prompt revision pairs are evaluated across fundamentally different foundation model architectures.

```mermaid
flowchart TD
    PAIR["Prompt Revision Pair<br/>⟨P_t, P_t+1⟩"] --> RUN_A["Evaluate under Model A<br/>(OpenAI GPT-4o)"]
    PAIR --> RUN_B["Evaluate under Model B<br/>(Anthropic Claude 3.5 Sonnet)"]
    PAIR --> RUN_C["Evaluate under Model C<br/>(Meta Llama-3-70B-Instruct)"]
    
    RUN_A --> CERT_A["PromptSemVer Verdict:<br/>v_cert(M_A)"]
    RUN_B --> CERT_B["PromptSemVer Verdict:<br/>v_cert(M_B)"]
    RUN_C --> CERT_C["PromptSemVer Verdict:<br/>v_cert(M_C)"]
    
    CERT_A & CERT_B & CERT_C --> COMP["Cross-Model Concordance Matrix<br/>1. Pairwise Cohen's κ_cross-model<br/>2. Model Drifting Regression Rate<br/>3. Interface vs Behavioral Portability"]
```
*Figure 3: Multi-model evaluation architecture for quantifying cross-model prompt portability and model drifting.*

#### 7.7.1 Multi-Model Evaluation Matrix
We select three state-of-the-art foundation models representing distinct model families, parameter scales, tokenizers, and training methodologies:
1. **OpenAI GPT-4o:** Proprietary commercial multi-modal foundation model.
2. **Anthropic Claude 3.5 Sonnet:** Proprietary commercial model optimized for complex reasoning, tool use, and coding.
3. **Meta Llama-3-70B-Instruct:** Leading open-weights foundation model.

For a representative subset of $n=150$ prompt revision pairs from $\mathcal{D}_{\text{prompt}}$ (spanning all 5 mutation categories), we evaluate each pair independently under three pinned measurement contexts:
$$\mathcal{M}_A = \langle \text{GPT-4o}, \mathbf{\theta}_0, \mathcal{D}_{\text{test}}, \pi_0 \rangle$$
$$\mathcal{M}_B = \langle \text{Claude-3.5-Sonnet}, \mathbf{\theta}_0, \mathcal{D}_{\text{test}}, \pi_0 \rangle$$
$$\mathcal{M}_C = \langle \text{Llama-3-70B}, \mathbf{\theta}_0, \mathcal{D}_{\text{test}}, \pi_0 \rangle$$

Each evaluation is conducted using full statistical rigor ($n = 3,000$ cases per model), producing three independent certified verdicts:
$$v_{\text{cert}}(\mathcal{M}_A), \quad v_{\text{cert}}(\mathcal{M}_B), \quad v_{\text{cert}}(\mathcal{M}_C)$$

#### 7.7.2 Quantifying Cross-Model Concordance and Model Drifting
We analyze the resulting verdicts along three dimensions:
1. **Pairwise Cross-Model Concordance:** We compute pairwise Cohen's kappa:
   $$\kappa(\mathcal{M}_A, \mathcal{M}_B), \quad \kappa(\mathcal{M}_A, \mathcal{M}_C), \quad \kappa(\mathcal{M}_B, \mathcal{M}_C)$$
   to quantify the overall consistency of SemVer certifications across models.
2. **Model Drifting Regression Rate:** Building upon Wang et al. \cite{wang2025promptbridge}, we quantify the rate of *asymmetric behavioral flips*, where a prompt refactoring is certified as a non-breaking `PATCH` or `MINOR` under its native source model ($\mathcal{M}_A$), but causes a statistically significant regression (`MAJOR`) when executed on a target model ($\mathcal{M}_B$):
   $$\text{Rate}_{\text{drift}}(\mathcal{M}_A \to \mathcal{M}_B) = \frac{\sum \mathbb{I}\left(v_{\text{cert}}(\mathcal{M}_A) \in \{\text{PATCH}, \text{MINOR}\} \wedge v_{\text{cert}}(\mathcal{M}_B) = \text{MAJOR}\right)}{\sum \mathbb{I}\left(v_{\text{cert}}(\mathcal{M}_A) \in \{\text{PATCH}, \text{MINOR}\}\right)}$$
3. **Interface Portability vs. Behavioral Portability:** We isolate whether cross-model discordance stems from interface constraints (which are largely model-invariant under standard JSON schema APIs) or behavioral sensitivity (tokenization shifts, sensitivity to prompt phrasing, and prompt smells as described by Sclar et al. \cite{sclar2024quantifying}).

A high Model Drifting rate provides definitive empirical confirmation of Hypothesis $H_4$, establishing that behavioral prompt semantic versioning cannot be decoupled from the underlying model architecture.

---

### 7.8 Experimental Infrastructure, Tooling, and Reproducibility

To ensure complete scientific reproducibility of our empirical results:
* **Artifact Execution Harness:** We implement our experimental harness in Python 3.11 using standard library multiprocessing, official SDKs (`openai`, `anthropic`), and a local vLLM cluster (4 $\times$ NVIDIA H100 80GB SXM5 GPUs) for Llama-3-70B-Instruct inference.
* **Deterministic Configuration Pinning:** All model API calls are executed with fixed temperature ($T=0.0$), seed pinning where supported, and top-$p=1.0$. System prompt headers, tool definitions, and user parameters are serialized in JSON format and hashed using SHA-256.
* **Open Science Replication Package:** All mined prompt revision pairs, AST extraction scripts, expert annotation guidelines, anonymized annotator labels, adjudication logs, statistical evaluation scripts, and raw execution traces will be made publicly available in an open-source GitHub repository and archived on Zenodo upon publication.
