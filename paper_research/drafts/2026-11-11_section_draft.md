## 7. Empirical Study Design and Research Questions (RQ1–RQ4)

To rigorously evaluate the theoretical soundness, practical diagnostic efficacy, computational economics, and architectural boundaries of PromptSemVer, we formulate a comprehensive empirical study. This evaluation bridges Mining Software Repositories (MSR) methodologies \cite{tafreshipour2025prompting, aljohani2025promptdebt, li2026understanding}, continual constraint regression benchmarking \cite{deshpande2026recap}, chance-corrected inter-rater reliability protocols auditing against kappa deflation \cite{norman2026reliability, cohen1960coefficient, landis1977measurement}, and cross-model transferability benchmarking \cite{wang2025promptbridge, sclar2024quantifying}.

While Section 6 established the architectural mechanics and CI/CD quality gate integration via a self-contained proof-of-concept pipeline (`promptsemver_poc.py`), this section formalizes the empirical study design, repository-scale data extraction harness, expert gold-standard annotation rubrics, and experimental methodologies required to evaluate PromptSemVer on production promptware.

```mermaid
flowchart TD
    subgraph DataExtraction["1. Repository Mining & Benchmark Curation"]
        A["GitHub Open-Source Corpus<br/>(92 Repositories, 24,800 Prompts — Li et al. 2026)"] --> B["AST & Markdown Extraction Engine<br/>(.md: 72.8%, .txt: 16.3%, Python AST)"]
        B --> C["Historical Revision Pairs<br/>⟨P_t, P_t+1⟩ (N = 450)"]
        D["RECAP Dynamic Constraint Streams<br/>(ADD / EDIT / DELETE — Deshpande et al. 2026)"] --> E["Synthetic & Controlled Stream Benchmark<br/>(Collateral Damage Testbed)"]
        C & E --> CORPUS["Integrated Benchmark Corpus D_eval<br/>(Stratified across 5 Mutation Categories)"]
    end

    subgraph GoldStandard["2. Chance-Corrected Expert Ground Truth (MVVP)"]
        CORPUS --> ANNOT["Triple-Blind Expert Panel (A1, A2, A3, A4)<br/>Ronanki et al. Desirability Dimensions"]
        ANNOT --> IRR["Inter-Rater Agreement Audit<br/>(Cohen's κ & Quadratic Weighted κ_w)"]
        IRR --> KAPPA_AUDIT["Kappa Deflation Audit (Norman et al. 2026)<br/>Δκ = Accuracy_raw - κ"]
        KAPPA_AUDIT --> GOLD["Adjudicated Gold Standard y*<br/>{PATCH, MINOR, MAJOR}"]
    end

    subgraph EvaluationPipeline["3. PromptSemVer Evaluation Harness"]
        GOLD --> STAGE1["Stage 1: Decidable PromptABI Subtyping<br/>Contravariant Inputs / Covariant Outputs<br/>(O(1) Time, 0 Model Calls)"]
        STAGE1 -- "ABI Incompatible" --> RES_MAJOR["Certified MAJOR<br/>(Immediate CI Termination)"]
        STAGE1 -- "ABI Compatible" --> STAGE2["Stage 2: Paired Non-Inferiority Engine<br/>Pinned Measurement Context M<br/>(Model, Dec Params, Eval Suite, Seed)"]
        STAGE2 --> POWER["Sample-Size Power Gate<br/>n ≥ n_needed(p_disc, p_floor, τ_p)"]
        POWER -- "n < n_needed" --> RES_NC["NOT CERTIFIED<br/>(CI Reaches Below -τ_m)"]
        POWER -- "n ≥ n_needed" --> STAT_TEST["Paired Proportions CI<br/>d̂ = (b - c)/n ± 1.96 · SE(d̂)"]
        STAT_TEST --> VERDICT["Certified Verdict v_cert<br/>{PATCH, MINOR, MAJOR}"]
    end

    subgraph RQAnalysis["4. Research Questions (RQ1–RQ4)"]
        VERDICT & GOLD --> RQ1["RQ1: Declared vs. Expert SemVer<br/>(Silent Regressions & Developer Discipline)"]
        VERDICT & GOLD --> RQ2["RQ2: Dual-Contract Diagnostic Accuracy<br/>(Precision, Recall, Macro-F1, Stage 1 Ablation)"]
        VERDICT & GOLD --> RQ3["RQ3: Power Gate & Noise Floors<br/>(Underpowered Regimes n=100 vs n=3000)"]
        VERDICT & GOLD --> RQ4["RQ4: Model-Relativity & Transferability<br/>(Cross-Model κ & Model Drifting Rates)"]
    end
```
*Figure 2: Comprehensive PromptSemVer empirical study methodology, combining repository-scale prompt mining, dynamic continual constraint streams, chance-corrected expert annotation, and multi-model statistical evaluation.*

---

### 7.1 Research Questions and Formal Hypotheses

Our empirical evaluation is structured around four primary research questions designed to investigate developer practices, diagnostic classification accuracy, sample size dynamics, and cross-model dependency:

