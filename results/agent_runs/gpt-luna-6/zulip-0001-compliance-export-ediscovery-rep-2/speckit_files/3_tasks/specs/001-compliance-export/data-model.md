# Data Model: Compliance Export & eDiscovery

All resources are realm-scoped; every read/write filters by the authenticated realm.

## Realm setting and operator grant

Realm setting: enabled flag, changed_by, changed_at. Only an owner changes it. Disabling rejects all compliance API and new automation auth but leaves holds active.

ComplianceOperatorGrant: realm, user_profile, granted_by/at, revoked_by/at. One active grant per realm/user. Only owners manage grants; require an active same-realm human account. A grant adds no UserProfile.role permissions. Revocation immediately removes API and download access.

## Matter

ComplianceMatter: realm, unique open name, created_by/at, closed_at. One matter has holds, jobs, and schedules. Closing prevents new holds/jobs but does not release existing holds or delete bundles.

## Legal hold

ComplianceLegalHold: realm, matter, placed_by/at, released_by/at, optional release reason. One or more custodian rows; at least one same-realm custodian is required. State is active → released. Holds are confidential and send no user-visible event.

ComplianceHoldCustodian: hold, nullable UserProfile reference, immutable original user ID, display name, and stable identifying snapshot. Retains identity when a user is deleted/deactivated.

ComplianceHoldMessage: hold, realm, stable message ID, first_covered_at, optional source-state metadata. It has no FK to Message because records move between live and archive tables. Multiple holds can reference one ID. Active preservation is the union of unreleased holds. At hold creation link matching live and still-retained archived messages; extend coverage on new messages/edit/archive paths. Related edits, reactions, submessages, user-message records, and attachments follow their message. Archive vacuum and attachment cleanup skip records with active coverage; release removes only the releasing hold's claim.

## Export job and scope

ComplianceExportJob: realm, matter, requested_by/at, state, inclusive UTC start/end, scope watermark, empty_result, source/error counts, completion/failure times, bundle, expiry. Related normalized custodian and optional channel rows, optional destination, delivery attempts, and optional schedule run.

Require one or more same-realm custodians. Optional channels must be same-realm and have participation by a selected custodian. Reject unknown or reversed scopes before job creation. No channel rows means every conversation the custodians participated in, including DMs; include messages from other participants for context. Scope becomes immutable when processing starts.

States: queued → exporting → ready; exporting → incomplete or failed; ready → expired or deleted. Valid empty scopes reach ready with zero counts. Incomplete jobs do not expose completed download links.

## Bundle, destination, and delivery attempt

ComplianceExportBundle: one-to-one job, private storage key, wrapped per-bundle key, checksum, size, created_at, expires_at, delivered_at, deleted_at. Store ciphertext only. Generate seven-day retrieval capability after authorization and audit redemption. Undelivered bundle expires after configurable retention (30-day default); delivered bundle persists until explicit deletion. Deletion removes ciphertext and invalidates links.

ComplianceDeliveryDestination: realm, webhook/S3-compatible type, label, HTTPS endpoint, encrypted credentials/configuration, creator/timestamps, disabled_at. Mask secrets. Revalidate network policy in the delivery worker. Private destinations require deployment policy or allowlisting.

ComplianceDeliveryAttempt: job, destination, attempt number, start/finish/retry times, outcome, sanitized error category, idempotency key. Capped exponential backoff with jitter. Delivery failure leaves a ready bundle retrievable/retryable.

## Schedule, credential, audit

ComplianceExportSchedule: realm, matter, creator, scope, destination, recurrence, next interval bounds, enabled state, timestamps. Each interval creates a distinct job. A failed interval stays due and blocks silent advancement until successful rerun.

ComplianceAutomationCredential: realm, operator grant, label, secret verifier, explicit compliance-only scopes, created/expiry/revocation/last-used times. Return secret once, never store plaintext. Recheck token, feature, and current issuer grant per request. Routine auth/polling creates no ordinary session/audit record.

ComplianceAuditEvent: append-only realm row with actor (plus identity snapshot if needed), credential reference, event type, matter, job/hold, normalized scope, destination, timestamp, outcome, safe metadata. Covers feature/operator changes, holds, exports, delivery, download redemption, deletion, config changes, and material failures. Never include secrets, keys, or signed links.

## Cross-entity invariants

- No resource is accessible across realms; unknown and cross-realm identifiers are indistinguishable.
- Revoking an operator removes their access but does not release holds or delete bundles.
- Ordinary deletion/retention cannot destroy evidence while an active hold covers it.
- Releasing one hold does not release overlapping holds.
- Download is available only to a currently authorized operator or through an unexpired capability; redemption is audited.
- Worker redelivery is idempotent by job, interval, and attempt identifiers.
