# Governed Artifacts: A Survey of Lifecycle and Governance Approaches for Prompt and Multimodal Artifacts in Enterprise AI Systems

**Anonymous Author(s) — IEEE Submission for Double-Blind Peer Review**  
*Department of Computer Science & Software Engineering*

---

## Abstract
Enterprise deployments of Large Language Model (LLM) architectures increasingly rely on natural-language prompts, retrieved context, and multimodal conditioning inputs as the primary mechanisms to direct system behavior. However, unlike traditional source code and machine learning models, prompt artifacts lack a systematic governance framework across their operational lifecycle. This survey reviews prompt and multimodal artifact management across four converging literature domains: (1) LLMOps and prompt management platforms, (2) DevOps-derived governance primitives and infrastructure-as-code, (3) governed and access-aware retrieval-augmented generation (RAG), and (4) AI regulatory compliance frameworks. Using a structured, non-exhaustive multivocal literature review (MLR) approach over 49 cited sources, we analyze literature and enterprise tooling across a six-dimension governance taxonomy: versioning semantics, lifecycle state management, policy enforcement, retrieval-time governance, provenance and auditability, and regulatory traceability. Based on published technical documentation, existing commercial platforms support basic versioning and deployment environment tagging but exhibit critical architectural vulnerabilities: informal environment tags lacking policy enforcement (the Tag Fallacy), retrieval engines oblivious to document lifecycle approval states (the Retrieval Governance Gap), prompt templates stored as unvalidated raw strings without static interface contracts (the Interface Blind Spot), and client-side prompt caching without synchronous revocation channels (Revocation Asymmetry). To address these gaps, we synthesize Archon, a conceptual reference architecture that defines the contract schemas, policy-gated state transitions, and provenance primitives required for end-to-end prompt governance.

**Index Terms**—Prompt engineering, LLMOps, software governance, retrieval-augmented generation, multi-agent systems, Policy-as-Code, PromptOps, reference architecture, Systematization of Knowledge.

---

## I. INTRODUCTION

### A. Problem Motivation and Background

#### 1) The Shift to Promptware and Cognitive Execution Engines:
In contemporary enterprise software engineering, Large Language Models (LLMs) are no longer deployed merely as stateless text generators or basic question-answering interfaces. Instead, they function as central cognitive processing units driving complex, stateful control flows. Modern agentic systems rely on specialized cognitive execution frameworks:
1. **Reasoning and Acting (ReAct):** Yao et al. [1] formalize a paradigm that synergizes natural-language reasoning traces with environmental actions in an interleaved loop. In ReAct, an LLM generates verbal thoughts ($a_t \in L$) alongside concrete tool invocations ($a_t \in A$), allowing the system to dynamically update execution plans, query external knowledge bases, and recover from execution exceptions.
2. **Verbal Reinforcement Learning (Reflexion):** Shinn et al. [2] establish a verbal reinforcement learning paradigm that replaces parameter gradient updates with natural-language self-reflections. When an agent encounters execution errors or failing task evaluations, a self-reflection model evaluates trajectory feedback and generates a "semantic gradient"—an actionable textual critique—which is stored in an episodic memory buffer ($mem$) to guide decision-making in subsequent trials.
3. **Generative Agent Architectures:** Park et al. [3] extend LLM cognitive capabilities by embedding agents in interactive environments powered by a tripartite architecture: a long-term natural-language Memory Stream tracking observations and events, a Reflection Engine that recursively synthesizes higher-level thoughts into reflection trees, and a hierarchical Planning Module that decomposes agendas from daily objectives down to minute-by-minute actions.
4. **Virtual Context Management (MemGPT):** Packer et al. [4] draw an explicit architectural analogy between LLMs and operating systems, addressing fixed context window limitations by implementing virtual memory management. MemGPT structures the LLM context window into main context (system instructions, working memory, and a FIFO message queue) and external context (recall storage and archival storage), using autonomous function calls to swap dynamic state in and out of working memory.

Across these frameworks, natural-language prompts, context streams, and memory buffers cease to be passive textual strings. Instead, they constitute **promptware**—executable software configuration artifacts that directly govern program execution paths, tool parameterization, and transaction boundaries.

#### 2) The Enterprise Governance Void:
Despite the operational centrality of promptware, current enterprise software engineering practices manage these assets through informal, unvalidated mechanisms. Whereas traditional software development enforces compiler type safety, static program analysis, semantic versioning contracts (SemVer), and continuous integration (CI) test suites, promptware assets remain predominantly managed as raw string literals embedded inside application source code, unvalidated JSON files in configuration repositories, or mutable text fields tagged with informal environment labels in observability dashboards.

