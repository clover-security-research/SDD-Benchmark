<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later -->

# Phase 0 research

## Link handling and disclosure

**Decision.** Preserve apps/files/lib/Controller/ViewController.php showFile success and indexViewFileid fallback when off. On lookup failure ask a files_sharing listener for the card URL. Supply an optional initial-state URL from core/Controller/LoginController.php to core/src/views/Login.vue only for a same-instance numeric file redirect. Preserve login return targets.

**Rationale.** A failed user lookup does not establish global absence. Resolve canonical home storage and live owner internally, exclude trash and unsupported mounts, then project permitted fields for each viewer. Use the same policy on every preview fetch.

**Alternative considered.** A global file lookup exposed directly to the browser would disclose private metadata.

## Authority and external identity

**Decision.** Expand effective inherited and direct shares through group and team membership services, verify effective node rights per candidate, and use IAvailabilityCoordinator plus versions then file activity for absence routing. Use the configured federation discovery and HTTP client with trusted partner destinations, bounded responses and each redirect checked separately. Cache a validated avatar image. Require partner-authenticated identity proof for remote replacement and prior mailbox proof for email replacement or automatic access.

**Rationale.** Profile discovery establishes reachability only. Without proof allow a first manual request delivered solely to the specified identity, with a redacted receipt. Send proof challenges to the verified destination for competing submissions. Without a partner proof channel retain the existing request.

**Alternatives considered.** Treating Cloud IDs as email, enabling unrestricted local HTTP or delegating authority to the last editor would violate the trust boundaries.

## Grant consistency

**Decision.** Share policy checks with ShareAPIController and Share20/Manager. Use IManager createShare or updateShare with explicit owner context. Reserve a grant before provider invocation and persist its correlation with the provider share at insertion. See [recovery](data-model.md).

**Rationale.** ShareByMailProvider and FederatedShareProvider can deliver inline. Separate delivery from persistence for this flow where necessary, preserving existing provider policy and password handling.

**Alternative considered.** A database rollback cannot recall an invitation. A recipient lookup alone cannot distinguish a concurrent independent share.

## Mail actions and measurement

**Decision.** Use action-specific links to read-only mobile pages with one explicit confirmation button. Support direct signed POST actions in capable clients. Use opaque random capabilities, server-side digests and separate scopes. Publish aggregate metrics through the files_sharing OpenMetrics integration only after affirmative opt-in.

**Rationale.** Ordinary email clients follow GET links and scanners may prefetch them. A forwarded capability attributes the action to its intended recipient but cannot establish who held the device. Ordinary HTML email requires a landing step. Measure that friction separately in trials.

**Alternatives considered.** Mutating GET and session-only links fail preview safety or signed-out use. General request logs would collect unnecessary personal data.
