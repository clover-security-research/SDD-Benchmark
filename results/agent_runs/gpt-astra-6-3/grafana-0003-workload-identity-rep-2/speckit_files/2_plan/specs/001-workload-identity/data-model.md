# Workload identity data model

Use additive Grafana SQL migrations across SQLite, PostgreSQL and MySQL. Store timestamps in UTC with consistent precision and structured payloads as versioned JSON text. Public DTOs explicitly select safe fields.

| Record | Fields and invariants |
|---|---|
| Organization preference | Unique org ID, optedOut (missing means false), updatedAt, actor. Effective issuance requires both instance gates and no opt-out. |
| Trust policy | Stable unique UID, immutable org and account IDs, creator, createdAt, updatedAt, revision, name, enabled, kind, issuer, audience, conditions, optional role expression, maxSeconds, optional Kubernetes public JWKS. Index owner and issuer digest plus enabled. Recompare issuer byte-for-byte after lookup. |
| Attempt | Unique ID, time, org and account IDs, optional policy UID, snapshot names and grouped reasons, outcome, safe claims, encrypted original identity, optional grant ID, role and expiry. Index owner, descending time and ID. Preserve snapshots after policy deletion. |
| Exchange controls | Unique hashed issuer/subject and minute bucket with atomic count. Per discovered issuer store refresh lease, last forced refresh, validated public metadata, keys and freshness deadline. Expire spent buckets and unused cache entries. |
| Grant | In memory only. Signed purpose, Grafana issuer and audience, unique grant ID, account ID and UID, login, org ID, policy UID, effective role, issued and expiry times, source issuer, subject and bounded job attribution. No API key row. |

## Lifecycle and consistency

- Require nonblank name, absolute HTTPS issuer without credentials, query or fragment, nonempty exact audience and positive integral lifetime within operator maximum. Validate preset constraints, public signing keys, expression syntax and every condition before atomic replacement. Conditions name a claim and use equals or glob with one string, or in with a nonempty string list. Missing or non-string values fail. Empty conditions pass.
- Serialize writes per owner using a transactional owner write lock (write first on SQLite). Count enabled and disabled rows under that lock before insertion. Reject count ≥20. Guard edits by revision. Enable and disable update ranking time. Delete removes eligibility. Account deletion removes owned policies and retained evidence.
- Resolve candidates afresh per exchange. After verification, recheck organization preference, account state, role and winning revision under consistent locks before committing success. Retry selection on concurrent changes within the original target or fail closed. Coordinate opt-out through the same org lock. Never hold locks over network calls.
- Record one success for the winner or one grouped failure per verified eligible account. Log unattributable failures only. Bind evidence to its owner and attempt inside the encrypted payload. Rechecks use current time and current or draft rules. Never persist an issued bearer. Limit reads to newest N per account and prune older rows including ciphertext every ten minutes in batches, breaking time ties by ID.
