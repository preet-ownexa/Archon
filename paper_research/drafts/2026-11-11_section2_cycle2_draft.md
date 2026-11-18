## 2. Related Work: Semantic Versioning, API Contracts, and Breaking Changes

To place PromptSemVer within its proper academic lineage, we conduct an exhaustive, multi-dimensional review across four foundational software engineering disciplines:
1. **Semantic Versioning and Ecosystem Dependency Dynamics:** Theoretical evolution guarantees versus empirical compliance rates, permissive constraint propagation, and the "initial development" version trap across package registries \cite{prestonwerner2013semver, raemaekers2017semantic, kong2024towards, decan2021package}.
2. **The Socio-Technical Cost Negotiation of API Breakage:** How upstream library producers and downstream consumers negotiate the asymmetric costs of interface modifications, developer motivations for introducing breaking changes, and the systematic abandonment of deprecation pathways \cite{bogart2016break, brito2018why}.
3. **The Syntactic vs. Behavioural Breaking Change Dichotomy:** Compiler-detectable structural modifications versus silent Behavioral Backward Incompatibilities (BBIs) and dynamic type regressions \cite{mostafa2017behavioral, mezzetti2018type}.
4. **Formal Software Contracts, Behavioural Subtyping, and Interface Variance:** Mathematical formulations of behavioral subtyping, contravariant preconditions, covariant postconditions, and blame assignment in component interfaces \cite{meyer1992applying, liskov1994behavioral, findler2002contracts}.

We conclude by analyzing the tripartite dilemma of promptware, demonstrating why foundation-model-powered software artifacts invalidate the core assumptions of classical versioning systems and fundamentally require a dual-contract architecture.

---

### 2.1 Semantic Versioning in Traditional Software Ecosystems: Theory vs. Empirical Practice

Semantic Versioning (SemVer 2.0.0) \cite{prestonwerner2013semver} serves as the universal social and technical specification for expressing component evolution and backward-compatibility boundaries in modern software engineering. By standardizing release identifiers into a three-component numerical tuple `MAJOR.MINOR.PATCH`, SemVer formalizes a tripartite compatibility promise:
$$\text{Version Bump} = 
\begin{cases} 
\text{PATCH} \; (x.y.z \to x.y.z+1) & \text{Backward-compatible bug fixes and internal refactorings} \\
\text{MINOR} \; (x.y.z \to x.y+1.0) & \text{Backward-compatible additions of new public functionality} \\
\text{MAJOR} \; (x.y.z \to x+1.0.0) & \text{Backward-incompatible modifications or breaking interface changes}
\end{cases}$$

This tripartite structure provides the axiomatic basis upon which automated dependency resolution engines (e.g., npm, Maven, Cargo, pip, Go Modules, Packagist, and Rubygems) automatically calculate dependency graphs and resolve transitive updates using caret (`^x.y.z`) and tilde (`~x.y.z`) constraint operators. Under SemVer semantics, a client application specifying `^2.4.1` implicitly trusts that any subsequent `2.y.z` release may be integrated automatically without human intervention, code refactoring, or runtime regression.

However, a decade of empirical software repository mining has systematically dismantled the assumption that developers reliably adhere to SemVer's contractual obligations in practice.

In a landmark longitudinal study across seven years of release history in the Maven Central repository, Raemaekers, van Deursen, and Visser \cite{raemaekers2017semantic} conducted bytecode-level static analysis over 148,201 Java library releases. Their investigation uncovered pervasive, systemic violations of the SemVer contract:
* **One-Third of Minor Releases are Breaking:** $35.7\%$ of all minor releases introduced at least one binary breaking change (such as deleted public methods, narrowed parameter types, or modified class hierarchies), despite the explicit promise of backward compatibility.
* **One-Quarter of Patch Releases are Breaking:** $24.0\%$ of all patch releases contained binary breaking changes.
* **Indistinguishable Risk Profiles:** Statistically, the likelihood of encountering a breaking change in a minor release was indistinguishable from that of a major release ($35.7\%$ vs. $35.8\%$). In practice, consumers had no greater assurance of compatibility when pulling a minor upgrade than when pulling a major architectural overhaul.
* **Failure of Voluntary Governance:** Raemaekers et al. proved that voluntary adherence to SemVer did not organically improve over time; without automated static verification gates integrated into CI/CD pipelines, SemVer remained aspirational rather than contractual \cite{raemaekers2017semantic}.

