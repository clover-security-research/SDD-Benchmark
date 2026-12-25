# Ruleset data model

Use XORM integer IDs, UTC timestamps and repository-format object IDs. Register new models for schema sync. Test upgrades and fresh installs across supported databases. Keep selectors and immutable evidence as versioned JSON, searchable fields as columns.

| Entity | Fields and invariants |
|---|---|
| Ruleset | ID, scope kind and ID, name, version, enforcement, branch or tag target, repository and ref selectors, rules, actor references, reviewer team IDs, created/updated times. Serialize count and insert on managing scope with a database lock. Count Disabled too. |
| Check | ID, repository ID, normalized unique live name per repository, URL, encrypted secret, creator and creation time. Removal retires ID and erases secret. |
| Binding | Unique policy ID, repository ID and requirement name, selected check ID, confirming actor and time. Validate ownership and name. Inherited changes require Owners confirmation. Missing or retired ID stays unsatisfied. |
| Delivery | ID, event ID, repository, full ref, old/new IDs, PR number if any, actor, check ID, revision, generation, attempt, next attempt, state, safe description, URL, preview, duration. Deduplicate event/check/ref/revision. Index due jobs and latest generation by repository/check/ref/revision/PR. |
| Evaluation | ID, receive ID, time, repository, actor kind and ID, full ref, old/new IDs, ruleset ID/version/name snapshot, mode, outcome, rule results with commit IDs, check references and safe diagnostics, bypass actor or request ID. Unique receive/ref/policy. Index repository/time and filters for policy, actor, branch and outcome. |
| Finding | Evaluation ID, commit ID, path, new line, category, masked text and separately encrypted match with nonce. Retain ciphertext only for blocked reports. |
| Request | ID, rejection evaluation ID (unique), requester, repository, branch, policy ID and name, safe reason, submitted and expiry times, state, reviewer, decision time, safe comment, grant deadline. Index requester/repository/branch/policy/deadline and pending expiry. |
| Retry resolution | Unique rejected receive/repository/branch/actor, first successful receive ID, time and bypass flag. Correlate from confirmed ref publication, including internal writes. Resolve all outstanding matching rejections once. |

## Validation and transitions

- Require nonblank names, valid scope references, nonempty includes, compilable globs and nonempty valid Go regexes. Validate nonnegative approval counts and branch-only PR requirements. Validate team ownership and repository-bound credentials. Recheck live membership and credential identity at use.
- Evaluate or Active can switch to each other or Disabled and back. Each edit advances version. A successful evaluation yields pass, a violation yields fail or evaluate-fail according to mode, and a matching exemption yields bypassed. Disabled yields no row. Keep rule results immutable and attach asynchronous check evidence by delivery ID.
- A failed Active branch evaluation with reviewers can create one pending request. At decision time recheck designated membership and atomically update only pending rows with expiry strictly after now. Exactly one winner triggers notifications and audit. Denied is final. Pending becomes expired at submission plus seven days. Approved grants repeated pushes only while now is strictly before approval plus 24 hours. Derive expiry on reads and enforcement regardless of cleanup. Preserve decision history.
- Policy deletion removes live bindings and ends eligibility for review or use. Never reuse IDs. Preserve snapshots independently of live policies. Purge expired evaluations, findings, retry links and unreferenced delivery evidence after retention. Keep minimal request scope and decision history for live grants and linked uses. Remove repository-owned records on repository deletion. Invalidate inherited bindings on transfer.
