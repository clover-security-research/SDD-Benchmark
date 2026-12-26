# Service account data model

All IDs internal to the registry are random UUIDs. Use UTC instants, an injectable clock and immutable published snapshots. Paths are display and lookup keys only.

| Record | Fields and invariants |
|---|---|
| Settings | Enabled initially, maximum minutes 720 in [15,1440], providers initially empty, policy revision. |
| Provider | ID, trust generation, display name, type, unique exact HTTPS issuer. Discovery and keys live in a separate memory cache. Removal or trust change retires the generation. |
| Folder binding | UUID, full path, status. Persist a matching opaque marker in the folder directory. Detect marker loss, duplication or path mismatch on startup and ItemListener events. Suspend on move or deletion, require explicit review and fresh binding before restoration. |
| Account | UUID, owner binding, local name, canonical user ID, creator, createdAt, enabled, generation, revision, lastUsed, ordered grants and rules. Validate with Jenkins naming rules, reject separators and canonical collisions. Owner move suspends identity and retires credentials. Rebind only after checking the new identity. |
| Grant | Target binding, set of enabled permission IDs, delegator ID per right. Owner row always first. Preserve delegator for unchanged rights. Require all requested target rights at save. |
| Rule | ID, revision, unique name, required repository, optional branch/environment/event/workflow, optional limit rows, lifetime minutes [15, maximum], default min(60, maximum). Every limit must be covered by the account. Reject inconsistent edits atomically. |
| Static token | Account ID and generation, token ID, label, random high-entropy secret verifier, issuedAt, expiresAt within (now, now + 90 days], lastUsed, revokedAt. Compare verifiers in constant time. |
| Exchange | Same ownership, verifier and timestamps, encrypted current value, provider and rule versions, subject, repository, branch, event, environment, workflow, run ID and attempt/job discriminator when supplied, lifetime and frozen scope. Require reliable run identity. |
| Attempt | Sequence, time, provider, verification status, allowlisted raw and normalized conditions, run, outcome and rule or ordered mismatch list. Retain newest 200 per account including pre-match failures. |
| Audit and origin | Separate append-only management entries with actor, time, action and affected IDs. Persist account ID and immutable provider, repository, branch, workflow and run on build causes and item change records. Static origin contains only account identity. |

## Lifecycle and evaluation

Disable or delete increments generation and retires all credentials. Re-enable starts empty. Keep tombstones so recreated names never resolve old handles. Individual revocation is terminal. Rule edits and removal retire that revision. Lowering maximum permanently retires issues above it and requires compliant rule durations on save. Persist withdrawals before acknowledging them. On recovery reject inconsistent state and rebuild indexes before accepting authentication.

For each requested resource walk actual parent items. Union implied and explicit rights from active ancestor rows only where the original human delegator still has the right on the target and descendant concerned. Resolve human permissions independently of the bot, fail closed on lookup failure and cache human context in memory with invalidation on security changes. For exchanges intersect this result with the issuance ceiling and rule limit. Freeze descendant exceptions at issue by recording eligible item bindings per right, denying new or moved descendants until a fresh exchange. Invalidate cached scope computations on item or policy changes.

Index the current exchange by account generation, provider ID/generation and issuer, subject, all normalized conditions, run discriminators, rule ID/revision, canonical effective scope and lifetime. Distinguish missing from empty. Reuse at remaining time ≥600 seconds without changing expiry. Below that replace the index pointer and discard old ciphertext while retaining the prior verifier until withdrawal or expiry. Deny at now ≥ expiresAt. Coalesce last-use updates by maximum timestamp outside configuration files.
