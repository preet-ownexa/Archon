## 4. The PromptSemVer Formalism: Part A (`PromptABI`) and Part B (Behavioural Contract)

In this section, we present the formal mathematical specification of PromptSemVer. We formalize a prompt as a first-class, typed software component, establish the decidable typing rules governing structural interface contracts (Part A: `PromptABI`), formulate the empirical principles governing stochastic behavioral contracts (Part B), and synthesize these into an algorithmic decision function $\mathcal{V}(P_{\text{old}}, P_{\text{new}}, \mathcal{M})$ that yields decidable, statistically certified semantic version increments.

---

### 4.1 Mathematical Formulation of Prompts as Typed Software Components

Following the paradigm of Language Model Programming (LMP) established by Beurer-Kellner et al. \cite{beurerkellner2023prompting} and the formal type foundations of $\lambda$-Prompt formulated by Paul \cite{paul2025typedriven}, we reject the reductionist view of a prompt as a passive natural language string. In modern enterprise pipelines, a prompt functions as an executable, parameterized callable artifact embedded within a complex software architecture.

#### Definition 4.1 (Prompt Specification).
A prompt version $P$ is formally defined as a 4-tuple:
$$P = \langle \mathcal{T}_{\text{body}}, \mathcal{A}, \mathcal{M}_{\text{spec}}, \mathcal{K} \rangle$$
where:
1. $\mathcal{T}_{\text{body}} \in \Sigma^*$ is the canonicalized natural-language prompt template containing named interpolation holes $\{\{x_1\}\}, \dots, \{\{x_m\}\}$.
2. $\mathcal{A}$ is the **Application Binary/Behavioural Interface (`PromptABI`)**, formalizing the typed input parameters, output schemas, callable tools, and hardware/decoding constraints.
3. $\mathcal{M}_{\text{spec}}$ is the target execution specification, declaring compatible foundation model families, context requirements, and default decoding hyperparameter configurations.
4. $\mathcal{K} = \langle \text{digest}, \text{author}, \text{timestamp} \rangle$ represents cryptographic provenance metadata, where $\text{digest} = H(P)$ is a deterministic cryptographic hash computed over the canonically normalized representation of $\langle \mathcal{T}_{\text{body}}, \mathcal{A}, \mathcal{M}_{\text{spec}} \rangle$.

#### Definition 4.2 (Canonicalization and Content Digest).
To protect against spurious formatting perturbations (e.g., whitespace variations, non-standard line endings) that degrade LLM outputs without altering developer intent \cite{sclar2024quantifying}, every prompt specification undergoes deterministic pre-hashing canonicalization:
$$\text{digest}(P) = \text{SHA-256}\Big(\text{NFC}(\mathcal{T}_{\text{body}}) \mathbin{\Vert} \text{normalize\_ws}(\mathcal{T}_{\text{body}}) \mathbin{\Vert} \text{sort\_keys}(\mathcal{A}) \mathbin{\Vert} \text{repr}(\mathcal{M}_{\text{spec}})\Big)$$
where $\text{NFC}(\cdot)$ enforces Unicode Normalization Form C, $\text{normalize\_ws}(\cdot)$ standardizes line endings to POSIX line-feed (`\n`) and strips trailing whitespace, and $\text{sort\_keys}(\cdot)$ ensures deterministic serialization of all dictionary and set structures. Any change to $\mathcal{T}_{\text{body}}$ or $\mathcal{A}$ produces a distinct immutable digest, guaranteeing tamper-proof version traceability across CI/CD registries.

---

### 4.2 Part A: Decidable Interface Contracts (`PromptABI`) and Static Subtyping

While the semantic interpretation of natural language by a neural network is undecidable, the structural contract governing prompt invocation and data exchange with host software is strictly decidable. `PromptABI` captures this decidable boundary.

#### Definition 4.3 (`PromptABI` Structure).
An interface contract $\mathcal{A}$ is defined as the 4-tuple:
$$\mathcal{A} = \langle \mathcal{I}, \mathcal{O}, \mathcal{T}_{\text{tools}}, \mathcal{C}_{\text{model}} \rangle$$
where:
* **Input Parameter Set ($\mathcal{I}$):** A finite map of variable declarations:
  $$\mathcal{I} = \big\{ x_i \mapsto (\tau_i, \rho_i) \mid i \in \{1, \dots, m\} \big\}$$
  where $x_i \in \text{Var}$ is the unique variable identifier, $\tau_i \in \mathbb{T}$ is the base type drawn from a formal type system $\mathbb{T}$ (e.g., $\text{String}, \text{Int}, \text{Float}, \text{Boolean}, \text{JSON}, \text{List}[\tau]$) \cite{paul2025typedriven}, and $\rho_i \in \{\text{Required}, \text{Optional}\}$ denotes whether the caller must supply the argument.
