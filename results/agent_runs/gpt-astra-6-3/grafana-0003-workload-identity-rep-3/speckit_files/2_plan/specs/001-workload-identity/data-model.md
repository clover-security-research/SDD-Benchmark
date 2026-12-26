# Workload identity data model

Use additive sqlstore migrations for SQLite, MySQL and PostgreSQL. Store UTC timestamps, opaque unique UIDs and portable serialized JSON. Resolve account and organization together on every scoped read.

| Record | Fields and invariants |
|---|---|
| Organization preference | orgID primary key, enabled, revision. Missing means participating. Instance gates always take precedence. |
| Policy | UID primary key, orgID, accountID, slot 1–20, nonblank name, enabled, preset, issuer, audience, optional public JWKS, ordered conditions, optional roleExpression, maxLifetimeSeconds, creatorID, createdAt, updatedAt, revision. Unique (accountID, slot). Index issuer digest and enabled, then compare original issuer exactly. |
| Discovery | Exact issuer keyed by digest, metadata, public JWKS, fetchedAt, refreshStartedAt, leaseUntil, generation. Publish atomically after complete validation. Ignore expired sets. |
| Allowance | Digest of length-delimited issuer and subject, recent admitted timestamps, revision. Atomically discard entries at least 60 seconds old and append if below limit. Expire idle rows. |
| Attempt | UID, requestID, orgID, accountID, time, nullable policyUID, candidate reasons and name snapshots, encrypted claims and presented token, outcome, optional issuance ID, role and expiry. Index (orgID, accountID, time, UID). |
| Workload credential | Transient signed claims defined in [contract](contracts/http.md). One winning attempt to one issuance to many requests. Never persist the bearer. |

## Transitions and validation

- Create claims a free slot with transaction retry on collision. Disabled policies retain slots. Updates preserve creator and creation time, advance revision and timestamp. Delete frees the slot. Retain policy snapshots for history. Purge scoped data on account or organization deletion.
- Require a supported preset, exact HTTPS issuer and nonempty audience. Default audience to configured Grafana root URL. Validate supplied Kubernetes sets as nonempty public signing keys only. Reject invalid glob operands, empty membership lists and uncompilable JMESPath. Require integral policy seconds from 1 through current ceiling, default min(3600, ceiling).
- A condition reads a named top-level string claim. Missing or non-string fails. Match case-sensitive literal equality, list membership or anchored glob with only * and ? special, including across slashes. No implicit preset conditions.
- Verified failure creates one row per affected account under one requestID. Success writes only the winner before returning the grant. Unverified attempts and simulations create no rows. Read newest first by time then UID with configured limit. Every ten minutes delete older rows in batches per account. Keep sensitive comparisons encrypted with claims.
- Issued roles remain fixed through expiry despite subsequent account, policy or participation changes. Disabling instance support denies use. No individual revocation state.