This operational disconnect exposes enterprise architectures to several distinct vulnerabilities:
* **Silent Behavioral and Interface Drift:** Unlike compiled code, natural language lacks formal type systems or interface contracts. Textual modifications intended to refine conversational tone frequently induce unmonitored regressions in downstream components, altering output JSON formatting, tool invocation schemas, or confidence thresholds.
* **Ungated Lifecycle State Transitions:** Deployment environment tags (`dev`, `staging`, `prod`) in current LLMOps tools operate as advisory metadata labels rather than policy-enforced deployment gates. Unvetted or deprecated prompt variants can be resolved and served in production without cryptographic verification, evaluation scorecard thresholds, or dual-person approval quorums.
* **Retrieval-Time State Obliviousness:** In Retrieval-Augmented Generation (RAG) architectures, vector databases enforce tenant isolation and role-based access controls over document collections, but operate completely blind to document governance states. Unreviewed draft chunks or quarantined knowledge base documents remain semantically indexable alongside production assets, permitting outdated or untrusted context to be injected directly into model inference prompts.
* **Lack of Transitive Dependency Tracking:** Multi-agent architectures decompose complex tasks across networks of specialized agents. Because prompt interfaces remain untyped natural-language contracts, modifying a sub-agent's prompt can alter its output formatting or confidence score distribution. Without a Prompt Bill of Materials (PBOM) to compute the transitive closure of dependencies across multi-agent graphs, promoting a single sub-agent prompt silently destabilizes the entire agent network.

To resolve these challenges, software engineering research must formalize **PromptOps**: a systems-level governance discipline that treats prompt templates, multimodal conditioning inputs, and agent state streams as first-class, policy-gated, and cryptographically auditable software artifacts.

### B. Survey Scope and Boundaries
This survey examines the lifecycle management, versioning semantics, policy enforcement, and regulatory compliance of prompt and multimodal artifacts across enterprise AI architectures.

**In-Scope Domains:**
1. **Promptware Versioning & Contracts:** Interface typing (PromptABI), static breaking change detection, multimodal layer addressability, and certified behavioral delta semantics ($\delta$-SemVer).
2. **Lifecycle State Machines:** Guarded state transition systems, separation of duties (4-eyes quorums), and formal safety invariants governing artifact promotion, demotion, and deprecation.
3. **Policy-as-Code Enforcement:** Decoupled Policy Decision Points (PDP) and Policy Enforcement Points (PEP) utilizing declarative policy engines (e.g., Open Policy Agent Rego [16], Kyverno [39]) for pre-commit linting, transition obligations, and serving-time enforcement.
4. **Retrieval-Time Governance:** Lifecycle-gated vector retrieval, pre-filter predicate enforcement in vector databases (e.g., state-partitioned HNSW partial indexes), and provenance-stamped context scoring.
5. **Auditability & Regulatory Traceability:** Cryptographically chained, append-only transition ledgers, point-in-time compliance projections (EU AI Act Annex IV, NIST AI RMF), and counterfactual policy replay.
6. **Multi-Agent Dependency Integrity:** Transitive dependency closure (Prompt Bill of Materials - PBOM), atomic co-promotion release trains, and blast-radius risk scoring across multi-agent graph topologies.

**Out-of-Scope Domains:** Traditional weight-level MLOps training infrastructure, pure mathematical vector index optimization (e.g., Product Quantization algorithms), and instructional prompt engineering heuristics (such as Few-Shot or Chain-of-Thought phrasing tips), unless evaluated as versioned software artifacts.

### C. Contributions of This Survey
Following a classic Systematization of Knowledge (SoK) arc, the primary contributions are:
1. **Structured Literature Review:** We conduct a structured, non-exhaustive multivocal literature review synthesizing 49 cited sources across peer-reviewed academic venues, technical preprints, LLMOps platform documentation, hyperscaler AI suites, and statutory regulatory frameworks.
2. **Six-Dimension Governance Taxonomy:** We establish a rigorous classification framework covering Versioning Semantics, Lifecycle State Management, Policy Enforcement, Retrieval-Time Governance, Provenance & Audit, and Regulatory Traceability.
3. **Comparative Evaluation Matrix & Gap Diagnosis:** We evaluate sixteen commercial platforms, hyperscaler AI suites, open-source frameworks, and academic proposals against our six-dimension taxonomy, diagnosing four structural industry gaps: the Tag Fallacy, the Retrieval Governance Gap, the Interface Blind Spot, and Revocation Asymmetry.
4. **Reference Architecture & Synthesis (Archon):** To close these diagnosed gaps, we synthesize Archon, a conceptual reference architecture that defines the contract schemas, policy-gated state transitions, and provenance primitives required for end-to-end prompt governance, mapping them onto cloud-native primitives across four conceptual planes.
5. **Concrete Specifications & Systems Trade-offs:** We provide concrete enterprise specifications (a PromptABI + PBOM YAML manifest and an OPA/Rego promotion gate), trace a step-by-step failure and emergency revocation walkthrough, and explicitly analyze real-world systems engineering trade-offs (tail latency, vector index recall, and cryptographic ledger growth).
6. **Open Research Roadmap:** We identify five unresolved open research challenges—ranging from decidable breaking change verification to zero-knowledge audit ledgers—providing a structured agenda for future software engineering research.