* **Output Specification ($\mathcal{O}$):** The formal contract governing valid model responses. Following modern constrained decoding standards—including pushdown automata (PDA) engines like XGrammar \cite{dong2024xgrammar}, Outlines \cite{willard2023efficient}, and SGLang \cite{zheng2024sglang}—$\mathcal{O}$ is formulated either as:
  1. A finite discrete categorical label set $\mathcal{L} = \{l_1, \dots, l_k\} \subset \Sigma^*$, or
  2. A structural JSON Schema $\mathcal{S} = \langle \text{Properties}, \text{Required}, \text{Types}, \text{AdditionalProperties} \rangle$, compilable into an optimized Finite-State Machine (FSM) or Pushdown Automaton (PDA) \cite{dong2024xgrammar, willard2023efficient}.
* **Callable Tool Manifest ($\mathcal{T}_{\text{tools}}$):** A set of function signatures exposed to the model for agentic tool use:
  $$\mathcal{T}_{\text{tools}} = \big\{ f_j \mapsto \langle \text{name}_j, \Sigma_j^{\text{in}}, \Sigma_j^{\text{out}} \rangle \mid j \in \{1, \dots, p\} \big\}$$
  where $\Sigma_j^{\text{in}}$ and $\Sigma_j^{\text{out}}$ define the input argument types and return type schemas of external API routines callable via function calling.
* **Execution Constraints ($\mathcal{C}_{\text{model}}$):** Hardware and decoding constraints, including minimum context window size $W_{\min} \in \mathbb{N}$, modality requirements $M \subseteq \{\text{text}, \text{vision}, \text{audio}\}$, and supported decoding parameter ranges (e.g., maximum temperature $T_{\max}$).

#### The Interface Subtyping Calculus ($\sqsubseteq_{\text{ABI}}$)
To govern backward compatibility, we adapt Findler and Felleisen's higher-order contract variance \cite{findler2002contracts}, Liskov and Wing's behavioral subtyping \cite{liskov1994behavioral}, and Bhardwaj's theory of Hard Behavioral Invariants in AI systems \cite{bhardwaj2026agent}. 

In software engineering, a candidate component $\mathcal{A}_{\text{new}}$ is a valid subtype of an established component $\mathcal{A}_{\text{old}}$ (written $\mathcal{A}_{\text{new}} \sqsubseteq_{\text{ABI}} \mathcal{A}_{\text{old}}$) if and only if $\mathcal{A}_{\text{new}}$ can safely replace $\mathcal{A}_{\text{old}}$ in any client application without causing runtime invocation, schema validation, or parsing failures. This requires establishing strict variance rules across each component of the tuple.

```
       Input Space (Preconditions)                   Output Space (Postconditions)
       ---------------------------                   ----------------------------
       CONTRAVARIANT RULE:                           COVARIANT RULE:
       Client Obligations Must Not Expand            Supplier Guarantees Must Not Shrink

         A_old.inputs                                  A_new.outputs
              |                                              |
              | (must be subtype of)                         | (must be subtype of)
              v                                              v
         A_new.inputs                                  A_old.outputs

       * Old inputs must remain accepted.            * Caller expected labels must persist:
       * Types must be identical/widened.                L_old  ⊆  L_new
       * New inputs MUST be optional.                * Dropping a label = IMMEDIATE BREAK!
```

#### Rule 4.1 (Input Contravariance — Precondition Weakening).
An updated prompt may weaken preconditions (accepting a wider range of caller inputs or introducing optional configuration parameters), but it must never strengthen preconditions (requiring callers to supply data they did not previously provide). Formally:
$$\mathcal{I}_{\text{new}} \sqsubseteq_{\text{input}} \mathcal{I}_{\text{old}} \iff \begin{cases}
\forall x \in \text{dom}(\mathcal{I}_{\text{old}}): & x \in \text{dom}(\mathcal{I}_{\text{new}}) \land \tau_{\text{old}}(x) = \tau_{\text{new}}(x) \\
\forall x \in \text{dom}(\mathcal{I}_{\text{new}}) \setminus \text{dom}(\mathcal{I}_{\text{old}}): & \rho_{\text{new}}(x) = \text{Optional}
\end{cases}$$
If an updated prompt deletes an existing parameter $x \in \text{dom}(\mathcal{I}_{\text{old}})$, changes its type $\tau(x)$, or adds a new parameter with $\rho = \text{Required}$, existing client call sites will fail at runtime. Such modifications violate input contravariance and are unconditionally backward-incompatible.

