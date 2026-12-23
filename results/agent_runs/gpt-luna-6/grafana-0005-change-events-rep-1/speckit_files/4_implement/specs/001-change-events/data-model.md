# Change Events Data Model

This model describes the domain records behind the management and delivery contracts in [contracts/http-api.md](contracts/http-api.md). Event rows are organization-scoped copies, so each organization can authorize, query, and retain its own history.

## ChangeSource

Organization-owned configuration used to authenticate senders, apply defaults, select destinations, and govern lifecycle.

| Field | Type | Rules |
|---|---|---|
| `uid` | string | Stable opaque UID; unique instance-wide; used in management and delivery URLs. |
| `orgId` | integer | Owning organization; immutable after create. |
| `name` | string | Required, trimmed, unique within owner organization. |
| `formats` | enum set | One or more of `github`, `gitlab`, `argocd`, `generic`; selected per delivery from its format. |
| `defaultLabels` | map<string,string> | Optional; delivery labels override matching keys. Reserved internal metadata keys cannot be set by a manager. |
| `dashboardLinks` | string array | Optional dashboard UIDs; validate references and read visibility. |
| `folderLinks` | string array | Optional folder UIDs; validate references and read visibility. |
| `deliveryCredentialVerifier` | secret verifier | Verifier for GitHub, GitLab, and Generic shared/signing secret; never returned by read API. |
| `previousCredentialVerifier` | secret verifier + expiry | Optional; accepted until `previousCredentialExpiresAt`, at most 24 hours after rotation. |
| `argocdDeliveryTokenVerifier` | secret verifier | Unique opaque credential embedded in Argo CD delivery address; never returned by read API. |
| `enrichmentProvider` | enum + URL | Optional GitHub/GitLab provider and base URL, including self-managed instances. |
| `enrichmentCredentialRef` | secret reference | Optional protected Grafana secret reference; the secret value is not returned by source reads. |
| `quietPeriodsEnabled` | boolean | Defaults false. |
| `quietPeriodDuration` | duration | Defaults 15 minutes; must be positive and no more than two hours. |
| `destinationOrgIds` | integer array | Additional organizations; manager must belong to each at write time; no duplicates and must not repeat owner. At least 14 additions are supported. |
| `state` | enum | `enabled`, `disabled`, `recoverable_deleted`, or `permanently_deleted`. |
| `stateBeforeDelete` | enum | Captures enabled/disabled state for restore. |
| `createdBy` / `updatedBy` | identity reference | Used for audit context only; never used as delivery ownership. |
| `createdAt` / `updatedAt` | timestamp | Server-generated UTC timestamps. |
| `deletedAt` / `purgeAt` | timestamp | Set for recoverable deletion; purge defaults to deleted time + 30 days and is admin-configurable. |
| `rateLimitPerMinute` | integer | Effective instance-configured per-source limit; defaults to 600. |

### Source lifecycle

```text
enabled ──disable──> disabled ──enable──> enabled
   │                    │
   └────delete───────────┴──> recoverable_deleted ──restore──> stateBeforeDelete
                                    │
                                    └── purgeAt elapsed ──> permanently_deleted
```

`disabled` rejects delivery immediately. `recoverable_deleted` accepts and processes deliveries, preserves settings and history, and can be restored through the configured recovery interval. `permanently_deleted` has no usable delivery credential or source record. Credential rotation keeps the prior credential verifier valid for 24 hours, independently of source lifecycle.

## ChangeEvent

Normalized immutable record of one accepted delivery for one destination organization. Keep event fields separate from request transport and provider-specific payloads.

| Field | Type | Rules |
|---|---|---|
| `uid` | string | Opaque event UID unique within destination organization. |
| `orgId` | integer | Destination organization receiving this copy. |
| `sourceUid` | string | Owning source UID. Retained for source display even if the source is later purged. |
| `deliveryId` | string | Provider delivery ID or generated UUID; unique per source/destination for idempotency. |
| `provider` | enum | `github`, `gitlab`, `argocd`, or `generic`. |
| `kind` | enum | `deploy_started`, `deploy_finished`, `deploy_failed`, `rollback`, `configuration_change`, `feature_flag_change`, or `custom_change`. |
| `eventTime` | timestamp | Sender time when valid; otherwise server receipt time. |
| `receivedAt` | timestamp | Server-generated immutable receipt time. |
| `message` | string | Required concise display text. |
| `author` | object? | Optional display name and provider identity/URL. |
| `deploymentId` | string? | Optional correlation ID. Missing ID prevents quiet-period creation/closure. |
| `labels` | map<string,string> | Source defaults merged with delivery values; delivery wins. `service` absent means applies to all services covered by source. |
| `links` | object array | Optional labeled URLs. Validate URL scheme and safely render as links. |
| `repository` | object? | Optional provider, URL, owner/name, and default-branch context. |
| `commits` | object array | Optional commit SHA, URL, title, author, and change request number/title. |
| `enrichment` | object? | Optional additions/deletions, enriched commit/PR details, provider, and concise error. |
| `rawDelivery` | bytes/JSON + content type | Original accepted request body, stored with bounded size and escaped for display. Access uses event-read authorization. |
| `processingStatus` | enum | `recorded`, `enrichment_failed`, or destination-specific retry state; unsupported events never become records. |
| `sourceNameSnapshot` | string | Source display name at receipt, so retained history stays readable after source deletion. |

### Validation and normalization

- Reject malformed payloads, failed authentication, disabled/purged sources, over-limit requests, and payloads above the configured body limit before event creation.
- A recognized sender event type outside the supported set returns an acknowledgement without creating an event.
- Resolve the sender format from request headers/body; a source can accept multiple formats.
- Merge labels with delivery values taking precedence. Do not copy internal change metadata into user-controlled labels.
- A request with a sender delivery ID is idempotent per source and destination. Multiple destinations receive equivalent normalized values with distinct `orgId` and local event UID.
- Enrichment failure is recorded as a concise reader-visible error and must not roll back the event.
- Keep raw request data bounded; redact credentials and never include authentication headers or URL tokens in stored body metadata.

## QuietPeriod

Correlation record linking a Change Event to an Alertmanager silence in one destination organization.

| Field | Type | Rules |
|---|---|---|
| `uid` | string | Opaque internal UID. |
| `orgId` | integer | Destination organization. |
| `sourceUid` | string | Source identity. |
| `deploymentId` | string | Required for matching; no quiet period for starts without it. |
| `silenceUid` | string | Alertmanager silence identifier. |
| `startEventUid` | string | Latest start event used to create or extend the silence. |
| `endEventUid` | string? | Matching finish/failure event that ended the silence. |
| `matchers` | object array | Event labels excluding internal change metadata; these match alert labels. |
| `startsAt` / `endsAt` | timestamp | `endsAt` is no later than current time plus configured duration for each start/extension. |
| `state` | enum | `open`, `ended`, or `expired`. |

Unique open correlation key: `(orgId, sourceUid, deploymentId)`. A new start updates the open silence; matching finish/failure ends it immediately. An unmatched finish/failure remains an event and does not alter another quiet period.

## Relationships

```text
ChangeSource 1 ─── * ChangeEvent (one event copy per destination organization)
ChangeEvent 1 ─── 0..1 QuietPeriod start/end association per deployment lifecycle
ChangeSource * ─── * DestinationOrganization (owner plus configured additional orgs)
QuietPeriod 1 ─── 1 Alertmanager Silence in its destination organization
```
