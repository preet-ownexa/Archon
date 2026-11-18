# Daily Literature Summary: 2026-11-11 (Cycle 2 — Section 2)

**Target Paper Section:** Section 2: Related Work — Semantic Versioning, API Contracts & Breaking Changes (Cycle 2 Literature Expansion & Empirical Refinement)  
**Theme:** SemVer compliance in package ecosystems, ecosystem-wide dependency constraints, cost negotiation of API breakage, empirical motivations for developer breaking changes, dynamic type regression testing, and contractual variance.  

---

## 1. Researched Academic Papers

### Paper 1: How to Break an API: Cost Negotiation and Community Values in Three Software Ecosystems
* **Authors:** Christopher Bogart, Christian Kästner, James Herbsleb, Ferdian Thung
* **Year:** 2016
* **Venue:** Proceedings of the 24th ACM SIGSOFT International Symposium on Foundations of Software Engineering (FSE 2016), pp. 109–120
* **Link / DOI:** [DOI: 10.1145/2950290.2950325](https://doi.org/10.1145/2950290.2950325) / [ACM Digital Library](https://dl.acm.org/doi/10.1145/2950290.2950325)
* **Key Findings:**
  1. Investigated how software communities negotiate the asymmetric costs of API breaking changes across three major software ecosystems with contrasting cultural values: Eclipse (stability-first), R/CRAN (downstream-user accessibility), and Node.js/npm (developer agility and rapid iteration).
  2. Discovered that **API breakage is fundamentally a socio-technical cost negotiation**: an upstream library producer enjoys immediate local benefits from breaking an API (e.g., refactoring code, eliminating legacy baggage), while offloading the collective rework and debugging costs onto thousands of downstream consumers.
  3. Proved that in decentralized, fast-moving ecosystems (such as npm), reliance on voluntary SemVer without automated verification tools leads to severe systemic fragility, where downstream maintainers struggle to anticipate whether an upstream update will break their builds.
  4. Found that tool support (such as automated breaking change detectors, CI gating, and explicit contract declarations) dramatically lowers negotiation friction and aligns developer behavior with backward-compatibility goals.
* **Exact Connection to PromptSemVer:**
  * **Asymmetric Cost of Prompt Evolution:** In current enterprise LLM development, prompt engineers experience the exact dynamic identified by Bogart et al. A prompt engineer modifies a prompt in a shared repository to improve an internal metric or simplify instructions, completely unaware of the downstream parsing failures or classification regressions inflicted on downstream pipelines.
  * **Automated Cost Protection:** PromptSemVer serves as the automated cost negotiation mechanism that npm and early ecosystems lacked. By evaluating `PromptABI` at commit time and certifying statistical behavioral non-inferiority before release, PromptSemVer prevents upstream prompt authors from externalizing breaking costs onto downstream agents and consumers.

---

### Paper 2: Why and How Java Developers Break APIs
* **Authors:** Aline Brito, Laerte Xavier, André Hora, Marco Tulio Valente
* **Year:** 2018
* **Venue:** Proceedings of the 25th IEEE International Conference on Software Analysis, Evolution and Reengineering (SANER 2018), pp. 255–265
* **Link / DOI:** [DOI: 10.1109/SANER.2018.8330214](https://doi.org/10.1109/SANER.2018.8330214) / [IEEE Xplore](https://ieeexplore.ieee.org/document/8330214)
* **Key Findings:**
  1. Tracked breaking changes across hundreds of popular Java libraries on GitHub using fine-grained AST differencing (`APIDiff`) and conducted real-time "firehouse interviews" with developers immediately after breaking changes were committed.
  2. Uncovered the empirical distribution of developer motivations for breaking APIs:
     * **Implementing New Features (32%):** The leading cause; developers alter interfaces to support new capabilities.
     * **API Simplification (29%):** Refactoring to reduce interface surface area and remove redundant parameters.
     * **Improving Maintainability (24%):** Internal architectural cleanup and technical debt reduction.
     * **Bug Fixing (5%):** Correcting erroneous logic that necessitated signature shifts.
  3. Discovered that **developers routinely skip formal deprecation cycles**: maintainers frequently delete or alter methods directly because maintaining dual parallel code paths imposes substantial maintenance overhead.
  4. Revealed a profound cognitive bias: developers consistently underestimate the migration effort required by downstream clients, believing their breaking changes are minor or trivial to adapt to.
* **Exact Connection to PromptSemVer:**
  * **Direct Mapping to Prompt Engineering Behaviors:** Brito et al.'s empirical taxonomy maps one-to-one to prompt maintenance practices. In prompt engineering, prompt refactorings are rarely pure bug fixes; authors predominantly rewrite prompts to add capabilities (Edit E3: adding a `billing` classification label and new examples) or to simplify/refactor wording (Edit E1: renaming `escalate` to `escalation`; Edit E2: rewording sentences for readability).
  * **Enforcement Over Deprecation Neglect:** Just as Java developers avoid deprecation due to maintenance overhead, prompt authors almost never maintain versioned deprecation notices for prompt templates. PromptSemVer's `PromptABI` catches parameter and label deletions at commit time (Edit E1) with $\mathcal{O}(1)$ complexity, enforcing semantic discipline without burdening authors with manual deprecation bookkeeping.

---

### Paper 3: What Do Package Dependencies Tell Us About Semantic Versioning?
* **Authors:** Alexandre Decan, Tom Mens
* **Year:** 2021
* **Venue:** IEEE Transactions on Software Engineering (TSE), Vol. 47, No. 6, pp. 1226–1240
* **Link / DOI:** [DOI: 10.1109/TSE.2019.2918315](https://doi.org/10.1109/TSE.2019.2918315) / [IEEE Xplore](https://ieeexplore.ieee.org/document/8718617)
* **Key Findings:**
  1. Conducted an ecosystem-wide longitudinal analysis of dependency constraints across four major open-source ecosystems: Cargo (Rust), npm (JavaScript), Packagist (PHP), and Rubygems (Ruby).
  2. Formalized the analysis of dependency constraint permissiveness, demonstrating that over-permissive constraints (e.g., wildcards `*` or loose upper bounds) frequently expose applications to unexpected breaking changes, while over-restrictive constraints (e.g., strict exact pinning `=x.y.z`) induce severe technical lag and dependency lock-in.
  3. Identified the **"Initial Development" (0.y.z) Trap**: in early-stage packages (`< 1.0.0`), SemVer specifies that anything may break at any time. Yet ecosystem developers routinely treat `0.y.z` minor/patch updates as safe to auto-update, leading to rampant production failures ("lost in zero space").
  4. Demonstrated that verifying code compatibility between arbitrary package releases is practically undecidable without specialized static or dynamic evaluation, highlighting the necessity of community-level consensus and automated validation tooling.
* **Exact Connection to PromptSemVer:**
  * **Rescuing Promptware from the "Zero Space" Trap:** Currently, the entire prompt engineering ecosystem exists in an unregulated "zero space": prompt templates lack formal semantic versioning, and developers either rigidly pin commit hashes (inducing extreme technical lag and preventing safety fixes from propagating) or pull latest prompts dynamically (risking catastrophic breakage).
  * **Decidable SemVer for Prompts:** Decan and Mens observe that software compatibility is generally undecidable; PromptSemVer resolves this for promptware by explicitly splitting the problem into a decidable syntactic interface (`PromptABI`, evaluated in $\mathcal{O}(1)$ time) and an empirical statistical confidence certificate ($95\%$ non-inferiority CI with a power gate).

---

### Paper 4: Type Regression Testing to Detect Breaking Changes in Node.js Libraries
* **Authors:** Gianluca Mezzetti, Anders Møller, Martin Toldam Torp
* **Year:** 2018
* **Venue:** 32nd European Conference on Object-Oriented Programming (ECOOP 2018), LIPIcs Vol. 107, pp. 7:1–7:24
* **Link / DOI:** [DOI: 10.4230/LIPIcs.ECOOP.2018.7](https://doi.org/10.4230/LIPIcs.ECOOP.2018.7) / [Dagstuhl LIPIcs](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ECOOP.2018.7)
* **Key Findings:**
  1. Tackled the problem of detecting breaking changes in dynamically typed languages (JavaScript/Node.js) where static signatures, class definitions, and compiler type declarations are absent.
  2. Formulated **Type Regression Testing**: an automated technique that dynamically exercises library APIs, observes parameter and return types across execution traces, synthesizes interface type constraints, and flags type regressions across versions.
  3. Demonstrated that untyped libraries suffer from silent interface drift where functions unexpectedly change return types, add mandatory parameters, or stop accepting previously valid object structures, breaking client code at runtime.
* **Exact Connection to PromptSemVer:**
  * **Bridging Untyped Artifacts to Structured Contracts:** Prompt engineering is even more dynamic than JavaScript: prompt templates are raw strings without runtime type checks. Mezzetti et al. proved that dynamic and untyped artifacts require synthesized interface specifications to detect breaking regressions.
  * **`PromptABI` as the Static Type Guard:** PromptSemVer's `PromptABI` provides the explicit structural typing layer that promptware inherently lacks. By formalizing input types, required parameter flags, output label spaces, and JSON schemas, `PromptABI` turns what would be dynamic, runtime prompt failures into statically decidable interface violations at PR creation time.

---

## 2. Synthesis & Integration Strategy for Section 2 (Cycle 2 Refinement)

In this second research cycle, Section 2 of `paper_draft.md` is expanded from a high-level review into an exhaustive, multi-dimensional conceptual foundation that interweaves classical type theory, empirical repository mining, socio-technical ecosystem dynamics, and dynamic type testing:

1. **Section 2.1: Semantic Versioning in Traditional Software Ecosystems: Theory vs. Practice**
   * Integrate Preston-Werner (SemVer 2.0.0), Raemaekers et al. (TSE 2017), Kong et al. (TOSEM 2024), and Decan & Mens (TSE 2021).
   * Detail the ecosystem dynamics across Cargo, npm, Packagist, Rubygems, and Maven.
   * Contrast the theoretical guarantees of SemVer with empirical failure modes: permissive dependency ranges, transitive breakages, and the "initial development" (`0.y.z`) trap.
   * Frame prompt engineering as an ecosystem currently trapped in "zero space" with zero formal versioning discipline.

2. **Section 2.2: The Syntactic vs. Behavioural Breaking Change Dichotomy: Developer Motivations and BBI Realities**
   * Integrate Mostafa et al. (ISSTA 2017), Brito et al. (SANER 2018), and Bogart et al. (FSE 2016).
   * Expand on the empirical motivations for breaking changes: 32% new features, 29% simplification, 24% maintainability, and the widespread practice of skipping deprecation due to maintenance overhead.
   * Formulate Bogart et al.'s cost negotiation thesis: how API breakage asymmetrically externalizes costs onto downstream consumers, and how prompt engineers unwittingly do this whenever they tweak prompt instructions.
   * Contrast syntactic breaks (detectable via AST diffing) with Behavioral Backward Incompatibilities (BBIs), proving that prompt modifications are intrinsically pure BBIs that evade all static compilers.

3. **Section 2.3: Software Contracts, Behavioural Subtyping, and Interface Variance: Grounding `PromptABI`**
   * Ground the formal contract architecture in Meyer (DbC 1992), Liskov & Wing (TOPLAS 1994), and Findler & Felleisen (ICFP 2002).
   * Integrate Mezzetti et al. (ECOOP 2018) to explain how untyped interfaces can be bound by contract systems.
   * Formulate the mathematical definitions of `PromptABI` covariance and contravariance:
     * Contravariance on inputs ($\mathcal{I}_{\text{old}} \sqsubseteq \mathcal{I}_{\text{new}}$).
     * Covariance on outputs ($\mathcal{O}_{\text{new}} \sqsubseteq \mathcal{O}_{\text{old}}$).
     * Tool manifest subset preservation ($\mathcal{T}_{\text{old}} \subseteq \mathcal{T}_{\text{new}}$).
   * Connect these formal definitions directly to PoC Edit E1 (`escalate` $\to$ `escalation`), explaining how static $\mathcal{O}(1)$ evaluation provides an instant gate with zero LLM API expense.

4. **Section 2.4: From Code to Prompts: The Tripartite Dilemma of Promptware**
   * Synthesize Table 2.1 into an expanded comparative matrix spanning traditional compiled software, dynamic package ecosystems, unregulated prompt engineering, and PromptSemVer.
   * Highlight the tripartite dilemma of promptware: (1) lack of static syntax/type checking, (2) stochastic neural runtime execution, and (3) asymmetric downstream breakage costs.
   * Establish why PromptSemVer's dual contract—decidable `PromptABI` plus statistically certified paired non-inferiority—is both necessary and sufficient to solve this tripartite dilemma.