Extending this inquiry into dynamically typed and multi-ecosystem environments, Decan and Mens \cite{decan2021package} analyzed the longitudinal evolution of dependency constraints across four major packaging ecosystems: Cargo (Rust), npm (JavaScript), Packagist (PHP), and Rubygems (Ruby). Their empirical findings revealed two critical structural failure modes:
1. **The Permissiveness vs. Technical Lag Trade-off:** Developers are caught between two undesirable extremes. Over-permissive dependency constraints (e.g., wildcards `*` or unbounded upper ranges) expose applications to unexpected breaking changes pulled silently from upstream dependencies. Conversely, overly restrictive constraints (e.g., strict exact pinning `=x.y.z`) induce severe technical lag, preventing critical bug fixes and security patches from propagating down the dependency tree.
2. **The Initial Development (`0.y.z`) Trap ("Lost in Zero Space"):** Under the SemVer specification, pre-1.0.0 releases (`0.y.z`) are designated as unstable initial development, wherein any modification may break backward compatibility at any time. Yet Decan and Mens found that ecosystem developers routinely depend heavily on `0.y.z` packages and treat minor bumps (`0.1.0` to `0.2.0`) as if they were safe minor updates, resulting in widespread production breakage \cite{decan2021package}.
3. **The Practical Undecidability of Full Compatibility:** Decan and Mens proved that verifying whether an arbitrary library update will break a dependent application is practically undecidable without specialized static or dynamic evaluation, forcing ecosystems to rely on heuristic consensus or unverified assumptions.

Similarly, Kong et al. \cite{kong2024towards} investigated 1,089 breaking change commits across the npm ecosystem, demonstrating that **transitive dependencies are the leading source of production outages**: downstream consumers rarely break from direct API calls, but rather from subtle behavioral shifts deep within transitive dependency trees that were auto-pulled via permissive SemVer ranges.

These findings establish the central empirical motivation for PromptSemVer. If software libraries written in statically typed, compiled languages (like Java) or mature dynamic ecosystems (like npm and Cargo) suffer from breaking change rates exceeding $35\%$ in non-major releases, then **promptware—which operates in unstructured natural language without a compiler, type checker, or static linker—is guaranteed to experience total versioning collapse if left to uncalibrated human developer intuition**. Currently, the entire prompt engineering ecosystem is permanently trapped in the `0.y.z` "zero space": prompt templates are tagged with arbitrary monotonic integers (`v1`, `v2`, `v3`) or raw Git commit hashes, conveying zero contractual guarantees to downstream consumers. PromptSemVer provides the formal machinery required to elevate promptware into a verified semantic versioning regime.

---

### 2.2 The Socio-Technical Cost Negotiation of API Breakage: Motivations and Deprecation Neglect

Why do software maintainers break APIs in minor and patch releases? In classical software engineering, breaking changes were often assumed to be inadvertent oversights. However, empirical research reveals that API breakage is fundamentally a **socio-technical cost negotiation**.

In their foundational study across the Eclipse, R/CRAN, and Node.js/npm ecosystems, Bogart, Kästner, Herbsleb, and Thung \cite{bogart2016break} formalized how communities manage the asymmetric costs of API evolution. They established that:
* **Asymmetric Cost Distribution:** When an upstream library author introduces a breaking change (such as refactoring an interface, renaming a parameter, or pruning deprecated code), the author captures $100\%$ of the local development benefit (cleaner internal architecture, reduced technical debt, faster local iteration). However, the author externalizes the collective costs of migration, debugging, and production outages onto thousands of downstream consumers.
* **Ecosystem Values and Tooling:** Ecosystems that lack automated compatibility tooling (such as early npm) exhibit severe dependency friction, where downstream maintainers live in constant fear of upstream updates. In contrast, ecosystems with rigorous policy-as-code and automated verification gates (such as Eclipse) successfully align maintainer incentives with backward compatibility \cite{bogart2016break}.

To understand developer decision-making at the commit level, Brito, Xavier, Hora, and Valente \cite{brito2018why} monitored hundreds of popular Java libraries on GitHub using fine-grained AST differencing (`APIDiff`) and conducted real-time "firehouse interviews" with developers immediately following breaking change commits. Their empirical investigation revealed:
1. **Developer Motivations for Breaking APIs:**
   * *Implementing New Features ($32\%$):* The primary driver; developers restructure packages or alter method signatures to accommodate new capabilities requested by users.
   * *API Simplification ($29\%$):* Refactoring interfaces to reduce surface area, eliminate redundancy, and improve conceptual clarity.
   * *Improving Maintainability ($24\%$):* Internal architectural cleanup to eliminate technical debt.
   * *Bug Fixing ($5\%$):* Modifying signatures to correct defective logic.
