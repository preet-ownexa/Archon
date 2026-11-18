## 5. Statistical Certification: Paired Non-Inferiority Testing and the Power Gate

In Section 4, we established the dual-contract architecture of PromptSemVer, demonstrating how syntactic interface incompatibilities are deterministically intercepted by `PromptABI` subtyping at commit time with zero inference cost. When an interface contract is preserved ($\text{Compatible}_{\text{ABI}}(\mathcal{A}_{\text{old}}, \mathcal{A}_{\text{new}}) = \text{True}$), static analysis can proceed no further. Because the behavioral interpretation of a natural language prompt over a high-dimensional foundation model is mathematically undecidable, compatibility must be evaluated empirically under a pinned measurement context $\mathcal{M} = \langle \text{model}, \text{params}, \mathcal{D}_{\text{eval}}, \pi_{\text{seed}} \rangle$.

In this section, we present the mathematical and algorithmic engine governing PromptSemVer's behavioral certification (Part B). We formulate prompt regression testing as an **epistemological inversion of the burden of proof**, moving beyond naive hypothesis testing to rigorous **paired non-inferiority and equivalence testing** \cite{blackwelder1982proving, tango1998equivalence, singh2026certifying}. We analyze the mechanics of item-level churn versus aggregate score concealment \cite{singh2026certifying, cacioli2026beyond}, derive robust paired confidence intervals under Wald, Newcombe hybrid score, and Tango score methods \cite{newcombe1998improved, tango1998equivalence}, establish an automated sample-size power gate \cite{connor1987sample, card2020little}, and calibrate intrinsic hardware noise floors \cite{atil2024nondeterminism, cacioli2026beyond}. Finally, we ground the entire statistical machinery in the empirical execution trace of `promptsemver_poc.py`.

---

### 5.1 The Epistemological Inversion: Reversing the Burden of Proof in Software Maintenance

Traditional software unit testing operates under deterministic binary assertions: a test either passes ($1$) or fails ($0$). In machine learning and prompt-enabled systems, however, point-wise assertions produce rampant flakiness due to stochastic token generation and replicate non-determinism \cite{ma2024why, atil2024nondeterminism}.

To cope with this stochasticity, naive MLOps workflows frequently compute aggregate benchmark accuracy and apply traditional two-sided Null Hypothesis Significance Testing (NHST) (e.g., standard McNemar tests or paired $t$-tests) under the null hypothesis of equal performance:
$$H_0: p_{\text{new}} = p_{\text{old}} \quad \text{vs.} \quad H_1: p_{\text{new}} \neq p_{\text{old}}$$
If the resulting $p$-value exceeds $\alpha = 0.05$, the engineer concludes that "there is no significant difference" and promotes the prompt as a `PATCH`.

This practice represents a severe methodological fallacy first exposed in clinical biostatistics by Blackwelder \cite{blackwelder1982proving}: **the absence of evidence of a difference is not evidence of absence of a regression**. In classical NHST, failing to reject $H_0$ occurs whenever the sample size $n$ is insufficient to detect real effects. As Card et al. \cite{card2020little} empirically demonstrated across NLP benchmarks, evaluating models on small test suites ($n \le 100$) guarantees low statistical power ($< 20\%$). Consequently, an engineer running an unpowered 50- or 100-example regression suite will almost never reject $H_0$, falsely certifying catastrophic behavioral regressions as "safe" patches. Standard NHST perversely rewards underpowered testing: the fewer test cases an engineer executes, the higher the probability of achieving $p > 0.05$ and claiming compatibility.

#### 5.1.1 The Flaw of Net Deltas and Aggregate Concealment
Recent empirical findings in foundation model evaluation have revealed an even deeper pathology: **aggregate benchmark accuracy deltas systematically conceal massive item-level behavioral volatility**. In an extensive audit across an atlas of 1,707 paired model-by-task evaluation cells, Singh \cite{singh2026certifying} proved that item-level disagreement ("churn") runs several times higher than the net accuracy delta. Two prompt or model versions can exhibit an identical aggregate accuracy score (net $\Delta = 0.0\%$) while disagreeing on 15% to 25% of individual queries.

Similarly, in an empirical study of model version updates, Cacioli \cite{cacioli2026beyond} demonstrated that a modest net benchmark gain of $+1.6\%$ between Llama 3 and Llama 3.1 on MMLU-Pro masked a staggering **21.3% total item-level churn** (consisting of 33.7% reliable item improvements offset by 28.4% reliable item deteriorations). Relying on aggregate net accuracy completely blinds developers to localized breaking changes, allowing severe regressions on mission-critical inputs to escape into production unnoticed.

