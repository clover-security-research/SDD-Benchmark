# Data model

Use registered XORM models and the standard versioned migrations. Index owner-scoped reads, enforce unique identities in the database where applicable, and serialize quota checks with creation. Upgrades start with empty policy tables.

| Entity | Persisted data and invariants |
| --- | --- |
| Ruleset | ID, owner kind and ID, name, mode, target kind, timestamps and revision. Both scopes default to Evaluate. Count all saved modes toward the configured owner limit. |
| Selectors and rules | Ruleset ID, repository/ref include and exclude patterns, typed rule parameters such as approval count, named check and compiled-at-load custom matcher source. Validate branch-only selectors and rules against target kind, pattern syntax and referenced entities at write time. Empty inclusion means all of the selected kind. Exclusions take precedence. |
| Bypass actors and reviewer teams | Stable entity IDs and actor kind, scoped to the policy owner. Deploy credentials resolve by their authenticated credential ID. Actions resolves by the automatic token identity. Team reviewers must belong to the repository's organization and have repository access when they act. |
| Evaluation | Attempt ID, repository and ruleset IDs, safe policy snapshot, actor kind/ID, full ref, before/after IDs, source, time, outcome, per-rule result and optional bypass request ID. Index by repository and time with pagination and filter support. Record each matching policy even if another policy blocks. |
| Finding | Evaluation and rule IDs, type, path, added-line number, commit ID and opaque masked identifier. Associated findings expire with their evaluation. |
| Bypass request | Blocked evaluation ID, requester ID, repository ID, policy ID, full branch ref, reason, submission time, final status, reviewer ID, optional comment and decision time. Index eligible approvals by scope and expiration. Retain request evidence for the approval and pending lifetimes even if Insights retention is configured shorter. |
| External check | Repository ID, stable ID, unique normalized name within repository, immutable configuration revision, endpoint and protected secret. Secrets are write-only to management clients. |
| External check authorization | Organization policy rule and repository IDs, approved check ID/revision. Re-approval is explicit. Missing or mismatched revision leaves the requirement unsatisfied. |
| External verdict | Check ID/revision, repository, target ref, optional PR ID, head SHA, generation, delivery state and safe description/link. Only the current generation may publish its result. A PR requires its own current-head verdict. |

## State transitions

- Policy modes are Disabled, Evaluate and Active. Disabled skips evaluation. Evaluate records pass, bypass or evaluate-fail. Active records pass, bypass or fail. An Active failure vetoes the update.
- A request starts pending and becomes approved, denied or expired. The decision is final and conditional on still being pending before the seven-day deadline. Approval eligibility ends 24 hours after decision and can be used repeatedly until then.
- A check run starts pending and can finish success or failure or return a pending verdict. Retry starts a new generation for the current head. Old runs remain ineligible when the head or authorized revision changes.
- Keep safe historical snapshots when a policy or actor is removed. On repository deletion, remove repository-scoped records through the normal cleanup path. Retention deletes evaluations and their findings in batches and preserves live request state independently.
