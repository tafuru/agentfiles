# Decide from evidence

## Assess findings

Combine the location, trigger, expected and actual behavior, impact, evidence and smallest correction or check in concise prose. Cite the binding rule for violations. Separate pre-existing issues and preferences from regressions. Merge duplicates by root cause while retaining role attribution.

Choose each dimension independently.

- **Severity** — Critical for severe irreversible, privacy or financial harm, High for core failure, Medium for limited breakage or concrete maintenance or performance costs, Low for minor impact, Suggestion for improvements.
- **Confidence** — Confirmed by reproduction or a decisive path, High for strong evidence, Medium for a plausible case needing a check, Low for speculation to investigate privately.
- **Action** — Must Fix for established required corrections, Must Verify for material uncertainty, Should Fix for worthwhile nonblocking corrections, Optional for discretionary improvements, No Action for disproven or already resolved concerns.

A credible but uncertain loss can be Critical, Medium confidence and Must Verify. A confirmed typo may be Low and Optional.

## Reconcile disagreements

Identify what differs. Reproduce disputed facts or inspect a decisive path. Resolve specification and convention questions from agreed sources. Compare alternatives against constraints and assess impact using reachability, exposure and measurements. Check contrary evidence even when reviewers agree. Use focused read-only checks. For a consequential technical dispute still unresolved, seek a fresh neutral opinion if useful, withholding earlier votes. Never count votes or retry for a favorable verdict.

Record a short disposition and rationale for disputed items. Use Accepted, Rejected, Already Addressed, Deferred, Needs Investigation or Needs Decision. Preserve material dissent and explain rejected claims. Only defer work that can safely remain outside the required scope. Ask the user for consequential unresolved product choices, priorities, risk acceptance or unapproved costs. Resolve routine technical questions from evidence.

## Close the review

Report the patch verdict for the fixed revision separately from individual findings, fixture outcomes, check results and the documentation gate.

- **Blocked** when a required correction remains, including a blocked documentation gate. List any additional verification gaps.
- **Unverified** when a required review, decision or material evidence is missing and no blocker is established.
- **Pass** only after reconciling coverage, confirming all required reviews and current evidence including documentation, and resolving every Must Fix and Must Verify. State residual risks. Optional improvements can remain.

Both Blocked and Unverified hold delivery. An Unverified result caused solely by missing [PR-only evidence](../../github-workflow/references/pull-request-management.md#collect-pr-only-evidence-on-a-draft) can permit the limited publication described there. Preserve all independent GitHub checks and authorization requirements.

## Recheck by impact

After a fix, freeze the updated target. Verify the original failure and adjacent regressions with fresh affected checks. Repeat both core roles in fresh contexts for every changed nonempty patch, even documentation. Reassess specialist triggers and repeat affected specialist reviews, including when only a caller or dependency changed. Revisit requirements or design for material departures.

Focus renewed scrutiny on affected paths. Apply the [verification handoff](../../implementation/references/verification.md#pass-evidence-between-skills) to earlier observations. Confirm unchanged assumptions and behavior with no new relevant risk. Preserve failures, scope and the original revision. A prior verdict never certifies a new patch. Resume interrupted work only after checking the target again.

Count correction rounds after initial review. Reassess progress after **one** for Minimal, **two** for Standard and **three** for Comprehensive. These are checkpoints independent of reasoning effort. Continue productive checks without automatic escalation or waiver. Diagnose repeated failures, revisit assumptions or propose splitting unrelated work. Avoid cycles for optional polish. Keep delivery on hold while required work remains.