2. **The Systematic Abandonment of Deprecation Cycles:** Despite software engineering textbooks mandating a two-stage deprecation cycle (tagging an API as `@deprecated` in release $N$ and removing it only in release $N+1$), Brito et al. found that developers routinely skip deprecation entirely. The primary reason cited by maintainers was the **excessive maintenance overhead of supporting dual parallel code paths** \cite{brito2018why}.
3. **Cognitive Optimism Bias:** Developers consistently underestimate downstream migration effort, assuming their interface alterations are "minor" or "self-evident," while downstream clients experience severe compilation errors or runtime crashes.

The empirical taxonomy established by Brito et al. \cite{brito2018why} and the cost negotiation framework of Bogart et al. \cite{bogart2016break} map directly onto prompt engineering workflows. In enterprise prompt development, prompt authors almost never modify prompts solely for bug fixes. Instead, prompt modifications fall into the exact categories identified by Brito et al.:
* **Feature Expansion:** A developer expands a prompt's capabilities by adding new classification categories, introducing few-shot demonstrations for a newly supported edge case, or instructing the model to invoke an external database tool (mirrored directly in our Proof-of-Concept Edit **E3**, which introduces a `billing` triage label and additional classification examples).
* **Instruction Simplification & Refactoring:** A developer rephrases instructions to eliminate prompt bloat, adjust formatting, or reorder guidelines for better conceptual clarity (mirrored in Proof-of-Concept Edit **E1**, where an author renames the triage label `escalate` to `escalation` to match internal terminology, and Edit **E2**, where instructions are reworded without changing semantics).

Crucially, prompt authors exhibit the exact cognitive bias documented by Brito et al.: because prompt templates consist of natural language, developers perceive wording changes as harmless, low-effort adjustments. Furthermore, because prompt systems lack formal deprecation mechanisms, authors never maintain dual parallel prompt variants. The upstream author pushes a reworded prompt to a shared registry, capturing the local benefit of a "cleaner prompt" while externalizing catastrophic parsing breaks or accuracy regressions onto downstream applications. PromptSemVer acts as the automated cost negotiation protocol that protects downstream consumers: by intercepting prompt pull requests with decidable interface diffing and statistical quality gates, PromptSemVer prevents upstream authors from externalizing breaking costs.

---

### 2.3 Syntactic vs. Behavioural Breaking Changes: The BBI Dilemma and Dynamic Type Regressions

A central tenet of software evolution theory is that backward compatibility operates across two fundamentally distinct operational layers:
1. **Syntactic (Structural) Compatibility:** Preserving the formal structural signature, symbol exports, and type constraints of an interface (e.g., class names, function identifiers, parameter types, arity, and return types) \cite{raemaekers2017semantic}.
2. **Behavioural Compatibility:** Preserving the operational semantics, runtime execution logic, postconditions, and state invariants of a component when invoked with identical inputs \cite{mostafa2017behavioral}.

In traditional software systems, syntactic breaking changes are deterministic and computationally trivial to detect. Abstract syntax tree (AST) differencing tools, compiler type checkers, and bytecode linters (e.g., Clirr, JApiCmp, RevAPI, rust-semverver, and APIDiff) statically inspect component boundaries, flagging symbol deletions or signature mismatches at compile time with $\mathcal{O}(1)$ or $\mathcal{O}(|\text{AST}|)$ efficiency. In stark contrast, behavioural breaking changes represent an intractable challenge for static analysis.

In their seminal empirical study on **Behavioral Backward Incompatibilities (BBIs)**, Mostafa, Rodriguez, and Wang \cite{mostafa2017behavioral} investigated 138 confirmed real-world breaking changes across 127 releases of widely used software libraries. They formalized a BBI as an evolution step from library version $L$ to $L'$ where:
$$\text{Signatures}(L) \subseteq \text{Signatures}(L') \quad \text{yet} \quad \exists c \in \mathcal{C}, \; \text{Behavior}(L(c)) \neq \text{Behavior}(L'(c))$$
such that client application $c$ crashes, throws an unhandled runtime exception, or violates semantic assertions.