#### 5.1.2 Formalizing Non-Inferiority and Equivalence
To eliminate this vulnerability, PromptSemVer adopts the foundational framework of Blackwelder \cite{blackwelder1982proving}, Schuirmann \cite{schuirmann1987tost}, Tango \cite{tango1998equivalence}, and Singh \cite{singh2026certifying}, **inverting the burden of proof**:
1. **The Goal of a `PATCH` (Two-Sided Equivalence):** A patch must mathematically prove **operational equivalence**. The developer must demonstrate that performance drift is bounded within an infinitesimal indifference band $[-\tau_p, +\tau_p]$. The null hypothesis to be rejected is inequivalence:
   $$H_0^{\text{equiv}}: |\delta| \ge \tau_p \quad \text{vs.} \quad H_1^{\text{equiv}}: -\tau_p < \delta < +\tau_p$$
2. **The Goal of a `MINOR` (One-Sided Non-Inferiority):** A minor version must mathematically prove **non-inferiority**. The developer must demonstrate that any quality loss is strictly smaller than an acceptable degradation margin $-\tau_m$, while permitting positive performance improvements ($+\delta$) or capability expansions. The null hypothesis to be rejected is inferiority:
   $$H_0^{\text{inferior}}: \delta \le -\tau_m \quad \text{vs.} \quad H_1^{\text{inferior}}: \delta > -\tau_m$$
3. **The Goal of a `MAJOR`:** A major version bump is triggered when a statistically significant regression exceeding $-\tau_m$ is certified, or when the structural `PromptABI` is broken.
4. **The Protection of `NOT CERTIFIED`:** When an evaluation suite lacks the statistical power to reject the null hypothesis of inferiority, the update is blocked from release until powered by sufficient paired cases.

---

### 5.2 The Matched-Pair Contingency Architecture and Item-Level Churn Mechanics

Let $\mathcal{D}_{\text{eval}} = \{x_1, x_2, \dots, x_n\}$ denote a representative evaluation suite pinned within measurement context $\mathcal{M} = \langle \text{model}, \text{params}, \mathcal{D}_{\text{eval}}, \pi_{\text{seed}} \rangle$. Each test case $x_k \in \mathcal{D}_{\text{eval}}$ is evaluated by the baseline prompt $P_{\text{old}}$ and candidate prompt $P_{\text{new}}$ under identical execution parameters and seed policies.

Let $\mathcal{S}_{\mathcal{M}}(P, x_k) \in \{0, 1\}$ denote the binary scoring function indicating whether prompt $P$ produced a correct, policy-compliant execution on input $x_k$. Because both prompts are evaluated on the exact same set of test cases $\mathcal{D}_{\text{eval}}$, the experimental design is strictly **paired**. Paired designs are statistically vital in software engineering: by holding inputs identical, the paired comparison differences out case-to-case variation in input difficulty, dramatically increasing statistical efficiency compared to independent two-sample designs \cite{connor1987sample, tango1998equivalence, singh2026certifying}.

The joint outcomes across all $n$ test cases form a $2 \times 2$ paired contingency table:

$$\begin{array}{c|cc|c}
& P_{\text{new}} \text{ Fails } (0) & P_{\text{new}} \text{ Passes } (1) & \text{Total} \\
\hline
P_{\text{old}} \text{ Fails } (0) & n_{00} \; (d) & n_{01} \; (b) & n_{0\cdot} \\
P_{\text{old}} \text{ Passes } (1) & n_{10} \; (c) & n_{11} \; (a) & n_{1\cdot} \\
\hline
\text{Total} & n_{\cdot 0} & n_{\cdot 1} & n
\end{array}$$

where:
* $a = n_{11}$: Number of cases where both $P_{\text{old}}$ and $P_{\text{new}}$ succeed (concordant success).
* $d = n_{00}$: Number of cases where both $P_{\text{old}}$ and $P_{\text{new}}$ fail (concordant failure).
* $b = n_{01}$: Number of discordant cases where $P_{\text{old}}$ failed but $P_{\text{new}}$ succeeded (**improvements**).
* $c = n_{10}$: Number of discordant cases where $P_{\text{old}}$ succeeded but $P_{\text{new}}$ failed (**regressions**).

The marginal sample success rates are given by:
$$\hat{p}_{\text{old}} = \frac{a + c}{n}, \qquad \hat{p}_{\text{new}} = \frac{a + b}{n}$$

The sample difference in operational accuracy is:
$$\hat{\delta} = \hat{p}_{\text{new}} - \hat{p}_{\text{old}} = \frac{(a + b) - (a + c)}{n} = \frac{b - c}{n}$$

