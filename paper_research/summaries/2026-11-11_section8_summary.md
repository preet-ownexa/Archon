# Daily Literature Summary: 2026-11-11 (Day 8)

**Target Paper Section:** Section 8: Threats to Validity, Limitations, and Conclusion  
**Theme:** Test suite coverage adequacy in neural/LLM software testing, statistical validity of asymptotic normal approximations in small-sample paired designs, and composite/multi-agent prompt dependencies with cascading error propagation.  
*(Note: Prior daily literature summaries covering Sections 1–7 are archived in [`2026-11-10_section1_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section1_summary.md) through [`2026-11-10_section7_summary.md`](file:///Users/chokshi/Documents/Archon/paper_research/summaries/2026-11-10_section7_summary.md)).*

---

## 1. Researched Academic Papers

### Paper 1: From Spark to Fire: Modeling and Mitigating Error Cascades in LLM-Based Multi-Agent Collaboration
* **Authors:** Yizhe Xie, Congcong Zhu, Xinyue Zhang, Tianqing Zhu, Dayong Ye, Minfeng Qi, Huajie Chen, Wanlei Zhou
* **Year:** 2026
* **Venue:** *arXiv preprint arXiv:2603.04474* (March 2026)
* **Link / DOI:** [arXiv:2603.04474](https://arxiv.org/abs/2603.04474)
* **Key Findings:**
  1. Investigated the systemic reliability bottleneck of Large Language Model-based Multi-Agent Systems (LLM-MAS): localized atomic errors, subtle hallucinations, and minor prompt drift do not remain isolated; instead, they compound iteratively across message dependencies and solidify into catastrophic, system-wide **false consensus**.
  2. Abstracted multi-agent collaboration into a **directed dependency graph** $G = (V, E)$, mathematically formulating information provenance, state transitions, and error diffusion dynamics. Defined early-stage risk criteria to detect and quantify cascade vulnerability before multi-round interactions lock in failures.
  3. Identified and empirically validated three core vulnerability classes across six mainstream multi-agent orchestration frameworks:
     * **Cascade Amplification:** Downstream agents inherit upstream outputs, treating them with implicit structural trust, thereby exponentially magnifying initial deviations.
     * **Topological Sensitivity:** Network topology dictates failure severity; errors originating in central hub/orchestrator nodes inflict far greater system degradation than peripheral leaf-agent errors.
     * **Consensus Inertia:** Once multi-agent dialogue reaches shared false consensus across multiple rounds, the network develops structural resistance to correction, making recovery computationally intractable.
  4. Demonstrated that injecting just a single atomic error seed into an upstream prompt or context can trigger systemic collapse across the entire multi-agent workflow. Proposed a message-layer genealogy-graph plugin that tracks semantic lineage and halts error cascades, raising defense success rates from ~0.32 to over 0.89.
* **Exact Connection to PromptSemVer:**
  * **External Validity & Compositional Prompt Architectures (Section 8.1):** In enterprise AI engineering, prompts rarely operate as isolated single-step endpoints; they form complex prompt chains, autonomous agent graphs, and hierarchical DAG workflows. Xie et al. provide the formal foundation for discussing the boundary conditions of component-level semantic versioning. Specifically, if PromptSemVer certifies a prompt modification as an isolated `PATCH` under local tolerance $\tau_p$, downstream consumers in an agent graph may nevertheless amplify this microscopic behavioral shift into a macroscopic system failure due to *cascade amplification* and *topological sensitivity*.
  * **Future Work on Compositional Prompt Contracts (Section 8.3):** Xie et al.'s directed dependency graph formalism directly motivates PromptSemVer's proposed extension: a **Compositional Prompt Contract Algebra**. By modeling enterprise prompt networks as typed DAGs, PromptSemVer can compute end-to-end variance propagation bounds and verify whether a localized `PATCH` maintains global system invariants without requiring re-evaluation of the entire multi-agent graph.

---

### Paper 2: Recommended Tests and Confidence Intervals for Paired Binomial Proportions
* **Authors:** Morten W. Fagerland, Stian Lydersen, Petter Laake
* **Year:** 2014
* **Venue:** *Statistics in Medicine*, Vol. 33, No. 16, pp. 2849–2875
* **Link / DOI:** [DOI: 10.1002/sim.6148](https://doi.org/10.1002/sim.6148) / [PubMed: 24623485](https://pubmed.ncbi.nlm.nih.gov/24623485/)
* **Key Findings:**
  1. Conducted an exhaustive, large-scale comparative evaluation of 11 hypothesis tests and 14 confidence interval methods for matched-pair binary data (paired binomial proportions), assessing coverage probability, interval width, and Type I error rates across sample sizes ranging from $n=10$ to $n=1000$.
  2. Proved that the widely used standard asymptotic **Wald confidence interval** for paired proportion difference exhibits catastrophic undercoverage—frequently dropping to 80%–88% coverage for nominal 95% intervals—whenever the total number of discordant pairs ($b+c$) is small ($b+c < 20$) or when marginal proportions are close to 0 or 1.
  3. Evaluated exact conditional tests (such as the standard exact McNemar test) and demonstrated that they are excessively conservative, resulting in severe loss of statistical power and unnecessarily wide intervals.
  4. Strongly recommended the **asymptotic score interval** (Tango / Wilson-based) and the **Agresti–Min interval** (which incorporates pseudo-count smoothing) for constructing confidence intervals for paired differences, proving that they maintain nominal coverage even in small-sample and sparse-discordance regimes. Recommended the **McNemar mid-$p$ test** for hypothesis testing of paired proportions.
* **Exact Connection to PromptSemVer:**
  * **Statistical & Construct Validity (Section 8.1):** PromptSemVer's Part B behavioural certification relies on paired non-inferiority testing and confidence bounds on accuracy difference $\hat{d} = (b - c)/n$. Fagerland et al. provide crucial statistical grounding for our validity analysis:
    * In small evaluation suites ($n \le 100$), if discordant counts $b+c$ are sparse, naive Wald approximations collapse, yielding dangerously anticonservative intervals that could falsely certify an unsafe prompt as a `PATCH`.
    * This directly justifies PromptSemVer's **automated power gate**: $n \ge \lceil (z_{1-\alpha} + z_{1-\beta})^2 \cdot p_{\text{disc}} / \tau^2 \rceil$. The power gate prevents evaluation in sparse discordant regimes by enforcing sufficient sample sizes ($n \ge 2,000$ to $3,000$) where asymptotic normal approximations (Newcombe/Tango) achieve robust nominal coverage.
    * For constrained CI environments where $n$ cannot reach the power gate threshold, Fagerland et al.'s findings establish the exact mathematical fallback: PromptSemVer specifies the Agresti–Min pseudo-count smoothed interval or score interval rather than the unadjusted Wald interval.

---

### Paper 3: DeepGauge: Multi-Granularity Testing Criteria for Deep Learning Systems
* **Authors:** Lei Ma, Felix Juefei-Xu, Fuyuan Zhang, Jiyuan Sun, Minhui Xue, Bo Li, Chunyang Chen, Ting Su, Li Li, Yang Liu, Jianjun Zhao, Yadong Wang
* **Year:** 2018
* **Venue:** *Proceedings of the 33rd ACM/IEEE International Conference on Automated Software Engineering (ASE 2018)*, pp. 120–131
* **Link / DOI:** [DOI: 10.1145/3238147.3238202](https://doi.org/10.1145/3238147.3238202) / [ACM Digital Library](https://dl.acm.org/doi/10.1145/3238147.3238202)
* **Key Findings:**
  1. Addressed the fundamental test adequacy gap in neural software: traditional structural code coverage metrics (statement, branch, MC/DC) are completely inapplicable to deep learning systems because deep neural networks are parameterized by continuous distributed representations rather than discrete control-flow branches.
  2. Formulated **DeepGauge**, a comprehensive multi-granularity testing criteria framework spanning:
     * **Neuron-level coverage:** $k$-multisection neuron coverage (KMNC), neuron boundary coverage (NBC), and strong neuron activation coverage (SNAC) to evaluate whether activation ranges and extreme corner-case values are exercised.
     * **Layer-level pattern coverage:** Top-$k$ neuron coverage (TKNC) and Top-$k$ neuron pattern coverage (TKNP) to capture representative functional combinations and semantic processing pathways across layers.
  3. Demonstrated empirically across major vision and NLP architectures that standard validation and test datasets cluster heavily in "major functional regions" of the activation space, leaving over 65% of corner-case and boundary activation zones completely unexercised.
  4. Proved that inputs designed to satisfy multi-granularity coverage criteria are dramatically more effective at uncovering latent defects, adversarial vulnerabilities, and silent behavioral degradations.
* **Exact Connection to PromptSemVer:**
  * **Internal Validity & Test Suite Representativeness (Section 8.1):** PromptSemVer's behavioral certification is formally conditioned on the evaluation dataset: $\mathcal{D}_{\text{eval}}$. Ma et al.'s core insight—that standard test suites oversample common operational modes while severely undersampling boundary states—reveals an essential internal threat to validity: a prompt revision certified as a `PATCH` over an unrepresentative $\mathcal{D}_{\text{eval}}$ may harbor severe regressions on corner-case or out-of-distribution enterprise inputs.
  * **Future Work on Semantic Test Adequacy for Prompts (Section 8.3):** Prompt engineering currently lacks formal test adequacy criteria analogous to structural code coverage. DeepGauge's multi-granularity framework inspires our proposed **Semantic Prompt Adequacy Criteria**: defining intent-distribution coverage, prompt parameter mutation coverage, and boundary embedding coverage to ensure that $\mathcal{D}_{\text{eval}}$ thoroughly stress-tests prompt contracts before certification.
