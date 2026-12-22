# Data Model — Change Events

## Change Source

| Field | Rules |
|---|---|
| UID, owner org ID, name | Public stable UID is distinct from every credential. Name is unique within the owning org, including recoverable sources. Source creation and quota enforcement are transactional. |
| Setup type | Enum `github`, `gitlab`, `argocd`, `generic`. Selects setup instructions and default enrichment provider. |
| Labels and scope links | Default string labels, optional owner-org dashboard and folder UID. Validate resource existence and authority when configuring. Delivery labels override defaults. Reserve internal `change_*` labels and producer-controlled tags separately. |
| Signing and Argo credentials | Encrypted current and previous signing secrets, previous expiry, encrypted Argo token and its verification digest. Compare credentials in constant time. Rotation atomically replaces prior overlap with the most recently superseded signing secret and sets expiry to rotation time plus 24 hours. Argo replacement revokes the prior URL token immediately. |
| Enrichment and quieting | Optional encrypted scoped credential and provider origin. Quieting off by default, with a duration of 15 minutes by default and a positive duration up to two hours. |
| Destinations | Unique target org IDs explicitly authorized at write time. The owner is implicit. No actor credential is persisted for fan-out. |
| Lifecycle | Enabled/disabled, optional deletion and purge timestamps, write generation and edit revision. Use optimistic revision checks on settings mutations. |

Enabled and disabled sources can each move to Recently deleted and return to their original enabled or disabled state. A recoverable enabled source accepts deliveries until purge. Disable invalidates pending effects even while recoverable. Re-enable creates a fresh generation. Purge revokes delivery and removes credentials/configuration. Retained annotations still show the source snapshot.

## Delivery and normalized change

- Delivery identity is unique by source, detected format and provider delivery ID or authenticated fallback fingerprint. The journal holds the tracking UID, source generation, receipt time, encrypted original JSON, format and outcome. Authenticated unsupported deliveries are logged and discarded. Rejected deliveries have no queued effects.
- A normalized event has a stable UID, occurrence and receipt time in UTC, message, kind, optional deployment ID, merged string labels, links, commit references and a frozen source snapshot. A missing occurrence time falls back to receipt time. Deployment IDs use provider deployment identity, Argo application plus sync revision, or the Generic ID. The same deployment can have multiple distinct events.
- Accept only the seven kinds in the spec. Validate supported payload shape and required identifiers before queueing. Record up to 20 eligible commit lookups, preserving accepted event context independently of a provider lookup. Preserve event label values across all authorized copies.
- Work progresses from accepted to processing to complete, with leased retries for unfinished destination effects. Store retry time, attempt count and lease token. Terminal outcomes include invalidated generation and destination removed from Grafana. Retain deduplication identity at least for the supported redelivery window, independent of raw body cleanup.

## Destination projection

One record per event and destination org. Persist stable annotation identity, projection checkpoint, silence checkpoint and optional enrichment state. Index pending work by readiness and event access by organization and times. The annotation is org-wide, uses event occurrence time and carries the `change` tag, kind and service/environment/source tags plus safe metadata. Retain the public event snapshot while the annotation exists. Cleanup removes orphaned destination records and raw data when no retained projection or pending operation references it. Raw data remains access-controlled through the owning org. When permanent source removal eliminates source write authority, retained events remain readable through the safe route.

## Deployment window

Key by destination org, source UID and deployment ID. A window stores its generation, last applied receipt sequence, desired end time, lifecycle state, Alertmanager silence ID, opening/current event and durable operation intent. Store a receipt sequence even for a terminal delivery with no open window. Order ties by a persisted ingest ordinal.

A start needs quieting enabled, nonempty service and deployment ID. Create one silence for exact merged labels excluding `change_*`. Each distinct newer qualifying start resets the deadline to receipt time plus duration. If its labels change, update the silence matchers. Finish and failure close the current window. An expired window becomes closed without creating a replacement. A later start with a newer sequence can open a new generation. The event projection is independent of silence eligibility. Retain an idempotency marker in typed mapping data and managed silence metadata for reconciliation after ambiguous writes.

## Enrichment

An eligible lookup belongs to a normalized event and references a provider, canonical repository, immutable commit and authorization scope. Store title, author, additions, deletions and associated pull/merge request number and title when returned. Outcomes are pending, succeeded, unavailable or failed. Store sanitized failure detail capped at 2 KB. Cache compatible successful results for 24 hours and invalidate credential-scoped entries on scope change. Per-request deadline is ten seconds. Every destination sees the same safe enriched result where its annotation remains visible.
