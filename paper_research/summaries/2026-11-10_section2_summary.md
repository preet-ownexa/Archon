# Daily Literature Summary: 2026-11-10 (Day 2)

**Target Paper Section:** Section 2: Related Work — Semantic Versioning, API Contracts & Breaking Changes  
**Theme:** SemVer specification compliance, syntactic vs. behavioural breaking changes in software libraries, contravariance/covariance in interface contracts, and behavioral subtyping.  
*(Note: Day 1's literature summary covering Section 1 is archived in [`2026-11-10_section1_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section1_summary.md)).*

---

## 1. Researched Academic Papers

### Paper 1: Semantic Versioning and Impact of Breaking Changes in the Maven Repository
* **Authors:** Steven Raemaekers, Arie van Deursen, Joost Visser
* **Year:** 2017
* **Venue:** IEEE Transactions on Software Engineering (TSE), Vol. 43, No. 1, pp. 60–85
* **Link / DOI:** [DOI: 10.1109/TSE.2016.2584050](https://doi.org/10.1109/TSE.2016.2584050) / [IEEE Xplore](https://ieeexplore.ieee.org/document/7501861/)
* **Key Findings:**
  1. Conducted the definitive, large-scale empirical study on Semantic Versioning (SemVer) compliance across 148,201 jar library releases spanning 7 years of Maven Central repository history.
  2. Measured binary breaking changes using the Clirr bytecode analyzer and discovered pervasive violations of the SemVer contract: **35.7% of all minor releases and 24.0% of patch releases introduced at least one breaking change**.
  3. Revealed that the proportion of releases containing breaking changes was statistically indistinguishable between major releases (35.8%) and minor releases (35.7%), demonstrating that in practice, declared SemVer numbers failed to signal backward compatibility.
  4. Demonstrated that voluntary adoption of SemVer does not lead to measurable compliance improvements over time without automated static analysis tools and programmatic release gates.
  5. Documented widespread mismanagement of deprecation tags: APIs were routinely deleted without prior deprecation warnings, while deprecated methods frequently remained indefinitely without retirement.
* **Exact Connection to PromptSemVer:**
  * **Empirical Validation of the Need for Enforcement:** Raemaekers et al. prove that even in statically typed, compiled Java libraries where bytecode signatures and automated linters are ubiquitous, human maintainers break backward compatibility in over one-third of non-major releases. In prompt engineering—where no compilers, ASTs, or bytecode exist—human-assigned SemVer numbers are guaranteed to collapse into ungrounded fiction.
  * **Justification for Automated Gating:** PromptSemVer translates Raemaekers et al.'s recommendation for automated gatekeeping into the prompt ecosystem, replacing subjective developer judgment with automated, reproducible verification gates.

---

### Paper 2: Experience Paper: A Study on Behavioral Backward Incompatibilities of Java Software Libraries
* **Authors:** Shaikh Mostafa, Rodney Rodriguez, Xiaoyin Wang
* **Year:** 2017
* **Venue:** Proceedings of the 26th ACM SIGSOFT International Symposium on Software Testing and Analysis (ISSTA 2017), pp. 215–225
* **Link / DOI:** [DOI: 10.1145/3092703.3092721](https://doi.org/10.1145/3092703.3092721) / [ACM Digital Library](https://dl.acm.org/doi/10.1145/3092703.3092721)
* **Key Findings:**
  1. Formalized the concept of **Behavioral Backward Incompatibilities (BBIs)**: library updates that maintain 100% syntactic and binary compatibility (method signatures, parameter types, and return types remain untouched) but fundamentally alter runtime semantics, internal state transitions, or return value contents, crashing client applications or introducing silent logic bugs.
  2. Investigated 12 popular Java libraries across 127 releases, identifying 138 confirmed real-world BBIs.
  3. Proved that **100% of BBIs completely bypass static signature checkers** (e.g., Clirr, JApiCmp). Traditional compile-time static analysis is fundamentally blind to behavioral regressions.
  4. Categorized BBIs into distinct failure modes: Return-Value Modifications (42.8%), Pre-condition & Post-condition Shifts (29.7%), and State & Side-Effect Inconsistencies (27.5%).
  5. Demonstrated that existing unit test suites frequently fail to detect BBIs due to inadequate edge-case coverage and reliance on coarse-grained assertions.
* **Exact Connection to PromptSemVer:**
  * **The Theoretical Dual-Contract Foundation:** Mostafa et al.'s formal distinction between syntactic compatibility and behavioral compatibility directly validates PromptSemVer's architectural split between Part A (`PromptABI`) and Part B (Statistical Behavioural Contract).
  * **Connection to Part A (`PromptABI`):** Just as binary signature checking only catches syntactic changes, `PromptABI` catches structural parameter/label/tool breaks at commit time.
  * **Connection to Part B (Statistical Behavioural Contract):** Prompts are the ultimate manifestation of BBIs: a developer alters phrasing without changing input/output schema parameters, passing `PromptABI`, yet runtime model behavior regresses. While Mostafa et al. noted that catching BBIs in traditional software is hamstrung by incomplete unit tests, PromptSemVer resolves this for promptware by deploying paired non-inferiority testing over a pinned golden evaluation suite $\mathcal{D}_{\text{eval}}$ with an automated sample-size power gate to ensure behavioral BBIs are caught with certified statistical power ($1 - \beta \ge 0.80$).

---

### Paper 3: Towards Better Comprehension of Breaking Changes in NPM Ecosystem
* **Authors:** Dezhen Kong, Jiakun Liu, Lingfeng Bao, David Lo
* **Year:** 2024
* **Venue:** ACM Transactions on Software Engineering and Methodology (TOSEM), Vol. 34, No. 1, pp. 1–32
* **Link / DOI:** [DOI: 10.1145/3698835](https://doi.org/10.1145/3698835) / [ACM Digital Library](https://dl.acm.org/doi/10.1145/3698835)
* **Key Findings:**
  1. Conducted an extensive empirical analysis of breaking changes within the npm ecosystem, examining 1,089 breaking change commits across popular JavaScript and TypeScript packages.
  2. Discovered that in dynamically typed ecosystems, **behavioral and schema-level breaking changes account for over 64% of all breaking instances**, dwarfing simple identifier or export removals.
  3. Revealed that **transitive dependencies are the leading source of production breakages**: downstream clients rarely break from direct API calls, but rather from subtle behavioral shifts deep within transitive dependency trees where SemVer ranges (`^` and `~`) auto-pulled "safe" minor/patch updates.
  4. Identified severe developer cognitive friction: maintainers frequently push breaking changes in patch/minor versions because they misinterpret downstream client expectations and lack explicit behavioral contracts.
* **Exact Connection to PromptSemVer:**
  * **Ecosystem Dynamics of Promptware:** Enterprise LLM applications behave exactly like npm dependency graphs—prompts are composed modularly across multi-agent chains, RAG pipelines, and downstream JSON parsers.
  * **Protection Against Transitive Breakages:** Kong et al. demonstrate that allowing uncertified minor/patch bumps into dependency registries causes cascading production failures. PromptSemVer's registry gate prevents unverified prompt updates from entering production pipelines, protecting composite multi-prompt pipelines from silent transitive breakages.

---

### Paper 4: Contracts for Higher-Order Functions
* **Authors:** Robert Bruce Findler, Matthias Felleisen
* **Year:** 2002
* **Venue:** Proceedings of the Seventh ACM SIGPLAN International Conference on Functional Programming (ICFP 2002), pp. 48–59 (ICFP Most Influential Paper Award 2012)
* **Link / DOI:** [DOI: 10.1145/581478.581484](https://doi.org/10.1145/581478.581484) / [ACM Digital Library](https://dl.acm.org/doi/10.1145/581478.581484)
* **Key Findings:**
  1. Established the foundational mathematical framework for software contracts in higher-order programming languages, extending Bertrand Meyer's Design by Contract (DbC).
  2. Formalized the **variance rules of behavioral contracts**: contracts governing function inputs are **contravariant**, while contracts governing function outputs are **covariant** (the even-odd position rule).
  3. Formalized **blame assignment**: when a software contract is violated at runtime, the monitoring system must deterministically assign blame to either the caller (client) or the callee (supplier) based on whether the precondition (input) or postcondition (output) failed.
  4. Proved that contract checking preserves type safety and enables modular verification across independent software component boundaries.
* **Exact Connection to PromptSemVer:**
  * **Mathematical Grounding for `PromptABI` Subtyping:** Findler & Felleisen's contravariance/covariance formulation directly governs PromptSemVer's `abi_compatible(old, new)` implementation:
    * *Inputs ($\mathcal{I}$):* Contravariant. An updated prompt $P_{\text{new}}$ can accept a broader set of inputs (e.g., adding optional parameters with default values), but must never drop required inputs or add mandatory parameters without defaults. If it does, caller preconditions are violated, triggering an immediate `MAJOR` verdict.
    * *Outputs ($\mathcal{O}$):* Covariant. An updated prompt $P_{\text{new}}$ must fulfill or refine the promised output set $\mathcal{L}_{\text{old}}$ or JSON schema $\mathcal{S}_{\text{old}}$. Renaming or dropping an output label (as in PoC edit E1) violates the callee's postcondition contract, triggering an immediate `MAJOR` verdict with zero inference cost.
    * *Tools ($\mathcal{T}$):* Subset preservation ($\mathcal{T}_{\text{old}} \subseteq \mathcal{T}_{\text{new}}$). Dropping a callable function signature breaks downstream agent capabilities.

---

## 2. Synthesis & Integration Strategy for Section 2

Section 2 of `paper_draft.md` will be structured into four rigorous subsections:

1. **Section 2.1: Semantic Versioning in Traditional Software Ecosystems**
   - Review Preston-Werner's SemVer specification \cite{prestonwerner2013semver}.
   - Synthesize empirical findings from Raemaekers et al. (TSE 2017) \cite{raemaekers2017semantic} on Maven Central and Kong et al. (TOSEM 2024) \cite{kong2024towards} on npm.
   - Highlight the chronic failure of human-assigned SemVer in practice (over 35% violation rates in minor releases), establishing that versioning cannot rely on voluntary convention.

2. **Section 2.2: The Syntactic vs. Behavioural Breaking Change Dichotomy**
   - Ground the conceptual boundary between syntactic compatibility (signatures, ASTs) and behavioral compatibility using Mostafa et al. (ISSTA 2017) \cite{mostafa2017behavioral}.
   - Demonstrate that static type checkers and compiler linters are intrinsically incapable of detecting Behavioral Backward Incompatibilities (BBIs).
   - Frame prompts as pure behavioral artifacts where *every* modification is a potential BBI that evades traditional static analysis.

3. **Section 2.3: Software Contracts, Behavioral Subtyping, and Interface Variance**
   - Formulate the type-theoretic foundations of interface contracts based on Liskov & Wing (TOPLAS 1994) \cite{liskov1994behavioral} and Findler & Felleisen (ICFP 2002) \cite{findler2002contracts}.
   - Define contravariance on inputs and covariance on outputs for interface specifications.
   - Map these formal rules directly to PromptSemVer's `PromptABI`, explaining how static schema diffing achieves $\mathcal{O}(1)$ commit-time verification of breaking structural changes with zero LLM inference calls.

4. **Section 2.4: Bridging the Gap: Why Promptware Demands a Dual Contract**
   - Contrast traditional software (which has strong syntactic checks but weak behavioral checks) with prompt engineering (which historically has had neither).
   - Show how PromptSemVer establishes the first unified framework that pairs decidable static interface checks (`PromptABI`) with statistically certified behavioral contracts (paired non-inferiority + power gating).