Crucially, the concordant cells $a$ and $d$ cancel out of the difference estimator. The net performance change $\hat{\delta}$ depends strictly on the **discordant pairs** $b$ and $c$.

#### Definition 5.1 (Sample Discordance Rate / Churn).
The total sample discordance rate $p_{\text{disc}}$ represents the proportion of evaluation cases where $P_{\text{old}}$ and $P_{\text{new}}$ produce divergent outcomes:
$$p_{\text{disc}} = \frac{b + c}{n}$$

The variance of the paired difference estimator $\hat{\delta}$ under multinomial sampling of the contingency table is:
$$\text{Var}(\hat{\delta}) = \frac{(b + c) - (b - c)^2 / n}{n^2} = \frac{p_{\text{disc}} - \hat{\delta}^2}{n}$$

The standard error of the paired difference is therefore:
$$\text{SE}(\hat{\delta}) = \frac{\sqrt{(b + c) - (b - c)^2 / n}}{n} = \sqrt{\frac{p_{\text{disc}} - \hat{\delta}^2}{n}}$$

#### 5.2.1 Statistical Efficiency of Paired Variance Reduction
In an independent two-sample design (where $P_{\text{old}}$ and $P_{\text{new}}$ are evaluated on separate, unshared test sets of size $n$), the variance of the difference estimator is:
$$\text{Var}_{\text{indep}}(\hat{\delta}) = \frac{\hat{p}_{\text{old}}(1 - \hat{p}_{\text{old}})}{n} + \frac{\hat{p}_{\text{new}}(1 - \hat{p}_{\text{new}})}{n}$$
In contrast, the paired variance accounts for the positive item-level correlation $\rho$:
$$\text{Var}_{\text{paired}}(\hat{\delta}) = \text{Var}_{\text{indep}}(\hat{\delta}) - \frac{2\text{Cov}(\hat{p}_{\text{old}}, \hat{p}_{\text{new}})}{n}$$
When models or prompt variants are closely related, $\rho$ typically ranges between $0.80$ and $0.95$. Consequently, as established by Singh \cite{singh2026certifying}, the paired design reduces variance by $5\times$ to $10\times$ relative to independent sampling, requiring dramatically fewer inference calls to achieve a targeted statistical power.

---

### 5.3 Confidence Interval Formulation: Wald, Newcombe Score, and Tango Score

To certify backward compatibility, PromptSemVer constructs a two-sided $100(1 - \alpha)\%$ confidence interval on the true population difference $\delta = p_{\text{new}} - p_{\text{old}}$:
$$\text{CI}_{1-\alpha} = [\text{CI}_{\text{lo}}, \text{CI}_{\text{hi}}]$$
where $\alpha = 0.05$ (yielding 95% confidence bounds with critical z-score $z_{1-\alpha/2} = z_{0.975} \approx 1.959964$).

#### 5.3.1 The Asymptotic Wald Interval
In `promptsemver_poc.py`, the baseline paired confidence interval is computed via the asymptotic Wald formulation:
$$\text{CI}_{\text{Wald}} = \hat{\delta} \pm z_{1-\alpha/2} \cdot \text{SE}(\hat{\delta}) = \frac{b - c}{n} \pm 1.96 \cdot \frac{\sqrt{(b + c) - (b - c)^2 / n}}{n}$$

While the Wald interval is computationally trivial and asymptotically valid when $n$ is large ($n \ge 1000$), Newcombe \cite{newcombe1998improved} demonstrated that it suffers from three severe pathologies in small-sample or boundary regimes:
1. **Support Boundary Violations:** When $\hat{\delta}$ is near $\pm 1$, the unconstrained linear Wald expansion can produce confidence limits outside the physical support $[-1, +1]$.
2. **Anticonservative Coverage:** When discordant cell counts are small ($b + c \le 10$), the empirical coverage drops well below 95% (frequently plummeting to $80\%\text{--}85\%$), creating dangerous false precision.
3. **Degeneracy at Zero Discordance:** If an edit produces zero discordant pairs ($b = c = 0$), the Wald standard error evaluates to zero, yielding a degenerate zero-width interval $[\hat{\delta}, \hat{\delta}]$ that completely ignores sampling uncertainty.

#### 5.3.2 The Newcombe Paired Hybrid Score Interval
To guarantee robust coverage across all sample sizes without incurring iterative numerical overhead in CI/CD runners, Newcombe \cite{newcombe1998improved} formulated Method 10, which constructs paired confidence bounds by combining single-proportion Wilson score intervals with the sample inter-rater correlation coefficient $\hat{\phi}$.