Mostafa et al. \cite{mostafa2017behavioral} uncovered three foundational realities:
* **Total Blindness of Static Analyzers:** $100\%$ of BBIs completely evade static signature analysis tools. Because method signatures remain untouched, static linters report zero errors, giving developers and CI/CD pipelines a false assurance of compatibility.
* **Taxonomy of Behavioural Regressions:** BBIs originate predominantly from:
  1. *Return-Value Semantic Modifications ($42.8\%$):* A method returns a different data structure, alters string formatting, or changes status codes.
  2. *Precondition / Postcondition Boundary Shifts ($29.7\%$):* Tightened input validation or altered output guarantees.
  3. *Internal State and Side-Effect Inconsistencies ($27.5\%$):* Unintended mutations or altered caching behaviors.
* **Test Suite Inadequacy:** Detecting BBIs requires extensive dynamic differential execution, yet traditional unit test suites routinely fail to catch BBIs due to sparse edge-case coverage and coarse assertions \cite{mostafa2017behavioral}.

To address behavioural and type drift in dynamically typed languages where static type declarations are absent, Mezzetti, Møller, and Torp \cite{mezzetti2018type} developed **Type Regression Testing** for Node.js libraries. They recognized that in untyped ecosystems (JavaScript), libraries suffer from silent interface drift—functions unexpectedly change return types, add undeclared mandatory parameters, or reject previously valid object shapes. By synthesizing dynamic execution harnesses to observe argument and return types across execution traces, Mezzetti et al. proved that even in the absence of static compilers, automated contract checking can enforce interface stability across versions \cite{mezzetti2018type}.

The BBI challenge formalized by Mostafa et al. and the type drift analyzed by Mezzetti et al. represent the exact operational reality of foundation-model prompts:
* **Prompts as Pure BBIs:** When a prompt author refactors an instruction string—adjusting phrasing, modifying few-shot demonstrations, or inserting a cautionary directive—the prompt's variable names and JSON schema keys may remain completely unchanged. Structurally, the prompt passes all superficial checks. Yet, when evaluated by a foundation model, the altered token distribution shifts the model's internal attention weights, causing degraded classification accuracy, increased hallucination rates, or silent behavioral drift.
* **The Semantic Inversion:** While traditional software treats BBIs as an unfortunate exception to predominantly syntactic contracts, in promptware, **every single textual edit is intrinsically a potential Behavioral Backward Incompatibility**.

PromptSemVer directly resolves this fundamental dichotomy by formalizing a dual-contract architecture: Part A (`PromptABI`) enforces structural type constraints at commit time, while Part B (Statistical Behavioural Contract) deploys paired non-inferiority testing over a pinned golden evaluation suite to detect and quantify BBIs with certified statistical confidence.

---

### 2.4 Software Contracts, Behavioural Subtyping, and Interface Variance

To formalize interface compatibility without requiring full-program behavioral verification, modern programming language theory relies upon **software contracts** and **behavioral subtyping**.

The mathematical foundations of contract-driven software design originate with Bertrand Meyer's Design by Contract (DbC) \cite{meyer1992applying}, in which software routines are bound by formal preconditions (obligations imposed upon the caller) and postconditions (guarantees promised by the callee). Barbara Liskov and Jeannette Wing \cite{liskov1994behavioral} extended this formulation into a rigorous definition of behavioral subtyping (the Liskov Substitution Principle): a type $S$ is a behavioral subtype of $T$ ($S \sqsubseteq T$) if and only if for each property $\phi(x)$ provable about objects $x$ of type $T$, $\phi(y)$ holds for all objects $y$ of type $S$. In contractual terms, subtyping requires:
1. **Precondition Weakening (Contravariance on Inputs):** A subtype may require less from its caller than the supertype requires, but never more:
   $$\text{Pre}_T \implies \text{Pre}_S$$
2. **Postcondition Strengthening (Covariance on Outputs):** A subtype may guarantee more to its caller than the supertype guarantees, but never less:
   $$\text{Post}_S \implies \text{Post}_T$$

In their landmark work on higher-order software contracts, Findler and Felleisen \cite{findler2002contracts} formalized the dynamics of contract checking, variance enforcement, and **blame assignment**. They proved that monitoring function contracts $(C_1 \to C_2)$ requires strict adherence to variance boundaries: the argument contract $C_1$ occupies a negative (contravariant) position, obligating the client, while the return contract $C_2$ occupies a positive (covariant) position, obligating the supplier. Crucially, when a contract violation occurs at runtime, Findler and Felleisen demonstrated that the monitoring harness can deterministically assign blame to either the caller (if the precondition failed) or the callee (if the postcondition failed) \cite{findler2002contracts}.

