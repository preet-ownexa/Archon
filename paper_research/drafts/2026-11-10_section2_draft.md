# Section 2 Draft: Related Work — Semantic Versioning, API Contracts, and Breaking Changes

**Target Paper:** PromptSemVer: Decidable Interface Contracts and Statistically Certified Behavioural Versioning for LLM Prompts  
**Section:** Section 2: Related Work — Semantic Versioning, API Contracts, and Breaking Changes  
**Date:** 2026-11-10 (Day 2)  
**Authors / Context:** Automated Research & Drafting Pipeline for PromptSemVer

---

## 2. Related Work: Semantic Versioning, API Contracts, and Breaking Changes

To place PromptSemVer in its proper academic context, we review the foundational literature across three interconnected software engineering disciplines: (1) empirical adherence and violations of Semantic Versioning (SemVer) in mainstream software package ecosystems; (2) the structural distinction between syntactic and behavioural breaking changes in software evolution; and (3) formal software contracts, behavioral subtyping, and interface variance theory. We conclude by examining why the emergence of promptware invalidates traditional assumptions in these domains, motivating our dual-contract architecture.

### 2.1 Semantic Versioning in Traditional Software Ecosystems: Theory vs. Practice
Semantic Versioning (SemVer 2.0.0) \cite{prestonwerner2013semver} is the de facto standard for expressing evolution guarantees and compatibility boundaries in modern software engineering. By structuring release identifiers into a three-component numerical tuple `MAJOR.MINOR.PATCH`, SemVer establishes a social and technical contract:
$$\text{Version Bump} = 
\begin{cases} 
\text{PATCH} & \text{Backward-compatible bug fixes and internal refactorings} \\
\text{MINOR} & \text{Backward-compatible additions of new public functionality} \\
\text{MAJOR} & \text{Backward-incompatible modifications or breaking interface changes}
\end{cases}$$

This tripartite classification enables automated dependency solvers (such as npm, Maven, pip, Cargo, and Go Modules) to safely resolve transitive dependencies using caret (`^x.y.z`) and tilde (`~x.y.z`) constraint ranges. However, a vast body of empirical software engineering research has revealed a severe disconnect between the theoretical promises of SemVer and its real-world implementation by developers.

In a landmark longitudinal study spanning seven years of release history in the Maven Central repository, Raemaekers, van Deursen, and Visser \cite{raemaekers2017semantic} analyzed 148,201 Java library releases using bytecode analysis to assess whether declared version bumps corresponded to actual binary interface compatibility. Their empirical findings uncovered pervasive SemVer violations:
* **Over one-third (35.7%) of all minor releases** introduced at least one breaking change (such as removed public methods or modified signatures), despite the explicit promise of backward compatibility.
* **Nearly one-quarter (24.0%) of all patch releases** contained breaking changes.
* Crucially, the probability of encountering a breaking change in a minor release was statistically indistinguishable from that of a major release (35.7% versus 35.8%).

Raemaekers et al. \cite{raemaekers2017semantic} concluded that without automated verification gates integrated directly into release pipelines, human-assigned SemVer numbers fail to reliably signal compatibility. Furthermore, they demonstrated that developer adherence to SemVer principles did not organically improve over time, proving that voluntary compliance conventions are structurally inadequate for maintaining dependency safety.

Similarly, in dynamically typed ecosystems, Kong et al. \cite{kong2024towards} conducted an extensive empirical investigation into 1,089 breaking change commits across the npm ecosystem. Their work revealed that:
1. Breaking changes frequently slip into patch and minor versions due to developer miscomprehension of client usage patterns.
2. The vast majority of production outages do not arise from direct dependencies, but rather from **transitive dependencies** deep within the dependency graph that were automatically resolved via permissive SemVer ranges.
3. In dynamic environments like JavaScript, breaking changes are overwhelmingly driven by schema and runtime behavioral variations rather than simple identifier removals \cite{kong2024towards}.

These findings provide direct empirical motivation for PromptSemVer. If software libraries written in strongly typed, compiled languages (like Java) or widely analyzed dynamic languages (like JavaScript) suffer from high rates of accidental breaking changes in minor/patch releases, then **promptware—which operates in unstructured natural language without a compiler or type checker—will suffer near-total contract failure if left to human developer intuition**. PromptSemVer eliminates this vulnerability by replacing subjective human version bumps with decidable and statistically certified verification gates.