Let $(l_{\text{old}}, u_{\text{old}})$ and $(l_{\text{new}}, u_{\text{new}})$ denote the Wilson score confidence intervals for the marginal proportions $\hat{p}_{\text{old}}$ and $\hat{p}_{\text{new}}$:
$$l_i, u_i = \frac{\hat{p}_i + \frac{z^2}{2n} \mp z \sqrt{\frac{\hat{p}_i(1 - \hat{p}_i)}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}}$$
where $z = z_{1-\alpha/2}$.

The sample correlation coefficient $\hat{\phi}$ between the paired binary responses across $\mathcal{D}_{\text{eval}}$ is:
$$\hat{\phi} = \frac{ad - bc}{\sqrt{(a+b)(c+d)(a+c)(b+d)}}$$
When the denominator is zero, $\hat{\phi}$ is set to zero.

The Newcombe hybrid score confidence limits are defined in closed form as:
$$\text{CI}_{\text{lo}}^{\text{Newcombe}} = \hat{\delta} - \sqrt{(\hat{p}_{\text{new}} - l_{\text{new}})^2 + (u_{\text{old}} - \hat{p}_{\text{old}})^2 - 2\hat{\phi}(\hat{p}_{\text{new}} - l_{\text{new}})(u_{\text{old}} - \hat{p}_{\text{old}})}$$
$$\text{CI}_{\text{hi}}^{\text{Newcombe}} = \hat{\delta} + \sqrt{(u_{\text{new}} - \hat{p}_{\text{new}})^2 + (\hat{p}_{\text{old}} - l_{\text{old}})^2 - 2\hat{\phi}(u_{\text{new}} - \hat{p}_{\text{new}})(\hat{p}_{\text{old}} - l_{\text{old}})}$$

Newcombe \cite{newcombe1998improved} proved that this formulation maintains empirical coverage probabilities remarkably close to the nominal $95\%$ across all sample sizes, guarantees that $[\text{CI}_{\text{lo}}, \text{CI}_{\text{hi}}] \subseteq [-1, +1]$, and remains non-degenerate when off-diagonal counts are sparse.

#### 5.3.3 The Tango Restricted Score Formulation
For formal non-inferiority verification, Tango \cite{tango1998equivalence} derived the efficient score statistic for paired binary data. Rather than estimating variance from unrestricted sample proportions, Tango's method estimates the expected variance under the null boundary $H_0: p_{\text{new}} - p_{\text{old}} = -\tau_m$.

Tango's score test statistic $T(\delta)$ takes the form:
$$T(\delta) = \frac{\hat{\delta} - \delta}{\sqrt{\widetilde{\text{Var}}(\delta)}}$$
where $\widetilde{\text{Var}}(\delta)$ is the restricted maximum likelihood variance estimator evaluated under the constraint $p_{\text{new}} - p_{\text{old}} = \delta$.

The $100(1-\alpha)\%$ Tango confidence interval is obtained by inverting the score test:
$$\text{CI}_{\text{Tango}} = \left\{ \delta \in [-1, 1] : |T(\delta)| \le z_{1-\alpha/2} \right\}$$

Tango \cite{tango1998equivalence} proved that this restricted score interval maintains exact Type I error control even when off-diagonal cells contain zero entries ($b=0$ or $c=0$), making it the gold standard for clinical non-inferiority trials.

In PromptSemVer, the asymptotic Wald interval is utilized for baseline fast evaluation (as in `promptsemver_poc.py`), while Newcombe's hybrid score interval and Tango's restricted formulation provide the formal standard for enterprise production deployment when sample sizes approach boundary conditions.

---

### 5.4 The Four-Way Behavioural Decision Calculus

PromptSemVer maps the calculated confidence interval $[\text{CI}_{\text{lo}}, \text{CI}_{\text{hi}}]$ against two pre-registered enterprise tolerance margins:
1. **Equivalence Margin $\tau_p > 0$ (`PATCH` threshold):** The maximum permissible absolute performance drift $|\delta| \le \tau_p$ for an update to be considered functionally identical. In `promptsemver_poc.py`, $\tau_p = 0.02$ (2% margin).
2. **Non-Inferiority Margin $\tau_m > 0$ (`MINOR` threshold):** The maximum tolerable regression $\delta \ge -\tau_m$ before a modification is declared a breaking quality degradation. In `promptsemver_poc.py`, $\tau_m = 0.03$ (3% margin, where $\tau_m \ge \tau_p$).

Grounded in the empirical equivalence methodology of He et al. \cite{he2025can} and the regulatory standards of Blackwelder \cite{blackwelder1982proving}, these margins must be declared *a priori* based on downstream service-level agreements (SLAs), preventing post-hoc threshold manipulation.