PromptSemVer directly adapts the mathematical rigor of Findler and Felleisen's contract variance to the domain of prompt interfaces. We formalize a prompt's structural interface as an **Application Binary/Behavioural Interface (`PromptABI`)**, defined as the 4-tuple:
$$\mathcal{A} = \langle \mathcal{I}, \mathcal{O}, \mathcal{T}, \mathcal{C} \rangle$$
where:
* $\mathcal{I} = \{ (x_i, T_i, \text{req}_i) \}_{i=1}^m$ represents the manifest of named input variables, their expected data types $T_i$, and their boolean requirement flags $\text{req}_i \in \{\text{True}, \text{False}\}$.
* $\mathcal{O}$ represents the output contract, defined either as a finite set of discrete categorical labels $\mathcal{L} = \{l_1, \dots, l_k\}$ or as a structural JSON Schema $\mathcal{S}$.
* $\mathcal{T} = \{ t_1, \dots, t_p \}$ is the manifest of callable tool and external function signatures exposed to the model.
* $\mathcal{C}$ defines execution constraints, including context window requirements, temperature limits, and decoding parameters.

Applying behavioral subtyping to `PromptABI`, a candidate prompt interface $\mathcal{A}_{\text{new}}$ is backward-compatible with an existing interface $\mathcal{A}_{\text{old}}$ ($\mathcal{A}_{\text{new}} \sqsubseteq \mathcal{A}_{\text{old}}$) if and only if the following variance conditions hold simultaneously:

