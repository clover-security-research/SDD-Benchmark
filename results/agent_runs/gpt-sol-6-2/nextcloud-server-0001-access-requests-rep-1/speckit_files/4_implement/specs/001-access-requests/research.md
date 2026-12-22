<!--
  - SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Research Decisions

## Entry and disclosure

**Decision.** Preserve `ViewController::showFile` redirects for accessible nodes and authorized trash handling. Change the unresolved numeric-link fallback behind the feature switch. Add the public entry through `LoginController::showLoginForm` and `core/src/components/login/LoginForm.vue` using the validated same-instance numeric redirect. Add sidebar sections through `apps/files_sharing/src/files-sidebar.ts` and `src/views/FilesSidebarTab.vue`.

**Rationale.** The Files controller already handles `/f/{fileid}`. A shared disclosure service can resolve privileged routing internally and independently project fields and authorized previews for each audience. Use mount and owner information to exclude ineligible storage, including group folders and external mounts. Unknown and undisclosable IDs have the same public response and verification flow. Before authorization, issue an opaque acknowledgement and a private status capability with the same neutral receipt presentation for both eligible and ineligible targets. Maintain a short-lived neutral receipt for ineligible targets, which can show Pending until Expired or Withdrawn without entering any decider queue.

**Alternatives considered.** A new link format requires migration. A privileged metadata lookup directly from the login or preview surface would disclose private item information.

## Authority and ordinary shares

**Decision.** Extract reusable policy checks from `ShareAPIController` and use an actor-explicit share operation over `lib/private/Share20/Manager.php` and its providers. Resolve candidates from owner and applicable direct, group and team shares, expand membership through existing mechanisms, then filter by effective Share on the item. Recheck actor, target, recipient and policy on every action. Reuse share expiry and password rules, including actor-dependent exceptions. Reject a provider/level combination when its ordinary share type cannot represent the exact grant. Pass minimum permissions explicitly and preserve unrelated bits on an upgrade.

**Rationale.** Session-based defaults are unsafe for email and jobs. Ordinary link defaults can widen permissions and duplicate creation may return an existing share. Verify recipient, item, type and effective permissions before using an existing result. Skip optional last-modifier handling when reliable existing attribution is unavailable. Use `IAvailabilityCoordinator` to check active out-of-office periods.

**Alternatives considered.** Session impersonation and direct inserts into the share table would bypass policy or ordinary provider behavior.

## Concurrency and delivery

**Decision.** Use portable DB conditional writes on a unique pending slot and one transaction for the final outcome, local provider grant and outbox. Keep a stable outgoing federation operation per request and send only committed grants. Extend receiver delivery to deduplicate by origin and stable resource identity, including replay after a lost acknowledgement. Use capability discovery to enable the public federated request flow only on peers supporting verification and replay-safe delivery. Define successful grant creation as durable creation of the owner-visible share plus queued delivery. Report delivery problems through normal share diagnostics and retry transient errors. If required preconditions or durable share creation fail, roll back and keep Pending.

**Rationale.** The existing federation provider inserts a sender row and sends synchronously, while mail providers can notify during creation. A local rollback cannot undo an external delivery. An actor-explicit provider path must defer sends and share event side effects until commit. Use the same transaction ordering for replacement, withdrawal and expiry.

**Alternatives considered.** A process-local lock does not cover multiple workers. Holding a database transaction open around a federation request cannot guarantee atomicity across instances.

## Identity and rules

**Decision.** Verify a mailbox through a short-lived single-use link and verify a Federated Cloud ID through a capability-negotiated authenticated challenge at its home server. Bind the proof to both instances, canonical identity, purpose and deadline. Use the existing cloud ID parser, OCM discovery and trusted destination controls. Send no item data in the challenge. Enforce an atomic sliding-window quota on the public form POST using a keyed digest of the canonical IP from the trusted-proxy-aware request and bounded retention and limit verification attempts independently. Issue separate scoped credentials for status and each email decision. Use confirmation pages with a short-lived POST binding, no third-party resources, no-referrer and no-store responses.

**Rationale.** A profile lookup does not demonstrate control. The framework rate limiter is a starting point, but overrides must not defeat the required 20-per-hour maximum. Match exact domains only from proof of mailbox control. For multiple applicable View rules prefer the nearest ancestor, then oldest rule, then stable ID. Skip a rule whose creator is no longer authorized or whose grant fails current policy, and use human review if no rule succeeds. Require current creator group membership for group rules.

**Alternatives considered.** Trusting client-supplied email/federation identities, or using a notification link that directly mutates state, would fail the verification and confirmation requirements.

## Operations and reporting

**Decision.** Use the existing notifier registration and mark-processed mechanism, app Activity providers and `CriticalActionPerformedEvent` for admin audit. Use a scheduled job following `ExpireSharesJob` conventions and add validated sharing controls to the admin Sharing settings. Default external gates to existing provider settings and enforce both gates at use time. Disable new submissions and decisions when the master switch is off, while permitting existing status reads, withdrawal and deadline cleanup.

**Rationale.** These integrations keep the lifecycle in existing surfaces. Publish per-recipient projections and record actor, level and rule attribution as specified. For telemetry use consent-gated anonymous counters and bounded decision-duration buckets, behind a dedicated default-off feature consent. Expose anonymous aggregates through authenticated admin export in this repository. Fleet measurement for SC-005 depends on a companion survey client collector change before general availability. Its categories are hard-coded and its existing envelope contains a stable instance identifier, so agree on an identity-free report path for these metrics before enabling fleet collection. Count terminal decisions by channel and auto-approval, and record numeric-link opens and final not-found outcomes once per navigation. Keep identifiers and content out of telemetry.

**Alternatives considered.** A separate inbox duplicates existing surfaces. Audit data is unsuitable as telemetry input because it carries identifiers.

Research references for the telemetry boundary are the [survey collector](https://github.com/nextcloud/survey_client/blob/master/lib/Collector.php) and its [existing Files Sharing category](https://github.com/nextcloud/survey_client/blob/master/lib/Categories/FilesSharing.php).