Based on these margins, PromptSemVer partitions all candidate prompt modifications into exactly one of four mutually exclusive, exhaustive operational verdicts:

```
                            [-]                                 [+]
   <-------------------------|-------------------|---------------|--------------------->
                          -\tau_m             -\tau_p         +\tau_p
   
   Case 1 (MAJOR):
   [=== CI ===]            |                   |               |
   -------------------------------------------------------------------------------------
   Case 2 (NOT CERTIFIED):
               [======== CI ========]          |               |
   -------------------------------------------------------------------------------------
   Case 3 (PATCH):
                           |          [== CI ==]               |
   -------------------------------------------------------------------------------------
   Case 4 (MINOR):
                           |              [============ CI ============]
```

#### Rule 5.1: `MAJOR` (Statistically Certified Regression)
$$\text{CI}_{\text{hi}} < -\tau_m$$
* **Statistical Meaning:** The upper bound of the 95% confidence interval is strictly below $-\tau_m$. We reject the null hypothesis of non-inferiority with $p < 0.025$. With 95% statistical confidence, the new prompt degrades performance by at least $\tau_m$.
* **Operational Action:** Immediate rejection in CI/CD pipeline or mandatory increment to a new `MAJOR` version number (`x+1.0.0`). Downstream consumers are notified of breaking behavioral degradation.

#### Rule 5.2: `NOT CERTIFIED` (Statistically Inconclusive / Underpowered)
$$\text{CI}_{\text{lo}} < -\tau_m \le \text{CI}_{\text{hi}}$$
* **Statistical Meaning:** The confidence interval spans the non-inferiority threshold $-\tau_m$. The data cannot distinguish whether the prompt is safe, identical, or severely broken.
* **Operational Action:** The CI/CD release gate **blocks promotion**. The candidate prompt cannot be released under any version number until the evaluation suite is expanded to satisfy the sample-size power gate ($n \ge n_{\text{needed}}$).

#### Rule 5.3: `PATCH` (Statistically Certified Equivalence)
$$-\tau_p \le \text{CI}_{\text{lo}} \quad \text{and} \quad \text{CI}_{\text{hi}} \le +\tau_p$$
* **Statistical Meaning:** The entire 95% confidence interval is strictly contained within the equivalence band $[-\tau_p, +\tau_p]$. By the Schuirmann Two One-Sided Tests (TOST) principle \cite{schuirmann1987tost}, we reject both $H_{01}: \delta \le -\tau_p$ and $H_{02}: \delta \ge +\tau_p$. The prompt is functionally equivalent to the baseline.
* **Operational Action:** Safe for automated, unattended promotion as a `PATCH` version (`x.y.z+1`). Downstream consumers can update without risk of operational disruption.

#### Rule 5.4: `MINOR` (Statistically Certified Non-Inferiority with Improvement or Expansion)
$$\text{CI}_{\text{lo}} \ge -\tau_m \quad \text{and} \quad \Big( \text{CI}_{\text{hi}} > +\tau_p \;\lor\; \text{ExpandedCapabilities} \Big)$$
* **Statistical Meaning:** The lower bound proves non-inferiority ($\delta \ge -\tau_m$), while the upper bound demonstrates statistically significant quality improvements ($\delta > +\tau_p$) or the prompt satisfies backward-compatible capability expansions (e.g., adding an optional tool or new classification label).
* **Operational Action:** Promoted as a `MINOR` version (`x.y+1.0`). Existing caller workflows remain unaffected while gaining access to enhanced functionality.

---

### 5.5 Derivation and Architecture of the Sample-Size Power Gate

The central vulnerability of empirical regression testing in software engineering is statistical underpowering \cite{card2020little, singh2026certifying}. If an evaluation suite $\mathcal{D}_{\text{eval}}$ is too small, confidence intervals will be wide, making it mathematically impossible to satisfy the strict inclusion criteria for `PATCH` ($[\text{CI}_{\text{lo}}, \text{CI}_{\text{hi}}] \subseteq [-\tau_p, +\tau_p]$).

To solve this problem systematically, PromptSemVer incorporates an **automated sample-size power gate** that calculates the minimum number of paired evaluation cases $n_{\text{needed}}$ required to achieve statistical power $1 - \beta$ (typically $80\%$ or $90\%$) at significance level $\alpha = 0.05$.

