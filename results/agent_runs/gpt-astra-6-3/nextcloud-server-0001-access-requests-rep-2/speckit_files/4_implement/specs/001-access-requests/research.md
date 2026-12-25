<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Research and decisions

## Entry and disclosure

**Decision** — Preserve the Files route and authorized redirects. At the missing-access fallback in ViewController::showFile dispatch an optional files_sharing handler. LoginController::showLoginForm exposes a generated URL only for a router-validated same-instance internal file redirect. Resolve the ID against live owner home storage server-side and recheck owner and trash state on every action.

**Rationale** — A caller's empty file lookup cannot distinguish missing access from deletion. Default to generic cards. Require explicit owner or administrator disclosure policy separately for metadata and thumbnail, deny overriding allow. Serve a 256 px preview through the same policy check with private no-store caching.

**Alternatives considered** — Changing existing URLs breaks bookmarks. Reusing a public share token confers unrelated rights.

## Authority and grants

**Decision** — Use IManager access enumeration plus ancestor share traversal and getUsersForShare expansion for groups and teams. Resolve each candidate's effective target rights in their mount, including restrictions. Include owner and deduplicate by UID. During absence consult versions then file-change history for one extra observer. Recompute before listing and acting.

**Rationale** — Notification history cannot prove authority. ShareAPIController contains checks beyond Share20 Manager. Extract reusable explicit-actor checks for both paths, including owner and decider group restrictions. Use owner node and sharedBy owner, verify actual provider result. Respect ShareByMailProvider password delivery.

**Alternatives considered** — Impersonating a logged-in decider or inserting share rows would lose owner independence or bypass provider policy.

## Concurrency and delivery

**Decision** — Serialize transitions through a persistent unique identity slot and conditional generation update. Commit a grant reservation before provider work. Persist a correlation reference alongside local provider writes. On uncertain completion reconcile against provider records and remote acknowledgement before retry. Hold conflicting transitions during reconciliation. Queue outcome delivery transactionally.

**Rationale** — FederatedShareProvider::create performs synchronous network work. Database rollback cannot recall remote delivery. Distinguish definite failures from unknown outcomes.

**Alternatives considered** — A transaction around mail and network calls risks duplicate grants. A process-local mutex misses other workers.

## Public identities and mail

**Decision** — Use platform random capabilities scoped by request, person and purpose. Signed-out action links open a read-only page with explicit POST controls. Support direct action POST from capable clients. Count conventional link plus confirmation separately in mobile trials.

**Rationale** — Ordinary HTML email links issue GET requests that scanners can follow. Universal single-tap completion cannot be guaranteed safely. Preserve signed-out access and measure the shortfall.

**Alternatives considered** — GET mutations and treating a Cloud ID as a verified address violate the specification. Use the platform Cloud ID parser and HTTP client with trusted partner routing, validating every redirect, limiting time, bytes and image types. Skip enrichment if unreachable. Never enable unrestricted local network access.

## Operations

**Decision** — Use app configuration, scheduled jobs, Activity and audit events. Expose aggregate metrics only through an explicitly consented integration, default off when consent is absent. Use a shared database rolling window for public submissions.

**Rationale** — Independent endpoint counters miss combined traffic. The checkout has files_sharing OpenMetrics support but no basis to infer consent from installation.

**Alternatives considered** — Per-worker rate limits and raw request analytics would give inconsistent enforcement or disclose identities.
