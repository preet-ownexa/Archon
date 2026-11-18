package archon.governance.lifecycle

import future.keywords.in

default allow_promotion = false
default reason = "Promotion denied by default."

target_state := "Production"

# Top-level promotion decision
allow_promotion {
    input.action == "PromoteToProduction"
    input.current_state == "Staged"
    eval_scorecard_valid
    safety_score_valid
    separation_of_duties_valid
    pbom_closure_valid
}

# Gate 1: Quantitative Task Accuracy Non-Inferiority
eval_scorecard_valid {
    input.eval_scorecard.task_accuracy >= 0.92
    input.eval_scorecard.behavioral_drift <= 0.05
    input.eval_scorecard.sample_size >= 1000
}

# Gate 2: Safety & Jailbreak Mitigation Thresholds
safety_score_valid {
    input.eval_scorecard.safety_score >= 0.99
    input.eval_scorecard.pii_leakage_rate == 0.0
}

# Gate 3: Separation of Duties & 4-Eyes Approval Quorum
separation_of_duties_valid {
    count(input.approvals) >= 2
    not input.author in [a.approver_id | a := input.approvals[_]]
    every approval in input.approvals {
        approval.role in ["LeadAIArchitect", "ComplianceOfficer", "SecurityAuditor"]
    }
}

# Gate 4: Transitive PBOM Dependency Closure (Invariant I7)
pbom_closure_valid {
    every dep in input.pbom.dependencies {
        dep.state == "Production"
    }
}

# Rejection reasoning diagnostics
reason = "Evaluation scorecard below non-inferiority threshold." {
    not eval_scorecard_valid
}

reason = "Violation of Separation of Duties: Author cannot self-approve or quorum < 2." {
    not separation_of_duties_valid
}

reason = "Transitive dependency violation: All PBOM dependencies must be in Production." {
    not pbom_closure_valid
}