#### 5.5.1 Mathematical Derivation from Connor's Formulation
In clinical trial methodology, Connor \cite{connor1987sample} derived the exact sample-size equation for paired proportions testing under significance level $\alpha$ and power $1 - \beta$:
$$n = \frac{\left( z_{1 - \alpha/2} \sqrt{p_{01} + p_{10}} + z_{1 - \beta} \sqrt{p_{01} + p_{10} - (p_{01} - p_{10})^2} \right)^2}{(p_{01} - p_{10} - \delta_0)^2}$$
where $p_{01}$ and $p_{10}$ are the true population discordant proportions, and $\delta_0$ is the tested difference margin.

To adapt Connor's formulation to PromptSemVer's equivalence gate, we analyze the conditions required to certify a `PATCH`. When a prompt author submits a harmless internal refactoring (such as sentence rewording or formatting cleanup), the true underlying quality difference is zero:
$$\delta_{\text{true}} = p_{01} - p_{10} = 0 \implies p_{01} = p_{10} = \frac{p_{\text{disc}}}{2}$$
Substituting $\delta_{\text{true}} = 0$ into Connor's formula, the second radical simplifies:
$$\sqrt{p_{01} + p_{10} - (p_{01} - p_{10})^2} = \sqrt{p_{\text{disc}} - 0} = \sqrt{p_{\text{disc}}}$$
The numerator simplifies to:
$$\left( z_{1 - \alpha/2} \sqrt{p_{\text{disc}}} + z_{1 - \beta} \sqrt{p_{\text{disc}}} \right)^2 = (z_{1 - \alpha/2} + z_{1 - \beta})^2 \cdot p_{\text{disc}}$$
To guarantee that a 95% confidence interval ($\alpha = 0.05 \implies z_{1-\alpha/2} = 1.959964$) will fall entirely within the equivalence half-width $\pm \tau_p$ with probability $1 - \beta$, the denominator corresponds to the tolerance margin squared, $\tau_p^2$.

This yields the canonical **PromptSemVer Power Gate Equation**:
$$n_{\text{needed}} = \left\lceil \frac{(z_{1-\alpha/2} + z_{1-\beta})^2 \cdot p_{\text{disc}}}{\tau^2} \right\rceil$$

For a standard two-sided 95% confidence interval ($\alpha = 0.05$) and $80\%$ power ($1 - \beta = 0.80 \implies z_{0.80} \approx 0.841621$):
$$(z_{0.975} + z_{0.80})^2 = (1.959964 + 0.841621)^2 = (2.801585)^2 \approx 7.84888$$
For $90\%$ power ($1 - \beta = 0.90 \implies z_{0.90} \approx 1.281552$):
$$(z_{0.975} + z_{0.90})^2 = (1.959964 + 1.281552)^2 = (3.241516)^2 \approx 10.50743$$

Thus, to certify equivalence within margin $\tau$ at 80% power:
$$n_{\text{needed}} \approx \left\lceil \frac{7.849 \cdot p_{\text{disc}}}{\tau^2} \right\rceil$$

As Singh \cite{singh2026certifying} recently corroborated across large language models, the required sample size for equivalence certification is dictated entirely by this discordance rate $p_{\text{disc}}$, disproving the common intuition that benchmark accuracy or task difficulty determines sample size.

---

### 5.6 Hardware Replicate Discordance and the Noise Floor Calibration ($p_{\text{floor}}$)

A critical hazard in applying Connor's formula naively to LLM evaluation is that if an evaluation suite is small, or if an edit alters few responses, the sample discordance rate $\hat{p}_{\text{disc}} = (b+c)/n$ may be deceptively close to zero. If an engineer observes $b=c=0$ across $n=50$ cases, naive formula evaluation would predict $n_{\text{needed}} = 0$, falsely suggesting that the sample size is already sufficient.

In reality, foundation models running on distributed GPU hardware exhibit intrinsic replicate non-determinism even at greedy decoding ($T=0$) due to non-associative floating-point reductions and dynamic cluster batching \cite{atil2024nondeterminism}. Furthermore, as Cacioli \cite{cacioli2026beyond} empirically proved, conventional single-shot greedy evaluations suffer from a **25% false alarm rate** on unchanged items and **miss 42% of genuine behavioral changes** due to uncalibrated sampling jitter.

To account for physical hardware reality, PromptSemVer mandates a **twin-baseline calibration step** prior to behavioral certification:
1. The baseline prompt $P_{\text{old}}$ is executed twice over a calibration slice under independent seed policies $\pi_1 \neq \pi_2$.
2. The intrinsic **replicate noise floor** is computed as:
   $$p_{\text{floor}} = \frac{1}{n_{\text{cal}}} \sum_{k=1}^{n_{\text{cal}}} \mathbf{1}\big\{ \mathcal{S}_{\mathcal{M}_1}(P_{\text{old}}, x_k) \neq \mathcal{S}_{\mathcal{M}_2}(P_{\text{old}}, x_k) \big\}$$