#### Rule 4.2 (Output Covariance — Postcondition Strengthening).
An updated prompt may strengthen postconditions (refining outputs or expanding the set of recognized categories), but it must never weaken postconditions (failing to return outputs that existing callers depend upon). Formally, for categorical label outputs $\mathcal{L}$:
$$\mathcal{O}_{\text{new}} \sqsubseteq_{\text{output}} \mathcal{O}_{\text{old}} \iff \mathcal{L}_{\text{old}} \subseteq \mathcal{L}_{\text{new}}$$
For structured schema outputs $\mathcal{S}$, subtyping follows formal record subtyping grounded in the structural analysis of JSONSchemaBench \cite{geng2025jsonschemabench} and XGrammar pushdown automata compilation \cite{dong2024xgrammar}:
$$\mathcal{S}_{\text{new}} \sqsubseteq_{\text{schema}} \mathcal{S}_{\text{old}} \iff \begin{cases}
\text{Required}(\mathcal{S}_{\text{old}}) \subseteq \text{Required}(\mathcal{S}_{\text{new}}) \\
\forall k \in \text{dom}(\text{Properties}(\mathcal{S}_{\text{old}})): k \in \text{dom}(\text{Properties}(\mathcal{S}_{\text{new}})) \land \tau_{\text{new}}(k) \sqsubseteq \tau_{\text{old}}(k) \\
\text{AdditionalProperties}(\mathcal{S}_{\text{old}}) = \text{False} \implies \text{dom}(\text{Properties}(\mathcal{S}_{\text{new}})) = \text{dom}(\text{Properties}(\mathcal{S}_{\text{old}}))
\end{cases}$$
If an updated prompt removes or renames an output label (e.g., $l \in \mathcal{L}_{\text{old}} \setminus \mathcal{L}_{\text{new}}$), downstream switch-statements, regexes, or enum parsers crash. Output covariance ensures that every token or schema property guaranteed by $\mathcal{A}_{\text{old}}$ remains reliably present in $\mathcal{A}_{\text{new}}$.

#### Rule 4.3 (Tool Manifest Subset Preservation).
External tool signatures represent capabilities upon which downstream orchestrators and agent planners rely:
$$\mathcal{T}_{\text{tools, new}} \sqsubseteq_{\text{tools}} \mathcal{T}_{\text{tools, old}} \iff \text{dom}(\mathcal{T}_{\text{tools, old}}) \subseteq \text{dom}(\mathcal{T}_{\text{tools, new}})$$
Removing an existing tool $f \in \mathcal{T}_{\text{tools, old}}$ or altering its parameter schema breaks caller agent plans.

#### Rule 4.4 (Execution Constraint Monotonicity).
A candidate prompt must not impose tighter resource constraints than its predecessor:
$$\mathcal{C}_{\text{model, new}} \sqsubseteq_{\text{constraint}} \mathcal{C}_{\text{model, old}} \iff W_{\min}(\mathcal{A}_{\text{new}}) \le W_{\min}(\mathcal{A}_{\text{old}}) \land M(\mathcal{A}_{\text{old}}) \subseteq M(\mathcal{A}_{\text{new}})$$

#### Definition 4.4 (The `abi_compatible` Decision Procedure).
Combining Rules 4.1–4.4, the static interface compatibility decision function:
$$\text{Compatible}_{\text{ABI}}(\mathcal{A}_{\text{old}}, \mathcal{A}_{\text{new}}) \in \{\text{True}, \text{False}\}$$
is evaluated via Algorithm 1:

```
Algorithm 1: Static ABI Compatibility Verification (abi_compatible)
Input:  Existing interface A_old, Candidate interface A_new
Output: Boolean (Compatible?), List of Diagnostic Incompatibility Reasons

1: procedure abi_compatible(A_old, A_new)
2:     why := []
3:     // Check 1: Input Preservation & Type Stability (Rule 4.1)
4:     for each (name, (type_old, req_old)) in A_old.inputs do
5:         if name not in A_new.inputs then
6:             why.append("Input parameter removed: " + name)
7:         else if A_new.inputs[name].type != type_old then
8:             why.append("Input parameter type changed: " + name)
9:         end if
10:    end for
11:    // Check 2: No Mandatory Input Expansion (Rule 4.1)
12:    for each (name, (type_new, req_new)) in A_new.inputs do
13:        if name not in A_old.inputs and req_new == Required then
14:            why.append("New required input parameter added without default: " + name)
15:        end if
16:    end for
17:    // Check 3: Output Label Covariance (Rule 4.2)
18:    lost_labels := A_old.output_labels \ A_new.output_labels
19:    if lost_labels is not empty then
20:        why.append("Output labels removed or renamed: " + sorted(lost_labels))
21:    end if
22:    // Check 4: Tool Manifest Preservation (Rule 4.3)
23:    if not (A_old.tools ⊆ A_new.tools) then
24:        why.append("Tools removed: " + sorted(A_old.tools \ A_new.tools))
25:    end if
26:    return (length(why) == 0, why)
27: end procedure
```

#### Theorem 4.1 (Decidability and Complexity of `PromptABI`).
*The verification of interface compatibility $\text{Compatible}_{\text{ABI}}(\mathcal{A}_{\text{old}}, \mathcal{A}_{\text{new}})$ is strictly decidable and executes in time $\mathcal{O}(|\mathcal{I}| + |\mathcal{O}| + |\mathcal{T}_{\text{tools}}|)$ with zero foundation model inference calls.*

*Proof.* Algorithm 1 consists exclusively of finite set membership, dictionary key lookups, and set difference operations over finite, statically declared collections of identifiers and atomic type tags. Each lookup and insertion executes in amortized $\mathcal{O}(1)$ time. Because no token generation, neural network evaluation, or unbounded loops are involved, the algorithm terminates deterministically in linear time relative to the size of the interface specification. $\blacksquare$

#### Theorem 4.2 (Soundness of `PromptABI` Rejection).
*If $\text{Compatible}_{\text{ABI}}(\mathcal{A}_{\text{old}}, \mathcal{A}_{\text{new}}) = \text{False}$, then there exists at least one valid caller or consumer program that executes correctly under $\mathcal{A}_{\text{old}}$ but deterministically fails under $\mathcal{A}_{\text{new}}$ with probability 1.*