1. **Input Contravariance ($\mathcal{I}_{\text{old}} \sqsubseteq \mathcal{I}_{\text{new}}$):**
   * *Variable Preservation:* Every input variable present in the baseline must remain present in the candidate with an identical or wider type:
     $$\forall (x, T, \text{req}) \in \mathcal{I}_{\text{old}}, \; \exists (x, T', \text{req}') \in \mathcal{I}_{\text{new}} \quad \text{such that} \quad T = T'$$
   * *No New Mandatory Inputs:* Any new variable introduced in $\mathcal{I}_{\text{new}}$ must be optional ($\text{req}' = \text{False}$), ensuring existing callers omitting the new parameter do not fail at runtime:
     $$\forall (x', T', \text{req}') \in \mathcal{I}_{\text{new}} \setminus \mathcal{I}_{\text{old}}, \; \text{req}' = \text{False}$$
2. **Output Covariance ($\mathcal{O}_{\text{new}} \sqsubseteq \mathcal{O}_{\text{old}}$):**
   * *Label Set Preservation:* For categorical classification prompts, the candidate output label set must contain all labels promised by the baseline:
     $$\mathcal{L}_{\text{old}} \subseteq \mathcal{L}_{\text{new}}$$
     Dropping or renaming an existing output label breaks downstream parsers and branching logic expecting that token. This is demonstrated directly in Proof-of-Concept Edit **E1**, where renaming the label `escalate` to `escalation` violates output covariance ($\{\text{refund}, \text{escalate}, \text{ignore}\} \not\subseteq \{\text{refund}, \text{escalation}, \text{ignore}\}$), immediately triggering a breaking **`MAJOR`** verdict.
   * *Schema Covariance:* For structured JSON outputs, the candidate schema $\mathcal{S}_{\text{new}}$ must accept all valid instances of $\mathcal{S}_{\text{old}}$, preserving existing required keys and property types.
3. **Tool Manifest Subset Preservation ($\mathcal{T}_{\text{old}} \subseteq \mathcal{T}_{\text{new}}$):**
   * An updated prompt may register additional tool capabilities, but deleting or modifying existing function signatures breaks caller expectations and agent tool-dispatch tables.

Because checking $\mathcal{A}_{\text{new}} \sqsubseteq \mathcal{A}_{\text{old}}$ relies purely on static set operations, key matching, and schema differencing, **it evaluates in $\mathcal{O}(1)$ time with zero model inference calls**. If any variance condition is violated, PromptSemVer immediately assigns an immutable verdict of **`MAJOR`**, aborting CI/CD promotion before incurring the latency, GPU compute, and economic expense of full test-suite execution.

---

### 2.5 Bridging the Gap: The Tripartite Dilemma of Promptware

Table 2.1 contrasts the properties of traditional software libraries with promptware across interface enforcement, behavioral validation, cost distribution, and versioning guarantees.

**Table 2.1:** Comprehensive Comparison of Interface, Behavioral, and Ecosystem Compatibility Across Software Paradigms.

| Dimension | Traditional Compiled Software (e.g., Java / C++) | Dynamic Software Ecosystems (e.g., npm / PyPI) | Unregulated Prompt Engineering (Status Quo) | PromptSemVer (Proposed Framework) |
| :--- | :--- | :--- | :--- | :--- |
| **Interface Representation** | Statically typed method signatures, interfaces, ASTs | Dynamic objects, optional type defs (TypeScript / `.d.ts`) | Free-form natural language strings with template interpolations | Formal `PromptABI` 4-tuple $\langle \mathcal{I}, \mathcal{O}, \mathcal{T}, \mathcal{C} \rangle$ |
| **Syntactic Break Detection** | Automated at compile time via compiler & bytecode diffing \cite{raemaekers2017semantic, brito2018why} | Linting, runtime type guards, dynamic type regression \cite{kong2024towards, mezzetti2018type} | None; changes pass silently without warning \cite{tafreshipour2025prompting} | Automated at commit time via $\mathcal{O}(1)$ `PromptABI` variance check (0 model calls) |
| **Behavioral Break Detection** | Unit and integration test suites; often blind to BBIs \cite{mostafa2017behavioral} | Dynamic regression testing and runtime assertion monitoring | Informal manual inspection or uncalibrated "vibe checks" | Paired non-inferiority testing over pinned $\mathcal{M} = \langle \text{model}, \text{params}, \mathcal{D}_{\text{eval}}, \pi_{\text{seed}} \rangle$ |
| **Runtime Interpreter** | Deterministic hardware / virtual machine (JVM, CPU) | Deterministic JavaScript V8 / Python VM runtime | Non-deterministic foundation model with replicate discordance | Foundation model calibrated against baseline replicate noise floor $p_{\text{floor}}$ |
| **Sample-Size Discipline** | Binary pass/fail assertions across discrete test fixtures | Deterministic test runs; no statistical sample sizing | Small ad-hoc test sets ($n < 100$) prone to severe false confidence | Automated sample-size power gate ($n \ge n_{\text{needed}}$ with $1 - \beta \ge 0.80$) |
| **Cost Negotiation Dynamics** | Upstream author balances breakage against client churn \cite{bogart2016break} | Upstream authors frequently offload costs transitively \cite{kong2024towards} | Upstream authors externalize $100\%$ of breakage costs onto callers | Policy-as-code registry gate prevents externalized breakage |
| **Ecosystem Versioning State** | Post-1.0.0 SemVer; voluntary; $>35\%$ minor violations \cite{raemaekers2017semantic} | Mix of post-1.0.0 and `0.y.z` "zero space" packages \cite{decan2021package} | Trapped in unregulated `0.y.z` "zero space"; arbitrary integers ($v1, v2$) | Cryptographically bound policy gate enforcing `PATCH`, `MINOR`, `MAJOR`, or `NOT CERTIFIED` |

As Table 2.1 demonstrates, promptware suffers from what we term the **Tripartite Dilemma of Promptware**:
1. **The Structural Dilemma:** Lacking static compilers, ASTs, and type checkers, prompts have historically lacked decidable interface boundaries, allowing structural breaks to slip into production unnoticed.
2. **The Stochastic Dilemma:** Operating over non-linear, probabilistic neural runtimes, prompt evaluations are subject to replicate variance and sampling noise, rendering single-shot deterministic pass/fail testing statistically meaningless.
3. **The Socio-Technical Dilemma:** Because prompt modifications appear superficially as "just text edits," prompt maintainers suffer from extreme cognitive optimism bias, routinely externalizing breaking costs onto downstream agents, parsers, and customer-facing systems without automated gatekeeping.

PromptSemVer resolves this tripartite dilemma through its dual-contract architecture. By grounding `PromptABI` in classical behavioral subtyping (Meyer \cite{meyer1992applying}, Liskov & Wing \cite{liskov1994behavioral}, Findler & Felleisen \cite{findler2002contracts}), it restores decidable interface guarantees. Simultaneously, by introducing paired non-inferiority testing, replicate noise floor calibration, and an automated sample-size power gate, it provides the statistical certification required to govern non-deterministic neural execution. In doing so, PromptSemVer establishes the first comprehensive, mathematically verifiable semantic versioning framework for foundation-model-enabled software systems.