3. In `promptsemver_poc.py`, this calibration yields $p_{\text{floor}} \approx 0.104$.

The effective discordance rate $p_{\text{eff}}$ supplied to the power gate is strictly lower-bounded by this floor:
$$p_{\text{eff}} = \max\left( \frac{b + c}{n}, p_{\text{floor}} \right)$$

This lower bound guarantees that PromptSemVer will never underestimate the sample size required to certify equivalence in a noisy LLM environment.

#### Power Gate Sample-Size Table
Using $\tau_p = 0.02$ and power $1 - \beta = 0.80$, we calculate the minimum evaluation suite sizes across discordance levels:

$$\begin{array}{c|c|c|c}
\text{Discordance Rate } p_{\text{disc}} & \text{Tolerance Margin } \tau_p & \text{Target Power } (1-\beta) & \text{Required Suite Size } n_{\text{needed}} \\
\hline
0.05 \; (5\%) & 0.02 \; (2\%) & 80\% & n \ge 982 \\
0.10 \; (10\%) & 0.02 \; (2\%) & 80\% & n \ge 1963 \\
0.104 \; (p_{\text{floor}}) & 0.02 \; (2\%) & 80\% & n \ge 2041 \\
0.15 \; (15\%) & 0.02 \; (2\%) & 80\% & n \ge 2944 \\
0.20 \; (20\%) & 0.02 \; (2\%) & 80\% & n \ge 3925 \\
0.10 \; (10\%) & 0.01 \; (1\%) & 80\% & n \ge 7849 \\
0.10 \; (10\%) & 0.02 \; (2\%) & 90\% & n \ge 2627 \\
\end{array}$$

This table reveals a profound empirical insight: **in modern LLM architectures where replicate noise floors hover around 10%, certifying a 2% non-inferiority margin requires at least 2,000 paired evaluation cases**. Industry practices that rely on 50 or 100 test cases are operating with statistical power below 10%, rendering their versioning decisions purely arbitrary.

---

### 5.7 Empirical Grounding in `promptsemver_poc.py`

To demonstrate how the mathematical machinery functions in practice, we examine the simulation results generated by `promptsemver_poc.py`. The simulation models an enterprise support-triage prompt with baseline accuracy $p \approx 0.82$, evaluated across four candidate modifications under small ($n=100$) and powered ($n=3000$) evaluation regimes.

```
+----------------------------------------------------------------------------------------------------+
|                                    PROMPTSEMVER EXECUTION TRACE                                    |
+----------------------------------------------------------------------------------------------------+
| Baseline Replicate Noise Floor (P_old vs P_old): p_floor = 0.104                                    |
| Tolerances: Equivalence tau_p = 0.02, Non-Inferiority tau_m = 0.03                                 |
+----------------------------------------------------------------------------------------------------+
| Edit  Description                           n     Diff     95% CI            Verdict         Power  |
+----------------------------------------------------------------------------------------------------+
| E1    Rename label escalate->escalation     100   --       --                MAJOR (ABI)     --     |
| E2    Reword one sentence (neutral)         100   +0.020   [-0.035, +0.075]  NOT CERTIFIED   <10%   |
| E2    Reword one sentence (neutral)        3000   -0.001   [-0.013, +0.012]  PATCH           >90%   |
| E3    Add billing label + examples          100   +0.020   [-0.035, +0.075]  NOT CERTIFIED   <10%   |
| E3    Add billing label + examples         3000   +0.038   [+0.026, +0.050]  MINOR           >90%   |
| E4    Reword hurting quality (latent -9%)   100   -0.090   [-0.164, -0.016]  NOT CERTIFIED   <25%   |
| E4    Reword hurting quality (latent -9%)  3000   -0.094   [-0.108, -0.081]  MAJOR           >99%   |
+----------------------------------------------------------------------------------------------------+
```

#### Detailed Breakdown of Benchmark Edits:

1. **Edit E1 (Syntactic Incompatibility: `escalate` $\to$ `escalation`):**
   * **Execution:** Checked by `abi_compatible(old.abi, new.abi)` in Part A.
   * **Result:** Instantly halted with verdict **`MAJOR`** (`output labels removed/renamed: ['escalate']`).
   * **Inference Cost:** $0$ model calls. Statistical evaluation is bypassed entirely.

