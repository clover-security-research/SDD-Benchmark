# Data Model — Workload Identity

| Entity | Fields and relationships |
|---|---|
| Service account | Existing stable ID, UID, organization, role, enabled state and scoped authorization. One account owns many policies and history rows. |
| Organization setting | Organization ID and issuance enabled override, default enabled when the instance and feature gate allow issuance. Only org admins can change their org. |
| Trust policy | Account and organization IDs, immutable policy UID, name, preset, issuer, audience, ordered conditions, optional role expression, maximum lifetime in seconds, enabled flag, UTC update timestamp. Index eligible issuer lookup and account-scoped list. Unique policy UID and transactional account cap of 20 across all states. |
| Claim condition | Name, operation and operand. Equality and glob take a string. Membership takes a configured string list. Match string claims exactly or as defined by the glob matcher. Absent or incompatible claims fail. |
| Issuer trust material | Discovered issuer metadata, JWKS, freshness and last unknown-key refresh keyed by exact issuer and discovery source. A supplied public JWKS belongs to one Kubernetes policy and is versioned with it. |
| Workload credential | Signed token claims include Grafana issuer, purpose/audience, key ID in signed header, unique credential ID, org ID, stable account ID and UID, policy UID, role, issuance and expiry, bounded approved attribution and authority snapshot or cache reference. Keep raw credential out of persistence and logs. |
| Exchange record | Entry ID, UTC event time, org/account IDs, policy UID references, bounded outcome/reason and authorized condition context, approved attribution, and on success credential ID, role and expiry. Index by org/account and descending event time and ID. |
| Rate-limit state | Shared atomic counter or token bucket keyed by a bounded digest of verified issuer and subject, with idle expiry. Verified audience and policy failures count toward this issuer/subject limit. |

Validate issuer URL and trust-source shape, nonempty issuer and audience, expression syntax, claim operators, public key type and TTL at write time. Use configured role ordering Viewer < Editor < Admin. An empty mapping or empty expression result inherits account authority. Reject an unsupported result or elevation. Preserve existing role semantics when inheriting.

Policy lifecycle is create, update, enable/disable and delete. Disabled policies count toward the cap. Keep historical references readable after policy deletion. Disablement or deletion stops new issuance once effective. Issued credentials survive changes to issuance controls until expiry. Account and organization deletion must remove orphaned policy/settings data and apply existing deletion and history retention conventions without reassigning IDs.

Record a success once under the selected account. Record a failure once for each attributable candidate account, with policy context scoped to that account. Unverified or otherwise unattributable attempts produce operational outcomes only. Return at most the configured latest records and prune excess every 10 minutes in bounded batches. The history allowlist includes repository, ref, run, project, pipeline and subject when provided by the verified issuer and approved. Bound field sizes and strip credential material, issuer response bodies and arbitrary claim values.