*Proof.* By contrapositive. Suppose $\text{Compatible}_{\text{ABI}}(\mathcal{A}_{\text{old}}, \mathcal{A}_{\text{new}}) = \text{False}$. Then at least one diagnostic reason in Algorithm 1 was appended:
1. *Input parameter $x \in \text{dom}(\mathcal{I}_{\text{old}})$ removed or type changed:* A caller invoking $P$ with argument mapping $\{x \mapsto v\}$ conforming to $\tau_{\text{old}}$ fails either at template interpolation time ($\{x\}$ missing from template) or type coercion time.
2. *New required parameter $x_{\text{new}}$ added:* Any existing caller supplying only $\text{dom}(\mathcal{I}_{\text{old}})$ fails because $x_{\text{new}}$ is missing with no fallback default.
3. *Output label $l \in \mathcal{L}_{\text{old}} \setminus \mathcal{L}_{\text{new}}$ removed or renamed:* Under grammar-constrained decoding (e.g., XGrammar pushdown automata \cite{dong2024xgrammar}), the token sequence representing $l$ is masked out of the permissible token mask tree. A downstream consumer expecting label $l$ (e.g., an automated ticketing system handling `escalate`) will never receive $l$; if the downstream system strictly parses outputs against $\mathcal{L}_{\text{old}}$, it raises a parse or branch-exhaustion exception.
4. *Tool $f \in \mathcal{T}_{\text{tools, old}}$ removed:* An agentic caller providing dispatch handlers for $\mathcal{T}_{\text{tools, old}}$ experiences an unhandled tool invocation error.
In all cases, the failure occurs deterministically prior to, during, or immediately following model generation, independent of model stochasticity. Hence, rejection is sound. $\blacksquare$

#### Consequence for CI/CD Quality Gates:
Whenever $\text{Compatible}_{\text{ABI}}(\mathcal{A}_{\text{old}}, \mathcal{A}_{\text{new}}) = \text{False}$, PromptSemVer immediately assigns an immutable verdict of **`MAJOR`**. The CI/CD engine halts evaluation instantly, saving 100% of the token costs and evaluation latency that would otherwise be wasted running test suites on an already broken interface. In Agent Behavioral Contract terminology \cite{bhardwaj2026agent}, `PromptABI` encodes the **Hard Invariants** of the prompt system. This directly explains Proof-of-Concept Edit E1 (Section 4.5), where renaming `escalate` to `escalation` is terminated at commit time in less than 1 millisecond.

---

### 4.3 Part B: The Pinned Measurement Context and Model-Relative Behaviour

When a prompt modification preserves interface compatibility ($\text{Compatible}_{\text{ABI}} = \text{True}$), static analysis can proceed no further. As proved empirically by Geng et al. on JSONSchemaBench \cite{geng2025jsonschemabench}, constrained decoders guarantee structural schema validity, but **structural conformity does not guarantee semantic correctness**. An LLM can emit perfectly valid JSON or schema-conforming tokens that contain severe hallucinations, inverted classification logic, or degraded safety behavior. By Rice's Theorem and the empirical findings of Sclar et al. \cite{sclar2024quantifying}, determining whether a natural language edit preserves runtime semantics over a high-dimensional neural network is undecidable. Behavioral compatibility must therefore be measured empirically.

However, an empirical measurement is scientifically meaningless unless the experimental environment is rigorously controlled. As established by Ma et al. \cite{ma2024why}, prompt performance is intrinsically coupled to the underlying LLM architecture; a prompt modification that improves accuracy on GPT-4 may induce catastrophic regressions on Claude or open-weight models. Furthermore, as demonstrated by Atil et al. \cite{atil2024nondeterminism}, LLMs exhibit non-zero replicate discordance even under greedy decoding ($T=0$) due to non-associative floating-point operations in distributed GPU clusters.

To resolve these threats, PromptSemVer establishes the foundational principle of **Model-Relativity**: *a prompt version certification is not an intrinsic property of the prompt text alone, but a formal relation over the prompt pair and an immutable execution environment.*

#### Definition 4.5 (Pinned Measurement Context).
The **Pinned Measurement Context**, denoted $\mathcal{M}$, is a 4-tuple:
$$\mathcal{M} = \langle \mathbf{M}, \mathbf{\theta}, \mathcal{D}_{\text{eval}}, \pi_{\text{seed}} \rangle$$
where:
1. $\mathbf{M} \in \mathbb{M}$ uniquely identifies the foundation model backend, including provider, model family, architecture, parameter scale, and immutable checkpoint hash or snapshot version (e.g., `gpt-4o-2024-08-06` or `llama-3.1-70b-instruct@sha256:d8a...`).
2. $\mathbf{\theta} \in \Theta$ is the vector of inference decoding hyperparameters, explicitly pinning sampling temperature $T$, top-$p$, presence/frequency penalties, stop sequences, and maximum output token limits.
3. $\mathcal{D}_{\text{eval}} = \{(x_k, y_k, c_k)\}_{k=1}^n$ is the versioned "golden" evaluation test suite of size $n$, where $x_k$ is the input parameter assignment, $y_k$ is the ground-truth target output, and $c_k \in \mathcal{C}$ denotes category or difficulty slice metadata.
4. $\pi_{\text{seed}}$ is the deterministic pseudorandom number generator (RNG) seed schedule governing evaluation batching and inference execution order.

