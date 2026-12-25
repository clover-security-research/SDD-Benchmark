# Phase 1 data model

Use registered XORM beans, int64 identities, UTC timeutil timestamps and Git object-format-aware revision strings. Store query keys as columns and bounded structured snapshots as typed JSON text across supported databases. Validate ownership on every relationship.

| Entity | Fields and invariants |
| --- | --- |
| Ruleset | ID, scope kind and owner ID, revision, nonblank name, mode, repository includes/excludes for orgs, separate branch/tag includes/excludes, rules, bypass selectors, reviewer team IDs, created/updated. Index scope and owner. Serialize count and insert against the owning org or repository row. Count all modes. |
| Rules | Independent create/delete/force flags, PR requirement and nonnegative minimum approvals, required status names and external slots, verified signatures, enabled built-ins and named custom regexes. Compile patterns on save. PR and merge checks apply only to branches. |
| Selector | Kind and stable subject ID, repository ID for keys and tokens. Admin and Actions are dynamic. Team bypass belongs to owning org. Reviewer teams must belong to the owning organization with repository access at use. Personal repositories have no team review. |
| Service | ID, repository ID, unique live name per repository, validated HTTP(S) URL, encrypted shared secret, creation and retirement times. Removal erases secret and invalidates bindings. Replacement gets a fresh ID. |
| Binding | Unique policy, slot and repository tuple pointing at one live service ID in that repository. Owner edits advance policy revision. Missing or retired authority remains unsatisfied. |
| Evaluation | ID, attempt ID, time, repository, actor and credential kind/ID, full ref, before/after, policy ID/revision/name/mode, outcome, rule results, signer IDs, declared identities, offending SHAs, status evidence, matched selector or request number. Index repository/time/ID and repository with actor, policy, outcome or ref plus time. Snapshot safe display values independently of mutable records. |
| Finding | Evaluation ID, SHA, path, new line number, pattern type and fixed mask, or skipped path and reason. No source text, capture groups or raw match. |
| Request | Repository-local unique number, evaluation ID, sanitized evidence snapshot, policy ID, repository, branch, requester, reason, created, status, reviewer, comment, decided and grant deadline. Index status/deadline and policy/repository/requester/branch. One request per rejected evaluation. |
| Delivery and verdict | Unique event, service, repository, ref, optional PR ID, head, binding generation, sequence, attempts, next run, state, sanitized description, target, preview, latency. Index due work and current binding/PR/head. Link policy evaluations to delivery results. |
| Resolution | Per repository, actor and branch track open block group, first block time and next accepted attempt with bypass flag. Serialize transitions and deduplicate receive IDs. Keep aggregate counters after evidence expiry. |

## Transitions

- Create in Evaluate unless explicitly set. Owners may switch between disabled, evaluate and active or delete. Recheck selectors and targets live. Deletion ends grants and bindings, leaving historical evidence. Repository deletion removes dependent private data. Transfer invalidates old organization authority and foreign team references.
- An attempt has separate publication state (proposed, rejected, accepted) and one decision per matched enabled policy and ref. Freeze pass, fail, evaluate-fail or bypassed at decision time. Append asynchronous evidence separately. Confirm acceptance only from successful publication. Group repeated Active secret blocks until that actor's next accepted branch push.
- Pending becomes approved or denied only when still pending and now is strictly before creation plus seven days. Check current reviewer membership in the decision transaction. Otherwise pending expires at the deadline. Approval remains historical after its grant expires at decision plus 24 hours. Repeated uses reference the same number. Retention never shortens a live grant.
- Delivery moves from pending through scheduled retries to success or failure. A valid pending verdict stays unsatisfied until superseded by a new event or refresh. Only the latest applicable sequence can update current state. Purge expired evaluations with child evidence in batches, preserving current verdicts and independent request records.