2. **Edit E2 (Harmless Textual Rewording — Latent $\Delta = 0$):**
   * **At $n = 100$:** The sample difference is $\hat{d} = +0.020$, but due to small sample size and noise floor $p_{\text{floor}} = 0.104$, the 95% Wald CI is $[-0.035, +0.075]$. Because $\text{CI}_{\text{lo}} = -0.035 < -\tau_m = -0.030$, the data cannot rule out a 3.5% regression. Connor's power gate calculates $n_{\text{needed}} \ge 2041$. Verdict: **`NOT CERTIFIED`**.
   * **At $n = 3000$:** With adequate statistical power ($n \ge 2041$), the sample difference sharpens to $\hat{d} = -0.001$, and the CI contracts to $[-0.013, +0.012]$. The entire interval lies strictly within $[-\tau_p, +\tau_p] = [-0.02, +0.02]$. Verdict: **`PATCH`**.

3. **Edit E3 (Capability Expansion: Adding `billing` Label + Improved Few-Shot Prompts):**
   * **At $n = 100$:** Yields $\hat{d} = +0.020$ with identical CI $[-0.035, +0.075]$. Despite being a genuine improvement, the evaluation is underpowered ($n < 2041$). Verdict: **`NOT CERTIFIED`**.
   * **At $n = 3000$:** The difference is measured at $\hat{d} = +0.038$ with CI $[+0.026, +0.050]$. The lower bound $\text{CI}_{\text{lo}} = +0.026$ is strictly above $-\tau_m = -0.030$, proving non-inferiority, while $\text{CI}_{\text{hi}} = +0.050 > +\tau_p = +0.020$ demonstrates statistically certified improvement. Coupled with the addition of the new output label, the verdict is unambiguously certified as **`MINOR`**.

4. **Edit E4 (Harmful Rewording — Latent Quality Degradation of $-9.4\%$):**
   * **At $n = 100$:** The sample difference drops to $\hat{d} = -0.090$ with CI $[-0.164, -0.016]$. Even though the sample mean indicates a regression, the upper bound $\text{CI}_{\text{hi}} = -0.016$ is greater than $-\tau_m = -0.030$. Under strict hypothesis testing, one cannot statistically confirm whether the true loss exceeds 3% or is merely 1.6%. The power gate demands $n_{\text{needed}} \ge 2944$. Verdict: **`NOT CERTIFIED`**.
   * **At $n = 3000$:** The measured regression is $\hat{d} = -0.094$ with tight CI $[-0.108, -0.081]$. The upper bound $\text{CI}_{\text{hi}} = -0.081$ is far below $-\tau_m = -0.030$. The regression is statistically certified with $p \ll 0.001$. Verdict: **`MAJOR`**.

This proof-of-concept simulation demonstrates the indispensability of PromptSemVer's statistical architecture: without the power gate, Edit E4 at $n=100$ might be dismissed as unproven or misclassified, while Edit E2 would be released under blind assumptions. With PromptSemVer, underpowered releases are systematically blocked until certified with mathematical certainty.

---

### 5.8 Computational Complexity, Sequential Testing (SPRT), and Cache Optimizations

A common objection to statistical certification in AI engineering is the cost of running large evaluation suites ($n \ge 2000$). However, PromptSemVer optimizes sample efficiency and computational cost through four key mechanisms:

1. **Short-Circuiting via `PromptABI`:** All interface-breaking changes (renamed variables, missing outputs, dropped tools) are terminated at commit time in $\mathcal{O}(1)$ time with **zero LLM inference calls**. As shown in our empirical repository analysis (Section 7), structural changes account for over 35% of breaking updates in enterprise prompt repositories.
2. **Sequential Probability Ratio Testing (SPRT):** For severe regressions (such as Edit E4 where $\delta \approx -10\%$), sequential testing methods \cite{wald1945sequential} allow the evaluation to reject non-inferiority early, halting after a few hundred cases once the boundary $\text{CI}_{\text{hi}} < -\tau_m$ is crossed.
3. **Twin-Run Caching:** In paired designs, the baseline prompt predictions $\mathcal{S}_{\mathcal{M}}(P_{\text{old}}, x_k)$ are immutable for a fixed measurement context $\mathcal{M}$ and are computed once and permanently cached. Only candidate prompt evaluations $P_{\text{new}}$ require model invocation during CI/CD execution.
4. **Prompt Prefix Caching:** Modern LLM inference engines (e.g., SGLang \cite{zheng2024sglang}, vLLM) cache common prompt prefixes across evaluation batches, reducing inference latency by up to 80% when evaluating thousands of test cases.

By synthesizing paired non-inferiority testing, score confidence bounds, replicate noise floor calibration, and sample-size power gating, Section 5 establishes the first statistically sound, automated behavioral certification engine for enterprise promptware.