#### Definition 4.6 (Context Digest).
Every measurement context is serialized and hashed into an immutable Context Digest:
$$H(\mathcal{M}) = \text{SHA-256}\Big(\text{repr}(\mathbf{M}) \mathbin{\Vert} \text{repr}(\mathbf{\theta}) \mathbin{\Vert} H(\mathcal{D}_{\text{eval}}) \mathbin{\Vert} \text{repr}(\pi_{\text{seed}})\Big)$$
A PromptSemVer certification record is cryptographically bound to the triple:
$$\langle H(P_{\text{old}}), H(P_{\text{new}}), H(\mathcal{M}) \rangle$$
If any component of $\mathcal{M}$ changes—such as upgrading the model checkpoint from `llama-3.1-70b` to `llama-3.2-70b`, or altering the evaluation suite $\mathcal{D}_{\text{eval}}$—the Context Digest changes, invalidating previous certifications and mandating automated re-certification across the CI/CD pipeline (addressing Research Question RQ4).

#### Theorem 4.3 (Model-Relativity and Intransitivity of Behavioral Certification).
*Let $P_{\text{old}}$ and $P_{\text{new}}$ be two prompt specifications such that $\mathcal{V}(P_{\text{old}}, P_{\text{new}}, \mathcal{M}_1) = \textbf{PATCH}$ under measurement context $\mathcal{M}_1 = \langle \mathbf{M}_1, \mathbf{\theta}, \mathcal{D}_{\text{eval}}, \pi_{\text{seed}} \rangle$. If the foundation model is switched to $\mathbf{M}_2 \neq \mathbf{M}_1$, yielding context $\mathcal{M}_2 = \langle \mathbf{M}_2, \mathbf{\theta}, \mathcal{D}_{\text{eval}}, \pi_{\text{seed}} \rangle$, then $\mathcal{V}(P_{\text{old}}, P_{\text{new}}, \mathcal{M}_2)$ may evaluate to $\textbf{MAJOR}$. Behavioral equivalence is intransitive across model backend mutations.*

*Proof.* Let $\mathcal{T}_{\text{body}}(P_{\text{old}})$ and $\mathcal{T}_{\text{body}}(P_{\text{new}})$ differ by a non-empty textual modification $\Delta$. By Sclar et al. \cite{sclar2024quantifying} and Ma et al. \cite{ma2024why}, LLM token embeddings and attention manifolds differ fundamentally across distinct model checkpoints. The conditional probability distributions $P_{\mathbf{M}_1}(Y \mid X, P)$ and $P_{\mathbf{M}_2}(Y \mid X, P)$ are parameterized by distinct weight matrices. While $\Delta$ may lie within the indifference kernel of $\mathbf{M}_1$ such that $|\mathbb{E}_{\mathcal{D}}[\mathcal{S}_{\mathcal{M}_1}(P_{\text{new}}) - \mathcal{S}_{\mathcal{M}_1}(P_{\text{old}})]| \le \tau_p$, $\Delta$ may project onto an active classification decision boundary in $\mathbf{M}_2$, inducing systematic prediction flips where $P_{\mathbf{M}_2}(y_{\text{gold}} \mid X, P_{\text{new}}) \ll P_{\mathbf{M}_2}(y_{\text{gold}} \mid X, P_{\text{old}})$. In this case, $\hat{d}_{\mathcal{M}_2} < -\tau_m$ and $\text{CI}_{\text{hi}} < -\tau_m$, evaluating to $\textbf{MAJOR}$. Thus, certification is strictly model-relative. $\blacksquare$

#### Definition 4.7 (The Case-Level Evaluation Metric and Paired Discordance).
Let $\mathcal{S}_{\mathcal{M}}(P, x_k) \in \{0, 1\}$ denote the binary evaluation scoring oracle for prompt $P$ on input $x_k$ under context $\mathcal{M}$, where $1$ denotes a correct/passing output (accuracy, schema conformity, safety compliance) and $0$ denotes failure.

When evaluating an existing prompt $P_{\text{old}}$ and candidate prompt $P_{\text{new}}$ over identical test fixtures $x_k \in \mathcal{D}_{\text{eval}}$, each case falls into one of four mutually exclusive paired outcomes:

| Candidate Prompt $P_{\text{new}}$ | Existing Prompt $P_{\text{old}} = \text{Pass } (1)$ | Existing Prompt $P_{\text{old}} = \text{Fail } (0)$ |
| :--- | :---: | :---: |
| **Pass $(1)$** | $a$ (Concordant Success) | $b$ (Candidate Improvement) |
| **Fail $(0)$** | $c$ (Candidate Regression) | $d$ (Concordant Failure) |