* **RQ1 (Developer Versioning Discipline vs. Expert Ground Truth):**  
  *Research Question:* How frequently do declared prompt version bumps in production software repositories conform to expert software engineering consensus, and what is the nature and prevalence of developer-induced SemVer violations in prompt maintenance?
  * *Motivation:* In traditional software package ecosystems (e.g., Maven, npm, Cargo), empirical studies demonstrate widespread SemVer non-compliance, where library maintainers release breaking changes under patch or minor tags \cite{raemaekers2017semantic, decan2021what, kong2024towards}. Recent empirical investigations by Li et al. \cite{li2026understanding}, Aljohani and Do \cite{aljohani2025promptdebt}, and Tafreshipour et al. \cite{tafreshipour2025prompting} reveal that natural-language prompts suffer from an acute "Git impedance mismatch"—developers commit prompt modifications without structured documentation or compiler feedback. RQ1 establishes the baseline rate of silent breaking regressions ("under-bumping") in industrial promptware.
  * *Formal Hypothesis $H_1$:* Due to the complete absence of automated compilers and contract verification tools, developers exhibit poor chance-corrected agreement with expert semantic versioning (Cohen's $\kappa < 0.40$), with over 50% of real-world breaking prompt changes merged silently as unversioned commits or mislabeled as non-breaking `PATCH` or `MINOR` releases.

* **RQ2 (Dual-Contract Diagnostic Accuracy and PromptABI Ablation):**  
  *Research Question:* How accurately does PromptSemVer classify real-world prompt modifications into formal SemVer categories compared to expert consensus, and what proportion of breaking changes are intercepted by the zero-model-call `PromptABI` static subtyping check alone?
  * *Motivation:* Enterprise CI/CD pipelines require near-zero false safety rates ($\text{FSR} \approx 0$) while minimizing computational expenditure \cite{chishti2026test, maiorano2026automated}. RQ2 evaluates PromptSemVer's multi-class classification accuracy (Precision, Recall, Macro-$F_1$, and quadratic weighted kappa $\kappa_w$) against human expert ground truth. Furthermore, we conduct an ablation isolating Stage 1 (`PromptABI`) from Stage 2 (paired statistical testing) to quantify the exact API token savings and latency reductions enabled by static interface subtyping.
  * *Formal Hypothesis $H_2$:* PromptSemVer achieves high concordance with expert consensus (Macro-$F_1 > 0.88$, $\kappa_w > 0.85$, with False Safety Rate $\text{FSR} < 0.03$). Furthermore, Stage 1 static `PromptABI` subtyping intercepts $\ge 40\%$ of all breaking changes in $\mathcal{O}(1)$ time with zero model API calls, yielding a $>35\%$ reduction in overall continuous integration evaluation cost.

* **RQ3 (Sample Size Dynamics, Noise Floors, and Power Gate Viability):**  
  *Research Question:* What evaluation suite size $n$ is mathematically and empirically required to certify non-inferiority across realistic replicate noise floors, and how effectively does the sample-size power gate prevent premature or ungrounded releases?
  * *Motivation:* As established mathematically in Section 5 and demonstrated in `promptsemver_poc.py`, unpowered evaluation suites ($n=50$ or $n=100$) yield broad confidence intervals that encompass both positive improvements and catastrophic degradations. Furthermore, Deshpande et al. \cite{deshpande2026recap} demonstrate that prompt modifications induce severe "collateral damage" on existing capabilities. RQ3 empirically characterizes the interaction between empirical discordance $p_{\text{disc}}$, replicate noise floor $p_{\text{floor}}$, margin tightness $\tau_p$, and power gate suppression rates.
  * *Formal Hypothesis $H_3$:* Evaluating prompts under standard small-sample regimes ($n \le 100$) exhibits catastrophic statistical power ($1-\beta < 0.30$) when testing equivalence at $\tau_p = 0.02$. The PromptSemVer power gate suppresses $100\%$ of false `PATCH` certifications by strictly assigning `NOT CERTIFIED` whenever $n < n_{\text{needed}}$, preventing premature deployment.

* **RQ4 (Model-Relativity and Cross-Model Transferability Analysis):**  
  *Research Question:* To what extent do PromptSemVer behavioural certifications transfer across different foundation model architectures and families, and how does "Model Drifting" manifest when prompts are migrated?
  * *Motivation:* In Section 4, we proved that Part B behavioural contracts are strictly model-relative: $\mathcal{C}_{\text{beh}}(\mathcal{P}_{\text{new}}, \mathcal{P}_{\text{old}}; \mathcal{M})$. Wang et al. \cite{wang2025promptbridge} demonstrated that prompts exhibit severe performance degradation when ported across LLMs. RQ4 evaluates whether a prompt edit certified as `PATCH` under one foundation model remains a `PATCH` under alternative models, providing empirical proof for why model-agnostic prompt versioning is fundamentally invalid.
  * *Formal Hypothesis $H_4$:* Prompt certifications exhibit low cross-model concordance ($\kappa_{\text{cross-model}} < 0.35$). An edit certified as a backward-compatible `PATCH` under model $\mathcal{M}_A$ frequently triggers statistically significant regressions (`MAJOR`) under model $\mathcal{M}_B$ ($\text{Rate}_{\text{drift}} \ge 30\%$), establishing that prompt SemVer must remain pinned to a specific measurement context.

---

### 7.2 Mining Software Repositories (MSR) and Dynamic Benchmark Construction

To evaluate PromptSemVer on realistic, diverse, and representative promptware, we assemble an integrated benchmark corpus, $\mathcal{D}_{\text{eval}}$, combining real-world historical repository commits and dynamic continual constraint streams.

#### 7.2.1 Open-Source Repository Selection Criteria
Building upon the empirical repository mining protocols established by Li et al. \cite{li2026understanding}, Aljohani and Do \cite{aljohani2025promptdebt}, and Tafreshipour et al. \cite{tafreshipour2025prompting}, we crawl GitHub repositories utilizing the GitHub REST and GraphQL APIs. Candidate repositories must satisfy four strict inclusion criteria:
1. **Production Promptware Domain:** The repository implements production-grade LLM applications, autonomous multi-agent systems, prompt management pipelines, or enterprise NLP services (e.g., LangChain, LlamaIndex, AutoGPT, Semantic Kernel, vLLM, Instructor, Outlines, Aider, Continue, SWE-agent).
2. **Community Adoption and Maintenance Activity:** The repository possesses $\ge 250$ GitHub stars, $\ge 50$ forks, and an active development lifecycle spanning at least 12 months with $\ge 100$ commits.
3. **Structured Prompt Artifact Storage:** Following Li et al.'s findings that 72.8% of prompts in specialized repositories are stored in Markdown files and 16.3% in plain text, we target repositories maintaining prompts in dedicated text assets (`.md`, `.txt`, `.prompt`, `.yaml`, `.json`) or cleanly isolated Python constant declarations, avoiding entangled host-code logic.
4. **Reproducible Test or Execution Suites:** The repository contains input-output evaluation harnesses, domain test sets, or execution traces suitable for behavioral regression verification.

From an initial crawl of over 1,500 projects, we isolate **50 premier open-source repositories** spanning four major operational domains: Autonomous Agents & Tool Use (15 repos), Structured Schema Extraction (12 repos), Customer Support & Classification Triage (13 repos), and Automated Code Generation (10 repos).

#### 7.2.2 AST Parsing and Prompt Revision Pair Extraction
For each repository, we inspect the entire Git commit history. We extract contiguous prompt revision pairs:
$$\langle \mathcal{P}_t, \mathcal{P}_{t+1} \rangle$$
where $\mathcal{P}_t$ denotes the baseline prompt snapshot at commit $c_t$ and $\mathcal{P}_{t+1}$ denotes the mutated prompt snapshot at immediate successor commit $c_{t+1}$. 

To handle both external asset files and embedded Python strings, our extraction engine pairs a regex-based Markdown/YAML template parser with a Python Abstract Syntax Tree (AST) visitor:
* For `.py` files, the AST visitor identifies calls to prompt-construction libraries (e.g., `ChatPromptTemplate.from_template()`, `PromptTemplate()`, or raw string assignments to variables ending in `_PROMPT` or `_INSTRUCTION`).
* For each revision pair, the extraction engine extracts:
  * The raw prompt template strings $\mathcal{T}_t, \mathcal{T}_{t+1}$ and their SHA-256 digests;
  * Commit metadata: commit hash, author identity, timestamp, commit message, and linked pull request (PR) discussions;
  * Declared versioning signals: Git release tags (e.g., `v1.2.0 -> v1.2.1`), Conventional Commit prefixes (`fix:`, `feat:`, `feat!:`, `BREAKING CHANGE:`), or version keys in `pyproject.toml` or `package.json`;
  * Pinned execution parameters: target model name, temperature, top-$p$, and tool definitions extracted from surrounding configuration files.

#### 7.2.3 Incorporating Dynamic Constraint Streams (RECAP Benchmark Integration)
While historical Git commits capture real-world developer workflows, they are subject to uncontrolled confounding factors (e.g., simultaneous prompt and code changes). To complement our MSR corpus with a controlled, mathematically precise evaluation testbed, we incorporate the **RECAP benchmark framework** introduced by Deshpande et al. \cite{deshpande2026recap}. 

RECAP formalizes prompt evolution as a dynamic, sequential stream of typed constraint operations:
$$\mathcal{O}_{\text{stream}} = \langle o_1, o_2, \dots, o_m \rangle, \qquad o_k \in \{\texttt{ADD}, \texttt{EDIT}, \texttt{DELETE}\}$$
* **`ADD`:** Injects a new behavioral constraint or schema field (e.g., adding an output property or requiring citations).
* **`EDIT`:** Modifies the concrete value, threshold, or formulation of an existing constraint (e.g., altering maximum response length, changing classification confidence thresholds).
* **`DELETE`:** Deprecates and removes an existing constraint or output label.

By integrating RECAP constraint streams, we can systematically inject controlled constraint mutations into production prompts and precisely track item-level regression dynamics on unmodified constraints.

#### 7.2.4 Benchmark Stratification and Mutation Taxonomy
To ensure comprehensive coverage, our benchmark corpus $\mathcal{D}_{\text{eval}}$ is stratified into five balanced mutation categories ($n=90$ pairs per category, total $N = 450$ verified revision pairs):

1. **Category M1: Interface and Signature Mutations ($n=90$):** Adding, renaming, or removing input variable placeholders (e.g., `{customer_id}`, `{context}`); modifying input types; deleting or renaming categorical output classification labels; or altering tool parameter schemas.
2. **Category M2: Cosmetic Wording and Paraphrasing Refactorings ($n=90$):** Paraphrasing instructions for stylistic consistency without altering functional constraints (e.g., changing "Categorize the ticket" to "Please assign a category to this support ticket"), correcting typographical errors, reformatting markdown headers, or normalizing whitespace.
3. **Category M3: Constraint Elaboration and Prompt Smell Remediation ($n=90$):** Adding negative constraints ("Do not include preamble"), resolving conflicting instructions, clarifying ambiguous terminology, or resolving prompt smells identified by Ronanki et al. \cite{ronanki2024prompt}.
4. **Category M4: Few-Shot Demonstration Exemplar Mutations ($n=90$):** Adding new demonstration input-output exemplars, pruning stale examples, reordering few-shot pairs, or updating exemplar ground-truth annotations (identified by Aljohani and Do \cite{aljohani2025promptdebt} as a primary driver of prompt technical debt).
5. **Category M5: Capability and Task Expansions ($n=90$):** Extending prompts to handle novel sub-domains, adding new output categories, or integrating additional external API tools.

Table 8 summarizes the composition and structural characteristics of the curated $\mathcal{D}_{\text{eval}}$ corpus.

| Mutation Category | Total Pairs ($N$) | Storage Format (MD / TXT / Python AST) | Origin (MSR Commits / RECAP Streams) | Primary Risk Profile |
| :--- | :---: | :---: | :---: | :--- |
| **M1: Interface & Signature** | 90 | 48 / 18 / 24 | 60 MSR / 30 RECAP (`ADD`/`DEL`) | Breaking syntactic incompatibilities; parser crashes |
| **M2: Cosmetic Paraphrasing** | 90 | 66 / 14 / 10 | 90 MSR Commits | Replicate noise floor drift; subtle behavioral degradation |
| **M3: Constraint Remediation** | 90 | 62 / 16 / 12 | 55 MSR / 35 RECAP (`EDIT`) | Collateral damage on unedited constraints |
| **M4: Few-Shot Exemplars** | 90 | 70 / 12 / 8 | 90 MSR Commits | Attention displacement; formatting drift |
| **M5: Capability Expansion** | 90 | 54 / 14 / 22 | 60 MSR / 30 RECAP (`ADD`) | Feature addition; regression on legacy classes |
| **Total / Overall** | **450** | **300 / 74 / 76** | **355 MSR / 95 RECAP** | **Comprehensive Enterprise Spectrum** |

*Table 8: Summary of the curated empirical benchmark corpus $\mathcal{D}_{\text{eval}}$, stratified across mutation categories, asset storage formats, and provenance.*

---

### 7.3 Ground-Truth Expert Annotation and Inter-Rater Reliability Protocol

Because existing Git commit messages and version tags are notoriously undisciplined or completely omitted in prompt maintenance \cite{tafreshipour2025prompting, li2026understanding}, evaluating PromptSemVer requires an objective, high-integrity gold standard established by expert software engineers.

#### 7.3.1 Expert Panel Composition
We recruit an expert annotation panel comprising **four senior software engineering and machine learning researchers** (Annotators $A_1, A_2, A_3, A_4$), each possessing $\ge 5$ years of professional or post-doctoral experience in software architecture, API design, and enterprise LLM application engineering.

#### 7.3.2 Operational Annotation Rubric
Annotators evaluate each prompt revision pair against the formal SemVer 2.0.0 specification \cite{prestonwerner2013semver} mapped to promptware contracts:
* **`MAJOR` (Breaking Change):** Assigned if the modification violates interface backward compatibility (e.g., removes an existing input placeholder, introduces a mandatory parameter without a default value, removes or renames an expected output schema field or categorical label, deprecates an active tool) OR if the modification causes a demonstrable behavioral degradation in accuracy, safety, or domain compliance on existing workloads.
* **`MINOR` (Backward-Compatible Capability Expansion):** Assigned if the modification strictly preserves all existing interfaces and baseline behaviors, while adding support for optional input variables, expanding the output label space, adding new tool definitions, or demonstrably improving performance on edge cases without regressing existing functionality.
* **`PATCH` (Backward-Compatible Refactoring):** Assigned if the modification refactors prompt phrasing for clarity, fixes a typo, optimizes token consumption, or remediates a prompt smell without modifying external interfaces or altering operational output distributions beyond statistical equivalence ($\pm \tau_p$).

To eliminate subjective evaluator drift, annotators score prompt changes across the three core desirability dimensions established by Ronanki et al. \cite{ronanki2024prompt}:
1. *Accuracy:* Factual correctness and domain reasoning fidelity;
2. *Format Adherence:* Strict structural and schema compliance with downstream parsers;
3. *Relevance:* Semantic alignment without instruction drift or extraneous preamble.

#### 7.3.3 Triple-Blind Annotation Workflow
The annotation workflow enforces rigorous blinding:
1. **Calibration Phase:** All four annotators independently evaluate a shared calibration set of 30 prompt pairs. A joint review session is held to calibrate boundary interpretations (e.g., separating cosmetic `PATCH` rewording from `MINOR` quality enhancements) and standardize rubric application.
2. **Independent Dual-Blind Phase:** The remaining 420 prompt pairs are randomly partitioned such that each pair is independently evaluated by two distinct annotators. Annotators are strictly blinded to:
   * The developer's original commit message, PR discussions, and declared version tags;
   * The repository name, author identity, and project star count;
   * The automated verdicts produced by PromptSemVer.
3. **Adjudication Phase:** For pairs where the two annotators disagree, a formal adjudication panel is convened. Discrepant pairs are reviewed alongside a senior referee to reach an unambiguous consensus ground-truth label $y^* \in \{\text{PATCH}, \text{MINOR}, \text{MAJOR}\}$.

#### 7.3.4 Statistical Inter-Rater Reliability and the Kappa Deflation Audit
Recent empirical work by Norman, Rivera, and Hughes \cite{norman2026reliability} revealed that reporting raw percentage agreement in LLM evaluation creates deceptive illusions of reliability, masking substantial random-chance agreement and exhibiting severe **"kappa deflation"** ($\Delta \kappa = \text{Accuracy}_{\text{raw}} - \kappa \in [0.33, 0.41]$). 

To ensure methodological validity, we strictly adopt Norman et al.'s **Minimum Viable Validation Protocol (MVVP)**. We compute both unweighted Cohen's kappa ($\kappa$) \cite{cohen1960coefficient} and quadratic weighted kappa ($\kappa_w$) \cite{landis1977measurement}.

Let $K = 3$ denote the ordered SemVer categories ($\text{PATCH} = 1, \text{MINOR} = 2, \text{MAJOR} = 3$). Let $O_{ij}$ denote the observed proportion of prompt pairs classified into category $i$ by Annotator 1 and category $j$ by Annotator 2. Let $p_{i\cdot} = \sum_{j=1}^K O_{ij}$ and $p_{\cdot j} = \sum_{i=1}^K O_{ij}$ denote the marginal row and column proportions. The expected chance agreement $E_{ij}$ is:
$$E_{ij} = p_{i\cdot} \cdot p_{\cdot j}$$
The unweighted Cohen's $\kappa$ is defined as:
$$\kappa = \frac{p_o - p_e}{1 - p_e} = \frac{\sum_{i=1}^K O_{ii} - \sum_{i=1}^K E_{ii}}{1 - \sum_{i=1}^K E_{ii}}$$

Because SemVer categories represent an ordinal progression of operational risk ($\text{PATCH} < \text{MINOR} < \text{MAJOR}$), misclassifying a `MAJOR` breaking change as a `PATCH` represents a catastrophic reliability failure, whereas confusing `PATCH` with `MINOR` is an adjacent, less hazardous discrepancy. We apply the quadratic penalty weight matrix:
$$w_{ij} = \frac{(i - j)^2}{(K - 1)^2} = \frac{(i - j)^2}{4}$$
The quadratic weighted kappa $\kappa_w$ is formulated as:
$$\kappa_w = 1 - \frac{\sum_{i=1}^K \sum_{j=1}^K w_{ij} O_{ij}}{\sum_{i=1}^K \sum_{j=1}^K w_{ij} E_{ij}}$$

Following Landis and Koch \cite{landis1977measurement}, values of $\kappa \ge 0.81$ indicate "almost perfect agreement," $0.61 \le \kappa \le 0.80$ indicate "substantial agreement," and $\kappa < 0.40$ indicate "poor agreement." Furthermore, we report the Kappa Deflation Index:
$$\Delta \kappa = \left(\sum_{i=1}^K O_{ii}\right) - \kappa$$
to verify that reported agreement reflects genuine semantic alignment rather than marginal distribution skewness.

---

### 7.4 RQ1 Methodology: Empirical Audit of Declared vs. Expert Semantic Bumps

To answer **RQ1**, we quantify the extent to which real-world prompt modifications adhere to SemVer principles in industrial practice.

#### 7.4.1 Declared Bump Extraction
For each prompt revision pair $\langle \mathcal{P}_t, \mathcal{P}_{t+1} \rangle \in \mathcal{D}_{\text{eval}}$, we extract the declared version bump $v_{\text{declared}} \in \{\text{PATCH}, \text{MINOR}, \text{MAJOR}\}$ from:
1. Git release tags (e.g., `v2.1.3 -> v2.1.4` $\implies \text{PATCH}$);
2. Conventional Commit prefixes (`fix:` $\implies \text{PATCH}$, `feat:` $\implies \text{MINOR}$, `BREAKING CHANGE:` or `!:` $\implies \text{MAJOR}$);
3. Package manifest version bumps (`version = "..."` in `pyproject.toml` or `package.json`).

When a prompt was modified in a commit with no semantic tag, conventional prefix, or manifest update, it is categorized as *Unversioned*.

#### 7.4.2 Quantification of SemVer Violation Modes
We construct a contingency matrix cross-tabulating $v_{\text{declared}}$ against expert consensus $y^*$. We quantify three distinct failure modes:
1. **Silent Breaking Changes (Under-Bumping):** Releasing a breaking change ($y^* = \text{MAJOR}$) as `PATCH`, `MINOR`, or *Unversioned*. This constitutes the primary source of supply-chain failures in LLM systems.
2. **False Breaking Alarms (Over-Bumping):** Releasing a harmless refactoring ($y^* = \text{PATCH}$) under a `MAJOR` tag, forcing consumers into unnecessary audit cycles.
3. **Capability-Bugfix Conflation:** Mislabelling a `MINOR` expansion as a `PATCH` bugfix, or vice versa.

We calculate the developer-expert concordance rate, the unweighted kappa $\kappa_{\text{dev}}$, and the quadratic weighted kappa $\kappa_{w, \text{dev}}$. A low $\kappa_{\text{dev}} < 0.40$ rigorously confirms Hypothesis $H_1$.

---

### 7.5 RQ2 Methodology: Dual-Contract Diagnostic Accuracy and PromptABI Ablation

To answer **RQ2**, we evaluate PromptSemVer's automated classification performance against the expert gold standard $y^*$ and conduct an ablation isolating the contribution of static `PromptABI` subtyping.

#### 7.5.1 Execution of the Dual-Contract Pipeline
For each prompt revision pair $\langle \mathcal{P}_t, \mathcal{P}_{t+1} \rangle$, we execute PromptSemVer under the pinned measurement context:
$$\mathcal{M}_{\text{eval}} = \langle \mathcal{M}_{\text{GPT-4o}}, \mathbf{\theta}_{\text{zero\_temp}}, \mathcal{D}_{\text{test}}, \pi_{\text{fixed}} \rangle$$
where $\mathcal{D}_{\text{test}}$ comprises $n = 3,000$ test cases per prompt, with non-inferiority margins $\tau_p = 0.02, \tau_m = 0.03$, and significance parameters $\alpha = 0.05, 1-\beta = 0.80$.

The pipeline emits an automated verdict $v_{\text{cert}} \in \{\text{PATCH}, \text{MINOR}, \text{MAJOR}, \text{NOT CERTIFIED}\}$. Prompt pairs resulting in `NOT CERTIFIED` are tracked to evaluate test suite adequacy.

#### 7.5.2 Multi-Class Diagnostic Metrics
We evaluate PromptSemVer across standard multi-class classification metrics:
* **Per-Class Precision, Recall, and $F_1$:**
  $$\text{Precision}_c = \frac{\text{TP}_c}{\text{TP}_c + \text{FP}_c}, \quad \text{Recall}_c = \frac{\text{TP}_c}{\text{TP}_c + \text{FN}_c}, \quad F_{1, c} = \frac{2 \cdot \text{Precision}_c \cdot \text{Recall}_c}{\text{Precision}_c + \text{Recall}_c}$$
* **Macro-Averaged $F_1$:** $\text{Macro-}F_1 = \frac{1}{3} \sum_{c} F_{1, c}$.
* **False Safety Rate ($\text{FSR}$):** The proportion of breaking changes falsely certified as safe:
  $$\text{FSR} = \frac{\sum \mathbb{I}(v_{\text{cert}} \in \{\text{PATCH}, \text{MINOR}\} \wedge y^* = \text{MAJOR})}{\sum \mathbb{I}(y^* = \text{MAJOR})}$$
* **False Alarm Rate ($\text{FAR}$):** The proportion of backward-compatible edits falsely flagged as breaking:
  $$\text{FAR} = \frac{\sum \mathbb{I}(v_{\text{cert}} = \text{MAJOR} \wedge y^* \in \{\text{PATCH}, \text{MINOR}\})}{\sum \mathbb{I}(y^* \in \{\text{PATCH}, \text{MINOR}\})}$$

#### 7.5.3 Ablation Study: Stage 1 Static Subtyping vs. Stage 2 Statistical Engine
To assess the computational and diagnostic benefit of the dual-contract architecture, we compare three experimental conditions:
* **Condition 1 (Stage 1 Static Only):** Execute *only* `PromptABI` subtyping. Any prompt passing the ABI check is defaulted to `PATCH`. We measure what percentage of true breaking changes are intercepted with **zero model calls and $\mathcal{O}(1)$ time**.
* **Condition 2 (Stage 2 Statistical Only):** Bypass Stage 1 entirely and submit all prompt pairs directly to the Stage 2 paired non-inferiority testing engine. We measure the unnecessary token costs and execution latencies incurred when syntactic interface mismatches are evaluated via brute-force model inference.
* **Condition 3 (Full Integrated PromptSemVer):** The complete dual-contract pipeline.

We compute the **Compute Cost Reduction** ($\Delta \text{Cost}$) and **CI Latency Reduction** ($\Delta \text{Latency}$):
$$\Delta \text{Cost} = 1 - \frac{\text{Cost}(\text{Full Pipeline})}{\text{Cost}(\text{Statistical Only})}, \qquad \Delta \text{Latency} = 1 - \frac{\text{Latency}(\text{Full Pipeline})}{\text{Latency}(\text{Statistical Only})}$$

---

### 7.6 RQ3 Methodology: Sample Size Dynamics, Noise Floors, and Power Gate Viability

To answer **RQ3**, we investigate the mathematical necessity and operational efficacy of the sample-size power gate:
$$n \ge n_{\text{needed}} = \left\lceil \frac{(z_{1-\alpha/2} + z_{1-\beta})^2 \cdot \max(p_{\text{disc}}, p_{\text{floor}})}{\tau_p^2} \right\rceil$$

#### 7.6.1 Empirical Replicate Noise Floor Calibration
For each prompt in the benchmark, we execute twin replicate runs across $n = 1,000$ test cases under identical model configurations and temperature settings, varying only the random seed:
$$p_{\text{floor}} = \frac{1}{1000} \sum_{k=1}^{1000} \mathbb{I}\left(\mathcal{S}^{(1)}(\mathcal{P}, x_k) \neq \mathcal{S}^{(2)}(\mathcal{P}, x_k)\right)$$
We measure $p_{\text{floor}} $ across decoding configurations ($T \in \{0.0, 0.2, 0.5, 0.7, 1.0\}$) and greedy versus nucleus sampling, establishing the empirical noise distribution of LLM evaluations.

#### 7.6.2 Power Curve Simulation and Collateral Damage Detection
Using both the empirical benchmark pairs and parametric simulations (reproducing the mathematical apparatus of `promptsemver_poc.py`), we evaluate the statistical power ($1-\beta$) across:
* Sample sizes: $n \in \{50, 100, 250, 500, 1000, 2000, 3000, 5000\}$;
* Equivalence margins: $\tau_p \in \{0.01, 0.02, 0.03, 0.05\}$;
* Discordance levels: $p_{\text{disc}} \in \{0.02, 0.05, 0.10, 0.15, 0.20, 0.25\}$.

Furthermore, mapping to the RECAP benchmark \cite{deshpande2026recap}, we quantify the **Collateral Damage Rate (CDR)**:
$$\text{CDR}(\mathcal{P}_{t+1}, \mathcal{P}_t) = \frac{1}{|\mathcal{C}_{\text{unmodified}}|} \sum_{k \in \mathcal{C}_{\text{unmodified}}} \max\left(0, \, \text{Acc}_k(\mathcal{P}_t) - \text{Acc}_k(\mathcal{P}_{t+1})\right)$$
We measure the power gate's ability to intercept collateral regressions, verifying that PromptSemVer issues `NOT CERTIFIED` whenever $n < n_{\text{needed}}$ rather than emitting false `PATCH` certifications.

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
We select three state-of-the-art foundation models representing distinct model families, parameter scales, tokenizers, and alignment profiles:
1. **OpenAI GPT-4o:** Leading commercial frontier model;
2. **Anthropic Claude 3.5 Sonnet:** Frontier model renowned for precise instruction following and code synthesis;
3. **Meta Llama-3-70B-Instruct:** Leading open-weights foundation model.

For a representative subset of $n=150$ prompt revision pairs from $\mathcal{D}_{\text{eval}}$ (spanning all 5 mutation categories), we evaluate each pair independently under three pinned measurement contexts:
$$\mathcal{M}_A = \langle \text{GPT-4o}, \mathbf{\theta}_0, \mathcal{D}_{\text{test}}, \pi_0 \rangle$$
$$\mathcal{M}_B = \langle \text{Claude-3.5-Sonnet}, \mathbf{\theta}_0, \mathcal{D}_{\text{test}}, \pi_0 \rangle$$
$$\mathcal{M}_C = \langle \text{Llama-3-70B}, \mathbf{\theta}_0, \mathcal{D}_{\text{test}}, \pi_0 \rangle$$

Each evaluation is executed with $n = 3,000$ cases per model, producing three independent certified verdicts:
$$v_{\text{cert}}(\mathcal{M}_A), \quad v_{\text{cert}}(\mathcal{M}_B), \quad v_{\text{cert}}(\mathcal{M}_C)$$

#### 7.7.2 Quantifying Cross-Model Concordance and Model Drifting
We analyze the resulting verdicts along three dimensions:
1. **Pairwise Cross-Model Concordance:** We compute pairwise Cohen's kappa:
   $$\kappa(\mathcal{M}_A, \mathcal{M}_B), \quad \kappa(\mathcal{M}_A, \mathcal{M}_C), \quad \kappa(\mathcal{M}_B, \mathcal{M}_C)$$
2. **Model Drifting Regression Rate:** Building upon Wang et al. \cite{wang2025promptbridge}, we quantify the rate of *asymmetric behavioral regressions*, where a prompt refactoring is certified as a non-breaking `PATCH` or `MINOR` under its native source model ($\mathcal{M}_A$), but causes a statistically significant regression (`MAJOR`) when executed on target model ($\mathcal{M}_B$):
   $$\text{Rate}_{\text{drift}}(\mathcal{M}_A \to \mathcal{M}_B) = \frac{\sum \mathbb{I}\left(v_{\text{cert}}(\mathcal{M}_A) \in \{\text{PATCH}, \text{MINOR}\} \wedge v_{\text{cert}}(\mathcal{M}_B) = \text{MAJOR}\right)}{\sum \mathbb{I}\left(v_{\text{cert}}(\mathcal{M}_A) \in \{\text{PATCH}, \text{MINOR}\}\right)}$$
3. **Interface vs. Behavioral Portability:** We isolate whether cross-model disagreements arise from interface incompatibilities (which are invariant across models under standard JSON schema parsing) or behavioral sensitivity (tokenization nuances and instruction-following differences).

A high Model Drifting rate ($\text{Rate}_{\text{drift}} \ge 30\%$) provides definitive empirical confirmation of Hypothesis $H_4$, establishing that behavioral semantic versioning must remain pinned to a specific measurement context.

---

### 7.8 Summary of Experimental Methodology and Evaluation Metrics

Table 9 synthesizes the entire empirical methodology, linking research questions, evaluation metrics, statistical formulas, and newly integrated literature baselines.

| Research Question | Evaluated Dimensions | Quantitative Metrics & Formal Formulations | Primary Literature Grounding |
| :--- | :--- | :--- | :--- |
| **RQ1: Developer SemVer vs. Expert Consensus** | Silent breaking changes; Developer versioning discipline; SemVer non-compliance. | $\kappa_{\text{dev}} = \frac{p_o - p_e}{1 - p_e}$; Quadratic weighted $\kappa_{w, \text{dev}}$; Silent breaking change rate; Under-bumping rate. | Li et al. (IEEE Software 2026), Aljohani & Do (EASE 2025), Tafreshipour et al. (MSR 2025), Norman et al. (2026). |
| **RQ2: Dual-Contract Diagnostic Accuracy** | Multi-class classification fidelity; Stage 1 static subtyping efficacy; Cost reduction. | Precision, Recall, Macro-$F_1$; $\kappa_w$; False Safety Rate ($\text{FSR}$); False Alarm Rate ($\text{FAR}$); $\Delta \text{Cost} = 1 - \frac{\text{Cost}_{\text{dual}}}{\text{Cost}_{\text{stat}}}$. | Deshpande et al. (EMNLP 2026), Ronanki et al. (CAIN 2024), Preston-Werner (2013), `promptsemver_poc.py`. |
| **RQ3: Sample Size Dynamics & Power Gate** | Replicate noise floors; Underpowered CI failure; Collateral damage detection. | $p_{\text{floor}} = \frac{1}{n} \sum \mathbb{I}(\mathcal{S}^{(1)} \neq \mathcal{S}^{(2)})$; Power ($1-\beta$); Power gate suppression rate; RECAP $\text{CDR}$. | Deshpande et al. (EMNLP 2026), Connor (1987), Newcombe (1998), Tango (1998), `promptsemver_poc.py`. |
| **RQ4: Model-Relativity & Transferability** | Cross-model SemVer concordance; Asymmetric behavioral regressions. | Pairwise $\kappa_{\text{cross-model}}$; $\text{Rate}_{\text{drift}}(\mathcal{M}_A \to \mathcal{M}_B)$; Interface vs. behavioral discordance ratio. | Wang et al. (arXiv 2025), Sclar et al. (ICLR 2024), Cacioli (arXiv 2026). |

*Table 9: Overview of the PromptSemVer empirical study methodology, linking research questions, mathematical metrics, and literature baselines.*

---

### 7.9 Open Science Replication Package and Artifact Availability

To uphold the highest standards of scientific reproducibility and open science, all artifacts developed in this empirical study will be made publicly available upon publication in an open-source GitHub repository and permanently archived on Zenodo:
1. **MSR Benchmark Corpus ($\mathcal{D}_{\text{eval}}$):** The complete corpus of 450 prompt revision pairs, raw commit diffs, extracted markdown/AST templates, and linked pull request metadata.
2. **RECAP Constraint Stream Harness:** Implementations of the sequential constraint mutation streams and collateral damage evaluation scripts.
3. **Expert Annotation Guidelines and Raw Telemetry:** The complete annotation guidebook, blinded evaluator scorecards, inter-rater reliability calculation scripts, and adjudication transcripts.
4. **Automated Evaluation Pipelines:** The fully executable PromptSemVer reference implementation, integrating `PromptABI` static subtyping, paired non-inferiority testing, power gate calculation, and OCI artifact registry packaging.
5. **Statistical Replication Scripts:** Python and R scripts reproducing all contingency matrices, confidence intervals, power curves, kappa deflation audits, and cross-model concordance matrices.