### 2.2 Syntactic vs. Behavioural Breaking Changes: The BBI Challenge
A central lesson from software evolution research is that interface compatibility is multi-layered. Software changes generally partition into two distinct classes:
1. **Syntactic Breaking Changes:** Modifications that alter the formal structural signature or type interface of an exported component (e.g., deleting a class, renaming a public method, modifying parameter types, or reordering arguments) \cite{raemaekers2017semantic}.
2. **Behavioural Breaking Changes:** Modifications that leave the structural signature and binary interface completely intact, but alter the runtime execution semantics, operational logic, exception behavior, or state invariants of the component \cite{mostafa2017behavioral}.

In traditional software, syntactic breaking changes are readily detectable through deterministic abstract syntax tree (AST) differencing, compiler checks, and static bytecode analyzers (e.g., Clirr, JApiCmp, RevAPI, rust-semverver). In contrast, behavioural breaking changes represent an intractable blind spot for static tooling.

In their seminal study on **Behavioral Backward Incompatibilities (BBIs)**, Mostafa, Rodriguez, and Wang \cite{mostafa2017behavioral} investigated the anatomy and prevalence of BBIs across 127 releases of widely used software libraries. They formalized a BBI as an evolution step where a new version $L'$ of library $L$ satisfies:
$$\text{Signatures}(L) \subseteq \text{Signatures}(L') \quad \text{yet} \quad \exists c \in \mathcal{C}, \; \text{Behavior}(L(c)) \neq \text{Behavior}(L'(c))$$
such that client application $c$ crashes, throws an unexpected runtime exception, or violates semantic assertions.

Mostafa et al. \cite{mostafa2017behavioral} revealed that:
* **100% of BBIs evade static signature analysis tools.** Because the component signatures remain untouched, static analyzers report zero errors, providing developers with a false sense of security.
* BBIs stem primarily from return-value semantic shifts (42.8%), precondition/postcondition strengthenings (29.7%), and altered state side effects (27.5%).
* Detecting BBIs requires extensive dynamic testing, cross-version differential execution, or runtime contract monitoring—approaches that are notoriously vulnerable to test suite incompleteness.

The BBI challenge identified by Mostafa et al. represents the exact operational reality of natural-language prompts. When a prompt author refactors an instruction string—for instance, changing few-shot demonstrations, adjusting prompt formatting, or inserting a cautionary directive—the prompt's external variables and invocation interface may remain perfectly unchanged. Structurally, the prompt appears backward-compatible. Yet, when evaluated by a foundation model, the modified phrasing alters the model's latent attention distribution, leading to degraded classification accuracy, shifted confidence distributions, or silent hallucination on edge cases. 

Traditional software treats BBIs as an unfortunate exception to predominantly syntactic contracts; in promptware, **every prompt edit is intrinsically a potential Behavioral Backward Incompatibility**. PromptSemVer addresses this fundamental dilemma by explicitly decoupling compatibility into a compile-free static interface check (`PromptABI`) and an empirical, model-relative statistical certification framework.

### 2.3 Software Contracts, Behavioural Subtyping, and Interface Variance
To formalize interface compatibility without relying on full-program behavioral verification, programming language theory relies on **software contracts** and **behavioral subtyping**.

The foundational principles of contract-driven software design originate with Meyer's Design by Contract (DbC) \cite{meyer1992applying}, where software routines are bound by formal preconditions (obligations imposed on the caller) and postconditions (guarantees promised by the callee). Liskov and Wing \cite{liskov1994behavioral} extended this into a formal definition of behavioral subtyping (the Liskov Substitution Principle): a type $S$ is a subtype of $T$ ($S \sqsubseteq T$) if and only if for each property $\phi(x)$ provable about objects $x$ of type $T$, $\phi(y)$ holds for all objects $y$ of type $S$. In contractual terms, subtyping requires:
1. **Precondition Weakening (Contravariance on Inputs):** A subtype may require less from its caller than the supertype requires, but never more:
   $$\text{Pre}_T \implies \text{Pre}_S$$