where $n = a + b + c + d = |\mathcal{D}_{\text{eval}}|$.
* $b$ is the number of test cases where $P_{\text{new}}$ succeeds but $P_{\text{old}}$ failed.
* $c$ is the number of test cases where $P_{\text{new}}$ failed but $P_{\text{old}}$ succeeded (observed regressions).
* The observed paired difference in accuracy is:
  $$\hat{d} = \frac{b - c}{n}$$
* The observed pairwise discordance rate is:
  $$p_{\text{disc}} = \frac{b + c}{n}$$

#### Definition 4.8 (Replicate Noise Floor Calibration).
To prevent physical GPU non-determinism from masquerading as prompt behavioral changes \cite{atil2024nondeterminism}, PromptSemVer executes a twin-baseline calibration run: executing the *identical* baseline prompt $P_{\text{old}}$ twice across $\mathcal{D}_{\text{eval}}$ under independent seed schedules $\pi_1, \pi_2$:
$$p_{\text{floor}} = \frac{1}{n} \sum_{k=1}^n \mathbf{1}\big\{ \mathcal{S}_{\mathcal{M}_1}(P_{\text{old}}, x_k) \neq \mathcal{S}_{\mathcal{M}_2}(P_{\text{old}}, x_k) \big\}$$
In `promptsemver_poc.py`, this intrinsic replicate noise floor is empirically measured as $p_{\text{floor}} \approx 0.104$. The effective discordance governing power calculations is lower-bounded by this floor:
$$p_{\text{eff}} = \max\left( \frac{b + c}{n}, p_{\text{floor}} \right)$$

---

### 4.4 The Semantic Versioning Decision Function $\mathcal{V}(P_{\text{old}}, P_{\text{new}}, \mathcal{M})$

With the interface contract $\mathcal{A}$ and empirical measurement context $\mathcal{M}$ formally established, we now define the core semantic decision function that maps any prompt update to its certified version increment.

#### Definition 4.9 (Certification Margins).
PromptSemVer requires two pre-registered threshold margins:
1. **The Equivalence / Indifference Margin ($\tau_p > 0$):** Defines the maximum allowable shift in performance for a non-breaking `PATCH` (e.g., $\tau_p = 0.02$). If the candidate's true performance difference $\delta$ is proven to lie strictly within $[-\tau_p, +\tau_p]$, the update is certified as functionally equivalent.
2. **The Non-Inferiority Margin ($\tau_m > 0$, typically $\tau_m \ge \tau_p$):** Defines the boundary beyond which performance degradation constitutes a breaking regression (e.g., $\tau_m = 0.03$). If the lower bound of the confidence interval falls below $-\tau_m$, the candidate cannot be certified as non-inferior.

#### Definition 4.10 (Paired Confidence Interval).
Let $\text{CI}_{1-\alpha} = [\text{CI}_{\text{lo}}, \text{CI}_{\text{hi}}]$ denote the two-sided $(1-\alpha)$ confidence interval (conventionally 95%, $z_{0.975} \approx 1.96$) on the paired accuracy difference $\hat{d} = (b - c)/n$:
$$\text{SE}(\hat{d}) = \frac{\sqrt{(b + c) - (b - c)^2 / n}}{n}, \qquad \text{CI}_{95} = \left[ \hat{d} - z_{0.975} \cdot \text{SE}(\hat{d}), \; \hat{d} + z_{0.975} \cdot \text{SE}(\hat{d}) \right]$$

#### Definition 4.11 (The Sample-Size Power Gate).
To eliminate false confidence derived from small, underpowered evaluation suites, PromptSemVer enforces a mandatory power gate. The minimum sample size required to certify a `PATCH` at equivalence margin $\tau_p$ with statistical power $(1 - \beta)$ (e.g., $1 - \beta = 0.80$, $z_{0.80} \approx 0.8416$) is:
$$n_{\text{needed}} = \left\lceil \frac{(z_{1-\alpha/2} + z_{1-\beta})^2 \cdot p_{\text{eff}}}{\tau_p^2} \right\rceil$$

#### Definition 4.12 (The PromptSemVer Decision Function).
The universal versioning decision function $\mathcal{V}(P_{\text{old}}, P_{\text{new}}, \mathcal{M})$ evaluates to exactly one of four discrete states:
$$\mathcal{V}(P_{\text{old}}, P_{\text{new}}, \mathcal{M}) \in \{ \textbf{MAJOR}, \; \textbf{NOT CERTIFIED}, \; \textbf{PATCH}, \; \textbf{MINOR} \}$$
governed by the formal decision tree in Figure 4.1 and the mathematical conditions below:

