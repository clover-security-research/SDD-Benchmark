# Support Center Data Model

| Entity | Fields and relationships |
| --- | --- |
| Scope | Instance with org ID 0, or organization with a positive org ID derived from the authenticated context |
| Bundle | UID, scope, creator ID/display name, requested collector IDs and targets, state, created/completed/base-expiry timestamps, archive size, encryption mode, builder replica, sanitized failure summary, optional unique originating recipe run |
| Artifact | Bundle UID, archive bytes, filename and format, sanitized manifest and content eligibility. Store archive bytes separately from list metadata. Read unencrypted files through bounded archive access and manifest lookup |
| Collector | Stable ID, display label, allowed scopes, default/required/opt-in classification, and implementation |
| Connectivity result | Scope-qualified target identifier, display name, outcome, status, DNS outcome, resolved address, latency, certificate expiry, and optional manifest reference to sanitized HAR. Optional fields carry an unavailable indication |
| Share link | Independent link ID, bundle UID, unique token digest, sanitized optional label, created/expiry/revoked timestamps, download count and last download timestamp |
| Trusted publisher | Trust scope, name, 32-byte public key, 16-digit lowercase hex fingerprint prefix, origin type, creator and registration time for org entries. Built-in and configured keys are read-only in the UI |
| Recipe run | Run ID, canonical recipe digest, scope, publisher fingerprint and trusted type, actor, status, apply and stop times, validated steps, scheduled time and outcome, optional resulting bundle UID and share link ID |
| Logger override | Run ID, scope, registered logger ID, desired level, start and expiry. Track each replica's prior effective level locally and recompute from configured baseline after restart |
| Job claim | Target run or bundle, claim owner, lease deadline and monotonically increasing fencing generation |

## Validation and transitions

- Require basic information and a log excerpt in both scopes. Select Plugins, Folder stats, and Connectivity by default for orgs and additionally Settings, Database, and Usage stats for instance bundles. Users, LDAP, and OAuth are instance opt-ins. Validate manual and recipe collector IDs with one eligibility policy. Require explicit in-scope ownership of selected data sources.
- Persist pending bundles before collection, then conditionally publish the redacted archive and complete state in one transaction or record a visible failure. Preserve legacy wire states including `error` and `timeout`. Expiry or deletion makes content inaccessible at read time. Cleanup can subsequently remove bytes. Prevent stale jobs from publishing after deletion.
- Serialize share creation, revocation, bundle deletion, and cleanup on the bundle record. Count active links by database time and enforce the three-link ceiling inside the transaction. Extend effective expiry to the later of base expiry and the latest active link expiry. Successful archive authorizations update download statistics atomically. Downloads never renew links.
- Validate publisher fingerprints from decoded key bytes. Reject inconsistent fingerprint/key pairs and ambiguous trust matches. Recheck current trust at apply, including after a preview. Store verified publisher identity and an execution snapshot with accepted runs.
- Apply atomically validates and reserves active recipe and logger uniqueness by scope. Reject simultaneous conflicting logger overrides visible to the same event when precedence cannot preserve both scopes. Expiry and stop release reservations. Reconcile active overrides on startup and restore baseline on stop or expiry. Use local expiry even during loss of database connectivity and avoid continuing an override after its authorization lease expires.
- Serialize Stop now with the collection claim. Stop cancels unstarted collection and ends all logging steps. Claimed collection may finish. Create the scheduled bundle record once through a unique run reference and fence publication on retry. Track collection and sharing outcomes independently.
- Store only the digest of any issued share token. For a recipe-generated link, the worker records share eligibility and the authorized status card performs a one-time issuance transaction after collection completes. The response shows the token at issuance and later reads show link metadata. A lost response can be recovered by revoking the inaccessible link and issuing a replacement within the ordinary limit.
