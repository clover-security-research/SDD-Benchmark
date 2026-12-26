# Workload identity data model

## Account and organization

The existing service-account user row owns the numeric ID, UID, org ID, display name and disabled state. Its org membership supplies the current basic role. Resolve account UIDs in the owning org for management. On exchange, check account type, active account and org membership, org existence and both availability switches. The proposed org settings row has a unique org ID, exchange-enabled boolean, updater and update time. A missing row permits exchange when the instance permits it. Only org admins may change this setting.

## Trust policy

| Field | Rule |
| --- | --- |
| UID, org ID, service-account ID | Unique generated UID and immutable owner. Include the org in every management query. |
| Slot | Integer 1 through 20. A unique constraint on (org ID, account ID, slot) enforces the cap under concurrent creation. Retry slot collisions in a fresh transaction. Disabling retains the slot and deletion releases it. |
| Name, enabled, issuer kind | Require a display name and one of the five presets. Record enabled state explicitly. |
| Issuer, audience | Require nonempty, bounded strings. Keep the exact issuer and audience for comparison, including the root URL trailing slash. Index enabled candidates by issuer and filter by account UID for targeted requests. Compare exact strings in Go even on case-insensitive SQL collations. |
| Key configuration | Discovered public keys or a policy-specific Kubernetes public JWK set. Reject private key material. Keep the verification result associated with the actual key source used. |
| Conditions | Ordered JSON array of claim name, operator and operand. Equality and glob take a string, membership a list of strings. Validate glob syntax when saving. A missing claim or incompatible type fails. Empty array is valid. |
| Role mapping | Optional JMESPath expression. Validate syntax on save. Evaluate only verified claims. Empty result uses the current account role. A nonempty result must be Viewer, Editor or Admin. |
| Maximum lifetime | Positive seconds, default 3600 subject to the operator ceiling (default 43200). Reapply the current configured ceiling at exchange. |
| Creator, created at, updated at, revision | Server-generated UTC instants, stable creator identity and monotonically increasing revision. Use revision to detect racing edits during issuance. |

Enabled policies enter candidate selection immediately after commit. Disabled policies remain editable. Deletion removes the policy from selection. Perform remote verification outside the issuance transaction. Revalidate the winning policy revision, owning account, org gate and applicable candidate ordering at the authoritative store when committing issuance. Retry evaluation if the relevant state changed. Serialize issuance and disable/delete against the same account/org state so a completed mutation governs subsequent issuance.

## Presented identity and evaluation

The submitted ID token and optional target UID and positive lifetime in seconds exist for one exchange. Treat issuer and key ID as untrusted lookup hints. After verification, retain typed claims, exact issuer, subject, audience members, expiration and optional not-before. Scope evaluation to the candidate's configured keys, evaluate all claim predicates and capture expected/actual values plus missing status. Select by descending condition count, descending update time, then ascending UID. Record the requested target for diagnosis. Targeted requests can only select that account.

## Issued workload credential

The signed credential carries service-account numeric ID and UID, org ID, effective basic role, policy UID, unique token ID, issued-at and expiry, plus available repository, ref, run_id, project_path, pipeline_id and sub. Effective TTL is the minimum of policy maximum, operator ceiling and optional requested lifetime. Keep the bearer value solely in the exchange response and requesting client's credential handling. Create no managed api_key row. Issued tokens remain valid through expiry even if the policy or account later changes.

## Exchange history

A decision row has its own ID, exchange correlation ID, org and account IDs, UTC time, outcome, reason, optional policy UID/name snapshot, verified claims, per-candidate checks and a protected copy of the presented identity. Successful rows also hold token ID, effective role and expiry. Index (org ID, account ID, time, ID) and make (exchange correlation ID, org ID, account ID) unique. Write one success for the winner, or one failure per attributable evaluated account with just that account's results. Never assign ownership based on unverified claims. Log unattributable failures. Preserve historical names and decisions after policy edits or deletion.

Encrypt presented identities at rest using Grafana-managed keys, scoped to their owning org/account. Only the server decrypts them after authorizing a manager's recheck against a policy in that same account. Treat retrieval, decryption and revalidation failures as explicit check results. Read projections expose decision facts and claims while excluding encrypted and plaintext bearer material. Delete history and protected inputs together on account/org removal. Return at most the configured newest rows per account (default 500), newest first with ID breaking timestamp ties. Every ten minutes prune older rows in bounded, retry-safe batches using the same ordering. Use SQLStore migration and transaction conventions and exercise all supported SQL dialects.