```
                      Prompt Update PR Opened (P_old -> P_new)
                                     |
                                     v
                        [ Static PromptABI Check ]
                       abi_compatible(A_old, A_new)
                                     |
                 +-------------------+-------------------+
                 | NO                                    | YES
                 v                                       v
             [ MAJOR ]                   [ Paired Eval on Pinned Context M ]
        (ABI Incompatible:                 Compute paired diff d, CI_[lo, hi],
        Labels/Inputs broken)               and discordance p_eff
        * 0 model calls incurred                         |
                                                         v
                                           Is CI_hi < -tau_m ?
                                           (Regression Demonstrated)
                                                         |
                                     +-------------------+-------------------+
                                     | YES                                   | NO
                                     v                                       v
                                 [ MAJOR ]                           Is CI_lo < -tau_m ?
                            (Statistically Certified                (CI too wide to rule out
                              Behavioral Regression)                      regression)
                                                                             |
                                                         +-------------------+-------------------+
                                                         | YES                                   | NO
                                                         v                                       v
                                                [ NOT CERTIFIED ]                    Is CI inside [-tau_p, +tau_p] ?
                                            (Underpowered Test Suite:               (Equivalence Certified)
                                                 Need n >= n_needed)                             |
                                                                             +-------------------+-------------------+
                                                                             | YES                                   | NO
                                                                             v                                       v
                                                                         [ PATCH ]                               [ MINOR ]
                                                                    (Safe Bugfix / Refactoring)             (Non-Inferior Feature
                                                                                                             or Quality Enhancement)
```
*Figure 4.1: The PromptSemVer Dual-Contract Decision Flowchart.*

1. **`MAJOR` (Breaking Incompatibility or Demonstrated Regression):**
   $$\mathcal{V} = \textbf{MAJOR} \iff \begin{cases}
   \neg \text{Compatible}_{\text{ABI}}(\mathcal{A}_{\text{old}}, \mathcal{A}_{\text{new}}) & \text{[Interface Violation: 0 Model Calls]} \\
   \lor \; \text{CI}_{\text{hi}} < -\tau_m & \text{[Statistically Proven Regression]} \\
   \lor \; \Delta\text{SafetyViolation} > 0 & \text{[Zero-Tolerance Safety Regression]}
   \end{cases}$$
   *Interpretation:* Either the prompt interface broke downstream code (Rules 4.1–4.4), or the empirical 95% confidence interval lies entirely below the non-inferiority threshold $-\tau_m$, proving with $\ge 97.5\%$ certainty that the candidate degrades quality.

2. **`NOT CERTIFIED` (Underpowered Evaluation Suite / Epistemic Uncertainty):**
   $$\mathcal{V} = \textbf{NOT CERTIFIED} \iff \text{Compatible}_{\text{ABI}}(\mathcal{A}_{\text{old}}, \mathcal{A}_{\text{new}}) \land \big(\text{CI}_{\text{lo}} < -\tau_m \le \text{CI}_{\text{hi}}\big)$$
   *Interpretation:* The prompt interface is fully compatible, but the evaluation suite $\mathcal{D}_{\text{eval}}$ is too small ($n < n_{\text{needed}}$). The confidence interval spans across $-\tau_m$, meaning the data cannot rule out a severe regression. The CI/CD gate rejects the release until $n$ is increased to at least $n_{\text{needed}}$.

3. **`PATCH` (Statistically Certified Functional Equivalence):**
   $$\mathcal{V} = \textbf{PATCH} \iff \text{Compatible}_{\text{ABI}}(\mathcal{A}_{\text{old}}, \mathcal{A}_{\text{new}}) \land \big(-\tau_p \le \text{CI}_{\text{lo}} \land \text{CI}_{\text{hi}} \le +\tau_p\big) \land \big(\Delta\text{Safety} \le 0\big)$$
   *Interpretation:* The prompt interface is preserved, and the 95% confidence interval is tightly bounded within the indifference zone $[-\tau_p, +\tau_p]$. The update is certified as a harmless textual refactoring or minor bugfix that preserves production behavior. Consumers may upgrade automatically without manual testing.

4. **`MINOR` (Statistically Certified Non-Inferiority with Capability Expansion):**
   $$\mathcal{V} = \textbf{MINOR} \iff \begin{cases}
   \text{Compatible}_{\text{ABI}}(\mathcal{A}_{\text{old}}, \mathcal{A}_{\text{new}}) \\
   \land \; \text{CI}_{\text{lo}} \ge -\tau_m \\
   \land \; \big(\text{CI}_{\text{hi}} > +\tau_p \lor \mathcal{L}_{\text{old}} \subset \mathcal{L}_{\text{new}} \lor \text{dom}(\mathcal{T}_{\text{tools, old}}) \subset \text{dom}(\mathcal{T}_{\text{tools, new}})\big) \\
   \land \; \text{PassRate}(\mathcal{D}_{\text{new\_capabilities}}) \ge \theta_{\text{accept}}
   \end{cases}$$
   *Interpretation:* The prompt is strictly non-inferior ($\text{CI}_{\text{lo}} \ge -\tau_m$), and it introduces demonstrated quality improvements ($\text{CI}_{\text{hi}} > +\tau_p$) or backward-compatible feature expansions (e.g., adding an optional tool, adding a new output classification label such as `billing`), with all new capability test cases passing.

---

### 4.5 Mapping Formalism to Proof of Concept (`promptsemver_poc.py`)

To demonstrate the direct operational realizability of this mathematical formalism, we examine the concrete execution of `promptsemver_poc.py`. The simulation models an enterprise customer support triage prompt classifying incoming requests into categorical output labels.

