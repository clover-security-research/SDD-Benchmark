<!--
  SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
  SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Research — Service Accounts

## Identity, authorization and routing

**Decision.** Extend the local user identity with a service-account record keyed by the existing UID. Keep token validation and rotation in the existing core stack. Use versioned OCS endpoints and the existing Settings UI, sharing providers and OCC command registration.

**Rationale.** `lib/private/User/Session.php`, `lib/private/Authentication/Token/PublicKeyTokenProvider.php` and `core/Controller/AppPasswordController.php` establish the authentication and rotation conventions. Keeping the UID preserves ownership, permissions, memberships and DAV paths. Apply the service-account guard to persisted sessions and token auth, and refuse all interactive completion paths including browser, client enrollment and password reset. Route write operations through one server-side authorization service. Model delegation as a separate existing delegated-settings permission. Group eligibility and membership authority are independent checks.

**Alternatives considered.** A new user backend would complicate UID-preserving conversion. A dashboard-only access check would leave other entry points unguarded. A new authentication protocol would duplicate the DAV and client token stack.

## Conversion and encryption

**Decision.** Inventory eligible permanent app passwords in place, preserve their IDs, scopes and earlier expiry, and invalidate interactive sessions and pending enrollments. Preflight the complete conversion before changing authentication state. A local account convertible under the existing key/storage configuration must keep access to its files and keys. Block conversion with actionable remediation when a password-bound encryption configuration cannot preserve access safely. Verify encrypted-file access before declaring conversion support for each configuration.

**Rationale.** Local password credentials, token material and encryption hooks are distinct. Preserve required keys through supported Nextcloud key operations, and remove interactive password usability without invoking a credential reset flow that would discard eligible tokens. Serialize conversion and token issuance for the UID.

**Alternatives considered.** Copying files to a second UID would break ownership and existing shares. Bulk token invalidation would break backup jobs.

## Pairing and concurrency

**Decision.** Use a zero-padded six-digit code, keyed verifier and one active generation per account. Commit place consumption and token insertion together using DBAL transactions and conditional updates. Use the existing brute-force infrastructure alongside code-local counters and short-lived account and cross-account controls. Shared address signals can increase throttling while the legitimate 50-device cohort remains admissible.

**Rationale.** Account-local serialization works across workers and supported databases. A persistent code generation fences replacement and concurrent checks. `lib/private/Security/Bruteforce/` provides shared backends and request throttling. Keep unknown, incorrect and unavailable code responses generic.

**Alternatives considered.** In-memory counters lose correctness across processes. A shared-address-only cap would block installers behind NAT.

## Delivery and rotation

**Decision.** Separate management permission from normal device scopes. Use explicit instance approval and verification of normalized HTTPS destinations, including approved private hubs. Disable automatic redirects and follow only bounded, individually verified and approved HTTPS hops. Pin the connected address to an approved, validated resolution while preserving TLS hostname verification. Recheck approval and destination revision before attempts and acknowledgment. Cancellation blocks new sends and credential use immediately. An already dispatched request may finish, with its staged secret invalidated and its acknowledgment unable to promote it.

**Rationale.** `lib/private/Http/Client/` and `OCP\Http\Client\IClientService` supply the HTTP stack. `apps/webhook_listeners/lib/BackgroundJobs/WebhookCall.php` supplies a job integration example. Use narrow private-network authorization per approved destination. Timed jobs discover due work with indexed queries, short DB leases and generation checks. Persist one encrypted pending secret through retries, reference work by ID, and keep a stable delivery ID for deduplication. The new credential is eligible upon committed staging so a destination can use it immediately. Cancel and invalidate it on terminal failure or stale generation. A successful acknowledgment retires the old generation. Use bounded fail-closed response sanitization and retain only demonstrably safe content.

**Alternatives considered.** Global private-network access would broaden outbound permissions. Generating a fresh replacement per retry would produce several candidate credentials. Holding a database transaction over the HTTP request would couple server availability to hub latency.

## Scan recipient verification and file identity

**Decision.** A paired device initiates a short-lived challenge bound to its token and account. The recipient opens a verification URL or QR code on a trusted personal browser and confirms using existing Nextcloud sign-in and MFA policy. Completion requires the authenticated UID to match the resolved eligible recipient. The resulting short-lived device session is scoped to that recipient, service account and token generation.

**Rationale.** A private badge is an identifier. Browser confirmation uses Nextcloud identity without handling human passwords on shared copiers. Use the existing user folder and preview services with explicit per-request authorization. Resolve historical deliveries by file identity and current folder membership so unrelated files, stale moves and prior recipients are excluded.

**Alternatives considered.** Badge-only confirmation cannot establish identity. Requesting a Nextcloud password at the copier exposes the human credential to the device.

## Notifications, audit and rollout

**Decision.** Publish typed post-commit lifecycle events, use existing notification and mail adapters, integrate Activity and optional `admin_audit`, and record aggregate rollout data with content-free fields. Dedupe reminders by credential and term, and terminal delivery and orphan events by transition. Keep destinations, credentials and badge identifiers out of generic log context. Count account origins, active credential origins, elapsed time to first pairing, acknowledged and failed rotations, automatic versus other rotations, successful scan deliveries and authorized reprint retrievals. Report instance-local aggregates and ratios without exporting event identifiers. Use successful reprint retrieval as the server-observable usage measure.

**Rationale.** `apps/settings/lib/Activity/Provider.php`, `apps/files_reminders/lib/Notification/Notifier.php` and `apps/admin_audit/lib/AppInfo/Application.php` exemplify repository conventions. Use persisted pending notification work for retryable lifecycle notifications.

**Alternatives considered.** Emitting before commit risks reporting rolled-back changes. Raw HTTP response and request logging could disclose credentials.
