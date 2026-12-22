<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Research — File access requests

## Placement and policy

**Decision.** Put the request workflow in `apps/files_sharing`; integrate the existing numeric link in `apps/files/lib/Controller/ViewController.php`, the canonical return URL in `core/Controller/LoginController.php` and `core/src/views/Login.vue`, and the sidebar via `LoadSidebarListener.php` and `FilesSidebarTab.vue`.

**Rationale.** Those entry points already own file resolution, sign-in and sharing UI. Resolve presentation in the visitor's current permission context. A separate server-only lookup resolves potential owners for submissions and yields no public metadata. Use a uniform response and generic private receipt even for syntactically valid unavailable submissions, with no decider delivery for those attempts.

**Alternatives considered.** A separate inbox would add navigation and duplicate Files context. Client-side eligibility checks would disclose target differences.

## Authority and ordinary grants

**Decision.** Enumerate candidates from owning node and applicable direct and ancestor shares, expanding groups and teams through existing providers; confirm effective Share authority on the current mounted node. Recheck for every action, including the rule creator's current authority and group membership. Reuse `IAvailabilityCoordinator` and record last known authenticated modifier from eligible write events when the actor is available.

**Rationale.** `ShareAPIController` resolves aliases and checks policy that `Share20/Manager` alone does not cover. Factor reusable policy from the normal create/update paths. Require a grantable mask under both actor and owner context and preserve ordinary share behavior through `IManager`. Compare actual returned grant with the approved target, recipient and mask because the manager may return an existing share. A changed or removed upgrade target yields a policy conflict and leaves the request pending.

**Alternatives considered.** Owner-only routing misses authorized resharers. Direct share-table writes would bypass provider rules and hooks.

## Serialized decisions and delivery

**Decision.** Serialize per requester/item through a unique pending slot and transactional locking or conditional writes. Persist a recoverable approval operation before external effects. Finalize once the ordinary grant is confirmed. Reconcile uncertain outcomes by stable operation and provider share identity before retrying. Defer request mail, notification, activity and audit effects until commit using persistent retryable delivery records.

**Rationale.** Share creation can dispatch events and send mail synchronously. Federation inserts a local row and also calls a peer. Plan a narrow provider integration to persist correlation before delivery, defer commit-dependent effects, and use stable remote grant identity for retries. While an operation is unresolved, competing transitions return a retryable result and workers reconcile it. Definitive failure releases the operation and preserves pending state, applying expiry immediately when due. A reserved approval started before expiry can finalize if the grant already took effect; never issue a new grant after the deadline. The federation legacy fallback in `Notifications.php` drops the permission mask. Require a peer transport that can honor the exact level.

**Alternatives considered.** A transaction around SMTP or a peer call cannot undo external delivery. A transient lock alone cannot recover a crash between creation and recording the outcome.

## Public capabilities and verification

**Decision.** Issue independent random hashed capabilities for status, mailbox verification and each decision recipient. Use read-only landing pages and explicit CSRF-protected POSTs, with current authorization and purpose checked on each action. Use bounded capability lifetimes and preserve authorized terminal reads. Count public submissions in an atomic shared rolling-hour limiter using framework-resolved remote IP, across public variants.

**Rationale.** Scanners open GET links. A requester receipt and a decider action have different scopes. The generic rate-limit middleware can be disabled, so enforce the required threshold at the centralized public submission boundary. Domain matching is exact on normalized domain and requires verified mailbox control. Use the existing authorized federation transport and a verified correspondence address when the peer lacks a verified delivery channel. Profile lookup is optional.

**Alternatives considered.** Session-only email actions require sign-in. A single token for all roles enables privilege crossover. Trusting a submitted domain or profile would grant access without proof.

## Settings, events and measurement

**Decision.** Register typed settings in the sharing config lexicon and existing Settings sharing section. Inherit provider defaults dynamically when request-specific external switches are unset. Publish typed lifecycle events for Files Sharing Activity and `admin_audit`, using stable event identities. Use explicitly opted-in aggregate OpenMetrics instrumentation with bounded decision-time histograms for median estimation and an internal-link outcome counter.

**Rationale.** Existing config, mail, background jobs, notification manager and metrics providers supply the integration patterns. Record internal-link opens and final dead ends once per navigation, including subsequent redirects in the same count. Aggregate requester type, completed decision channel, auto-approval and time to decision without identity labels. Validate the PRD funnel with consented measurements and the usability goals in separate studies.

**Alternatives considered.** An analytics SDK would add a dependency and transmit more data than required. Provider-event monitoring alone cannot distinguish request decisions from normal sharing.