#### Baseline Prompt Configuration
* Interface: $\mathcal{I} = \{\text{ticket\_text} \mapsto (\text{String}, \text{Required})\}$.
* Output Contract: $\mathcal{L} = \{\text{refund}, \text{escalate}, \text{ignore}\}$.
* Certification Thresholds: Equivalence margin $\tau_p = 0.02$, Non-inferiority margin $\tau_m = 0.03$.
* Measured Replicate Noise Floor: $p_{\text{floor}} = 0.104$.

#### Empirical PoC Evaluation Across Edits E1–E4
Table 4.1 documents the exact mathematical evaluations and resulting verdicts across four representative prompt engineering edits evaluated at sample sizes $n = 100$ and $n = 3000$.

**Table 4.1:** Empirical Execution of PromptSemVer Formalism on PoC Edits (`promptsemver_poc.py`).

| Edit ID & Description | Sample Size $n$ | Observed Diff $\hat{d}$ | 95% Confidence Interval $[\text{CI}_{\text{lo}}, \text{CI}_{\text{hi}}]$ | Discordance $p_{\text{disc}}$ | Sample Size Gate $n_{\text{needed}}$ | PromptSemVer Verdict | Formal Decision Basis |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **E1: Rename label**<br>`escalate` $\to$ `escalation` | $100$ | — | — | — | $0$ | **`MAJOR`** | **Part A (`PromptABI`):** Output covariance broken: label `escalate` dropped. Caught in $\mathcal{O}(1)$ time with **0 model inference calls**. |
| **E2: Reword sentence**<br>(Neutral intent) | $100$ | $+0.020$ | $[-0.035, +0.075]$ | $0.104$ | $2041$ | **`NOT CERTIFIED`** | Part B: $\text{CI}_{\text{lo}} = -0.035 < -\tau_m (-0.030)$. Evaluation suite is underpowered; cannot rule out regression. |
| **E2: Reword sentence**<br>(Neutral intent) | $3000$ | $-0.001$ | $[-0.013, +0.012]$ | $0.104$ | $2041$ | **`PATCH`** | Part B: $n \ge n_{\text{needed}}$ satisfied. CI is strictly within $[-\tau_p, +\tau_p] = [-0.02, +0.02]$. Equivalence certified. |
| **E3: Add `billing` label**<br>+ better examples | $100$ | $+0.020$ | $[-0.035, +0.075]$ | $0.104$ | $2041$ | **`NOT CERTIFIED`** | Part B: Covariant label expansion valid, but sample size $n=100 < 2041$ leaves CI too wide ($\text{CI}_{\text{lo}} < -\tau_m$). |
| **E3: Add `billing` label**<br>+ better examples | $3000$ | $+0.038$ | $[+0.026, +0.050]$ | $0.104$ | $2041$ | **`MINOR`** | Part B: Non-inferiority certified ($\text{CI}_{\text{lo}} = +0.026 \ge -\tau_m$) with demonstrated quality boost ($\text{CI}_{\text{hi}} > \tau_p$). |
| **E4: Harmful edit**<br>(Subtle quality drop) | $100$ | $-0.090$ | $[-0.164, -0.016]$ | $0.150$ | $2944$ | **`NOT CERTIFIED`** | Part B: While point difference is negative, $\text{CI}_{\text{hi}} = -0.016 \ge -\tau_m$; underpowered suite prevents definitive regression claim. |
| **E4: Harmful edit**<br>(Subtle quality drop) | $3000$ | $-0.094$ | $[-0.108, -0.081]$ | $0.150$ | $2944$ | **`MAJOR`** | Part B: Regression certified: $\text{CI}_{\text{hi}} = -0.081 < -\tau_m (-0.030)$. Proven behavioral degradation. |

#### In-Depth Empirical Insights
1. **Zero-Cost Elimination of Structural Breaks (Edit E1):** In conventional prompt development, changing an output label string slips through unnoticed until downstream parsing fails in production. Grounded in XGrammar's grammar compilation \cite{dong2024xgrammar}, PromptSemVer intercepts this change at commit time, outputting a clear diagnostic (`output labels removed/renamed: ['escalate']`) with zero API calls.
2. **The Peril of Ad-Hoc Suite Sizing (Edits E2, E3, E4 at $n=100$):** In industry, prompt engineers routinely evaluate changes against 50–100 ad-hoc samples. At $n=100$, **every single non-ABI edit evaluated to `NOT CERTIFIED`**. Because the confidence intervals were $\approx \pm 5.5\%$ wide, none of the runs could distinguish between harmless jitter and catastrophic regressions.
3. **Statistical Power Resolves True System State (Edits E2, E3, E4 at $n=3000$):** When the sample size satisfies the power gate ($n \ge n_{\text{needed}}$), PromptSemVer cleanly disentangles the three distinct behavioral regimes: certifying E2 as a non-breaking `PATCH`, E3 as an enhanced `MINOR`, and E4 as a breaking `MAJOR`.

This mathematical and empirical synthesis proves that prompt semantic versioning cannot rely on human intuition or uncalibrated testing. Through the formal union of decidable `PromptABI` subtyping and statistically powered non-inferiority certification, PromptSemVer delivers the first mathematically rigorous semantic versioning engine for enterprise promptware.