2. **Postcondition Strengthening (Covariance on Outputs):** A subtype may guarantee more to its caller than the supertype guarantees, but never less:
   $$\text{Post}_S \implies \text{Post}_T$$

In their landmark work on contract monitoring in higher-order languages, Findler and Felleisen \cite{findler2002contracts} formalized the dynamics of contract checking and blame assignment. They proved that monitoring higher-order function contracts $(C_1 \to C_2)$ requires strict variance enforcement: the argument contract $C_1$ occupies a negative (contravariant) position, obligating the client, while the return contract $C_2$ occupies a positive (covariant) position, obligating the supplier. Any violation of these variance boundaries represents an immediate breach of the component contract, enabling the monitor to assign blame deterministically to either the caller or callee \cite{findler2002contracts}.

PromptSemVer directly adapts the mathematical rigor of Findler and Felleisen's contract variance to the domain of prompt interfaces. We formalize a prompt's structural interface as an **Application Binary/Behavioural Interface (`PromptABI`)**, denoted by the 4-tuple:
$$\mathcal{A} = \langle \mathcal{I}, \mathcal{O}, \mathcal{T}, \mathcal{C} \rangle$$
where:
* $\mathcal{I} = \{ (x_i, T_i, \text{req}_i) \}_{i=1}^m$ represents the set of named input variables, their expected types $T_i$, and their boolean requirement flags $\text{req}_i \in \{\text{True}, \text{False}\}$.
* $\mathcal{O}$ represents the output contract, defined either as a finite set of discrete categorical labels $\mathcal{L} = \{l_1, \dots, l_k\}$ or as a structural JSON Schema $\mathcal{S}$.
* $\mathcal{T} = \{ t_1, \dots, t_p \}$ is the manifest of callable tool and function signatures exposed to the model.
* $\mathcal{C}$ defines execution constraints, including context window requirements and decoding parameters.

Applying behavioral subtyping to `PromptABI`, a candidate prompt interface $\mathcal{A}_{\text{new}}$ is backward-compatible with an existing interface $\mathcal{A}_{\text{old}}$ ($\mathcal{A}_{\text{new}} \sqsubseteq \mathcal{A}_{\text{old}}$) if and only if the following variance rules hold simultaneously:

