# Data model

Use additive XORM tables registered in models/actions and modelmigration. Use numeric IDs, TimeStamp fields and transactional revision checks. Test upgrades with existing Actions rows unchanged.

| Record | Fields and invariants |
|---|---|
| Connection | ID, org ID, lowercase name (unique together with org), provider, HTTPS endpoint, region for AWS, encrypted auth configuration, direct flag default false, revision, health enum and checked time. Discard late checks for old revisions. |
| Scope binding | Connection, repo ID and verified environment ID or dedicated none discriminator form a unique mapping to encrypted AppRole credentials or an allowed IAM role. No default identity. |
| Grant | ID, connection ID, canonical exact path and key, all-repos flag, direct flag. Unique child links to selected repo IDs and environment IDs. Empty selection invalid unless all. Explicit unrestricted environment flag prevents accidental widening on deletion. |
| Attempt | Task ID, immutable root event and caller IDs, parent job chain, commit, requested environment and matching owner approval bound to attempt and commit. Pending → approved or denied. Reruns reset approval. |
| Reference | Memory only. Ordinal, alias, mode, parsed path segments, key, connection revision, scope, attempt, provider version and validity bound. Destroy buffers on delivery or error. |
| Access | Unique operation UUID, task, connection revision, scope ID, safe reference ID, provider recovery correlation, expiry, next retry, state and optimistic lock. Index state and next retry. Never store bearer material. |
| Audit | Append-only time, actor, org, repo, verified environment, job/task, connection and grant IDs, operation UUID, opaque reference ID, action, outcome, hit/miss/NA, lease state, optional provider rotation time and opaque version correlation. Index org/time and attempt. |

Reserve access before remote acquisition using idempotent correlation. Acquiring → active → releasing → released or confirmed expired. Reconcile uncertain acquisitions after crash. Failed release stays releasing with bounded backoff. Only active rows may renew under compare-and-swap. Delete grants and close admission atomically on connection deletion. Retain restricted encrypted cleanup configuration until outstanding releases settle, then purge. Preserve audit IDs without cascading deletion.