### D. Paper Organization
The remainder of this survey paper is organized as follows:
* Section II (Background & Related Work) defines foundational primitives, reviews adjacent survey literature, analyzes empirical software engineering studies, formalizes cognitive agent memory models, and dissects systemic failure modes.
* Section III (Review Methodology) describes literature-selection, search strategy, and scope.
* Section IV (Taxonomy of Governance Dimensions) presents our six-dimension classification framework and formal safety invariants.
* Section V (Thematic Literature Review) delivers synthesis across LLMOps, DevOps primitives, governed RAG, and AI regulation.
* Section VI (Comparative Synthesis & Gap Diagnosis) evaluates candidate systems and diagnoses structural industry gaps.
* Section VII (Archon: Reference Architecture) details the four conceptual planes, gap-to-mechanism matrix, formal manifests, and failure walkthrough.
* Section VIII (Empirical Prototype Evaluation) presents implementation benchmarks and formal invariant verification.
* Section IX (Open Research Problems) outlines five research challenges.
* Section X (Threats to Validity) analyzes construct, internal, and external validity.
* Section XI (Conclusion) summarizes principal findings.
* References [1]–[49] and Appendix A.

---

## II. BACKGROUND AND RELATED SURVEYS

### A. Formal Definitions and Mathematical Notations
1. **Static Prompt Artifact Version ($A_p$):** An immutable, content-addressed tuple:
   $$A_p = \langle S_{sys}, T_{usr\_schema}, K_{retrieval\_config}, \Theta_{param} \rangle$$
   where $S_{sys} \in \Sigma^*$ represents the static system instruction template; $T_{usr\_schema}$ denotes the typed input variable schema; $K_{retrieval\_config}$ defines retrieval query parameters; and $\Theta_{param}$ represents runtime model parameter bounds. The content digest $\text{digest}(A_p) = H(\text{canonical}(A_p))$ permanently binds static artifact content (satisfying Invariant I1).
2. **Dynamic Rendered Execution Instance ($I_p$):** A runtime execution instance:
   $$I_p = \langle \text{digest}(A_p), T_{usr\_values}, \{\text{digest}(k_i)\}_{k_i \in K_{ctx}}, \text{timestamp}, \text{trace\_id} \rangle$$
   capturing static version digest, dynamic input variable bindings, and retrieved document chunk digests for runtime auditability.
3. **Operational States ($\mathcal{S}$) and Active Sets ($S_{serve}, S_{retrieve}$):**
   $$\mathcal{S} = \{\text{Draft}, \text{Review}, \text{Staged}, \text{Production}, \text{Deprecated}, \text{Archived}\}$$
   * $S_{serve} \subseteq \mathcal{S}$: Active serving state set ($\{\text{Production}\}$, or $\{\text{Production}, \text{Staged}\}$ during canaries).
   * $S_{retrieve} \subseteq \mathcal{S}$: Active retrieval state set ($\{\text{Production}\}$).
4. **Guarded Transition System ($\mathcal{L}$):**
   $$\mathcal{L} = \langle \mathcal{S}, \Sigma_{trans}, \mathcal{G}, s_0, \mathcal{S}_{term} \rangle$$
   where $\Sigma_{trans}$ represents transition intents, $\mathcal{G}: \mathcal{S} \times \Sigma_{trans} \times \text{Context} \to \{\text{Allow}, \text{Deny}\}$ represents policy guards, $s_0 = \text{Draft}$, and $\mathcal{S}_{term} = \{\text{Archived}\}$.
5. **Artifact Versioning Semantics ($\mathcal{V}_p$):** Mapping $\mathcal{V}_p: A_p \to \mathbb{N} \times \mathbb{N} \times \mathbb{N}$.
6. **Policy-as-Code Evaluation ($\mathcal{P}$):** Evaluation function $\mathcal{P}(A_p, E_{eval}) \to \{\text{Pass}, \text{Fail}\}$.
7. **Cryptographic Provenance Trace ($\mathcal{T}$):**
   $$\mathcal{T}_k = \text{Hash}(\mathcal{T}_{k-1} \parallel \text{ID}_A \parallel \text{Actor} \parallel \Delta A_p \parallel \text{Timestamp} \parallel E_{eval})$$

---

## VII. ARCHON: A REFERENCE ARCHITECTURE FOR PROMPTOPS

### A. Architecture Overview: The Four Conceptual Planes
1. **Control & Policy Plane:** Manages the Guarded Transition System ($\mathcal{L}$), delegates decisions to an external Policy Decision Point (PDP) executing declarative OPA/Rego policies, and enforces dual-person separation of duties.
2. **Artifact & Dependency Plane:** Enforces canonical serialization and SHA-256 digests (Invariant I1), static AST contract checking (PromptABI), and Prompt Bill of Materials (PBOM) transitive closure (Invariant I7).
3. **Retrieval & Serving Plane:** Dynamic pointer dereferencing, lifecycle-gated vector pre-filtering ($S_{retrieve}$ HNSW partial indexes), and an out-of-band invalidation bus enforcing $\Delta_{revoke} \le 1.0\text{ s}$ across distributed edge proxies.
4. **Audit & Provenance Plane:** Tamper-evident append-only ledger ($\mathcal{T}_k$) satisfying Invariant I2, point-in-time compliance dossiers (EU AI Act Article 12 / Annex IV), and counterfactual Policy Replay.

---

*(Full manuscript text preserved and synchronized in repository)*