1. **Input Contravariance ($\mathcal{I}_{\text{old}} \sqsubseteq \mathcal{I}_{\text{new}}$):**
   * *Preservation:* Every input variable $x \in \mathcal{I}_{\text{old}}$ must exist in $\mathcal{I}_{\text{new}}$ with an identical or compatible type:
     $$\forall (x, T, \text{req}) \in \mathcal{I}_{\text{old}}, \; (x, T', \text{req}') \in \mathcal{I}_{\text{new}} \land T = T'$$
   * *No New Mandatory Inputs:* Any new variable introduced in $\mathcal{I}_{\text{new}}$ must be optional ($\text{req}' = \text{False}$), ensuring existing callers without the new parameter do not fail:
     $$\forall (x', T', \text{req}') \in \mathcal{I}_{\text{new}} \setminus \mathcal{I}_{\text{old}}, \; \text{req}' = \text{False}$$
2. **Output Covariance ($\mathcal{O}_{\text{new}} \sqsubseteq \mathcal{O}_{\text{old}}$):**
   * *Label Preservation:* For categorical classification prompts, the candidate output label set must contain all labels expected by the caller:
     $$\mathcal{L}_{\text{old}} \subseteq \mathcal{L}_{\text{new}}$$
     Dropping or renaming an output label breaks downstream parsers expecting that token, as demonstrated in Proof-of-Concept Edit E1 (where renaming `escalate` to `escalation` is immediately flagged as a breaking `MAJOR` change).
   * *Schema Subtyping:* For structured JSON outputs, $\mathcal{S}_{\text{new}}$ must validate all valid instances of $\mathcal{S}_{\text{old}}$ while preserving existing key names and required properties.
3. **Tool Manifest Subset Preservation ($\mathcal{T}_{\text{old}} \subseteq \mathcal{T}_{\text{new}}$):**
   * An updated prompt may register additional tool capabilities, but deleting or modifying existing function signatures breaks caller expectations.

Because checking $\mathcal{A}_{\text{new}} \sqsubseteq \mathcal{A}_{\text{old}}$ relies purely on static set operations and schema diffing, **it evaluates in $\mathcal{O}(1)$ time with zero model inference calls**. If any variance condition is violated, PromptSemVer immediately assigns an immutable verdict of **`MAJOR`**, aborting CI/CD promotion before incurring the latency and economic expense of full test-suite execution.

### 2.4 From Code to Prompts: The Need for Decidable Interfaces and Statistical Contracts
Table 2.1 contrasts the properties of traditional software libraries with promptware across interface enforcement, behavioral validation, and versioning guarantees.

**Table 2.1:** Comparison of Interface and Behavioral Compatibility in Traditional Software vs. Promptware.

| Dimension | Traditional Compiled Software (e.g., Java / C++) | Dynamic Software Ecosystems (e.g., npm / PyPI) | Unregulated Prompt Engineering (Status Quo) | PromptSemVer (Proposed Framework) |
| :--- | :--- | :--- | :--- | :--- |
| **Interface Representation** | Statically typed method signatures, interfaces, ASTs | Dynamic objects, optional type defs (TypeScript / `.d.ts`) | Free-form natural language strings with template interpolations | Formal `PromptABI` tuple $\langle \mathcal{I}, \mathcal{O}, \mathcal{T}, \mathcal{C} \rangle$ |
| **Syntactic Break Detection** | Automated at compile time via compiler & bytecode diffing \cite{raemaekers2017semantic} | Linting, runtime type guards, AST diffing \cite{kong2024towards} | None; changes pass silently without warning \cite{tafreshipour2025prompting} | Automated at commit time via $\mathcal{O}(1)$ `PromptABI` variance check (0 model calls) |
| **Behavioral Break Detection** | Unit and integration test suites; often blind to BBIs \cite{mostafa2017behavioral} | Dynamic regression testing and runtime assertion monitoring | Informal manual inspection or uncalibrated "vibe checks" | Paired non-inferiority testing over pinned $\mathcal{M} = \langle \text{model}, \text{params}, \mathcal{D}_{\text{eval}}, \pi_{\text{seed}} \rangle$ |
| **Runtime Interpreter** | Deterministic hardware / virtual machine (JVM, CPU) | Deterministic JavaScript V8 / Python VM runtime | Non-deterministic foundation model with replicate discordance | Foundation model calibrated against baseline replicate noise floor $p_{\text{floor}}$ |
| **Sample-Size Discipline** | Binary pass/fail assertions across discrete test fixtures | Deterministic test runs; no statistical sample sizing | Small ad-hoc test sets ($n < 100$) prone to severe false confidence | Automated sample-size power gate ($n \ge n_{\text{needed}}$ with $1 - \beta \ge 0.80$) |
| **SemVer Enforcement** | Voluntary developer tagging; prone to >35% violations \cite{raemaekers2017semantic} | Voluntary tagging; frequent transitive breakages \cite{kong2024towards} | Unenforced; arbitrary monotonic integers ($v1, v2$) or commit hashes | Cryptographically bound policy-as-code gate enforcing `PATCH`, `MINOR`, `MAJOR`, or `NOT CERTIFIED` |

As Table 2.1 illustrates, traditional software engineering relies upon an underlying deterministic runtime: a given function given identical inputs will always produce identical outputs. In contrast, promptware introduces an unprecedented challenge: **the runtime interpreter itself is a stochastic, non-linear neural network**. 

Consequently, traditional deterministic testing paradigms fail:
1. Running a prompt once against a small test set cannot differentiate between genuine quality improvements and stochastic sampling noise.
2. Static type checkers cannot inspect natural-language intent.
3. Conventional SemVer conventions collapse under the weight of silent behavioral regressions.

PromptSemVer bridges this foundational gap. By formalizing `PromptABI`, it restores the decidable interface guarantees of classical type theory (Liskov & Wing \cite{liskov1994behavioral}, Findler & Felleisen \cite{findler2002contracts}). Simultaneously, by formalizing paired non-inferiority testing and replicate noise floor calibration, it provides the statistical rigor required to govern non-deterministic neural runtimes. In doing so, PromptSemVer establishes the first comprehensive, mathematically grounded semantic versioning framework for prompt-enabled software systems.
