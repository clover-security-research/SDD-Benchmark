<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->
# Phase 0 research

## Local identity and conversion

**Decision** Keep the UID in the database backend. Extend lib/private/User/Database.php with passwordless creation and an explicit non-verifying password marker. Gate password writes, Session.php, login flows, remembered sessions and LostController on service status even during suspension.

**Rationale** Existing shares, storage, group relations and quota follow the UID. Preflight local backend, eligible owners, interactive session invalidation and password-dependent storage (including encryption) before mutation. Abort unsupported cases atomically with an actionable reason. Preserve permanent app passwords by clearing embedded user password data without changing token lookup keys. Verify against encrypted-storage fixtures before rollout.

**Alternatives considered** A separate backend requires migrating ownership. A random login password leaves password reset paths open.

## Authentication and clocks

**Decision** Extend lib/private/Authentication/Token/PublicKeyTokenProvider.php and TokenCleanupJob. Check the current inventory pointer, service state and deadline even on cached authentication. Preserve expired renewable rows. Use TokenScopes::updateScope with grantable apps for the target and Files TokenScopes constants. Inject ITimeFactory.

**Rationale** Missing scopes mean full access. Empty or malformed grants must never expand. Existing AppPasswordController rotation requires the caller's secret. Scheduled delivery instead prepares a passwordless provider row blocked until promotion.

**Alternatives considered** Storing every active plaintext credential or applying expiry solely in cron would compromise confidentiality or precise cutoffs.

## Authority and pairing

**Decision** Use section delegation from apps/settings, with a separate domain permission check for each operation. Resolve current group membership and eligibility on demand. Serialize writes with IDBConnection transactions and conditional revision updates. Use ISecureRandom and a keyed verifier bound to code ID.

**Rationale** Shared networks cannot identify a code. Database affected-row checks coordinate all web workers and make allocation and issuance atomic.

**Alternatives considered** IP-only counters couple devices. Cached manager lists outlive membership changes.

## Delivery

**Decision** Follow apps/webhook_listeners background jobs with a nonparallel TimedJob dispatcher and bounded QueuedJob workers. Use IClientService with automatic redirects disabled. Require verified HTTPS and instance-approved origins per hop. Permit private addresses only for explicitly trusted hosts and networks, with checked DNS results pinned to the connection. Maintain a single ten-second deadline.

**Rationale** Redirects and DNS changes need the same checks as registration. Store retry material encrypted with server ICrypto and keep only opaque IDs in jobs.

**Alternatives considered** Global local-address permission is too broad. Fresh secrets on each retry make lost acknowledgements ambiguous.

## Recipients and evidence

**Decision** Use a private indexed badge field, Files settings folder ID, IRootFolder and IPreview. Use typed events with Activity providers, admin_audit listeners, notification manager and mailer. Compute counters locally.

**Rationale** Current node ancestry survives renames and detects moves. Existing Activity streams support distinct audiences. A durable event ID allows deduplication across job retries.

**Alternatives considered** Public profile search exposes identifiers. General DAV access to recipient homes exceeds the scanner's authority. Remote analytics would transmit unnecessary data.
