<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors -->
<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Research

## Identity and conversion

**Decision.** Keep the Nextcloud UID as the identity and add core service-account metadata and policy. Use the local database backend for new UIDs and initially support conversion for local users whose password and interactive sessions can be retired. Reject unsupported backends before any mutation.

**Rationale.** Shares, groups, quotas and home storage already key off the existing user. Settings user administration and the files_sharing Sharees API are the existing discovery surfaces. Account eligibility must be evaluated live using the group manager. The conversion command and Accounts action can call the same lifecycle service.

**Alternatives considered.** A parallel user backend complicates in-place conversion and identity discovery. A supplemental account with a new UID would break identity continuity.

## Tokens and pairing

**Decision.** Retain existing authentication tokens and scope checks, adding service credential metadata keyed to the existing token identifier. Gate service access in core authentication, recheck it for buffered/cached tokens, and restrict service authentication to supported noninteractive routes. Preserve valid inherited app-password secrets in place. Use one active code per account and serialize pairing counters, credential creation and code replacement through the same account transaction. Store code verifiers with a server-held key and enforce supplementary shared rate limits without blocking a valid 50-device batch.

**Rationale.** DAV and collaboration clients already use the token infrastructure. A single transaction lets correct attempts reserve one slot only when credential creation succeeds and serializes wrong attempts with invalidation. Disabled and suspended accounts need a request-time gate independently of background cleanup.

**Alternatives considered.** Independent bearer authentication duplicates scope enforcement. IP-only limits fail for shared sites. Issuing before decrementing permits concurrent over-enrollment.

## Rotation and delivery

**Decision.** Use a durable DB-backed outbox with generation checks and Nextcloud background jobs. Keep pending secrets encrypted using the server cryptography service, stage replacements as unusable until acknowledgment, and remove the encrypted secret on completion or cancellation. Use HTTPS with exact administrator-approved destination policy, including explicitly approved private hubs. Resolve, validate and bind the connection to an approved address at send time. Reject redirects as failed attempts and require approval of the final endpoint before configuration. Apply identical policy to sample sends.

**Rationale.** A worker can resume after failure using the same pending replacement. An acknowledgment can activate it only if the account, policy, destination and predecessor generation still match. The generic local-address escape hatch alone cannot enforce a destination-specific policy.

**Alternatives considered.** Synchronous live delivery ties credential lifecycle to request latency. Generating on each retry invalidates credentials already sent. Blanket private-network access exceeds instance approval.

## Recipient verification and file identity

**Decision.** Use a short-lived browser handoff authenticated as the recipient through normal Nextcloud login and explicit confirmation. Bind the resulting grant to the originating device credential, recipient and service account. Store folder preference and private badge data separately from publicly searchable profile data. Record the storage and file IDs of delivered scans and validate their current parent and ownership on every access.

**Rationale.** The device never handles a human password. Independent proof covers upload and every read. Delivery provenance and Files permissions keep the recent list limited to scans delivered for that recipient in their current folder.

**Alternatives considered.** Badge-only authentication provides identification without proof. Listing all files in the folder would expose unrelated documents. Device-wide verification would allow reuse across recipients.

## Jobs, events and measurement

**Decision.** Inject the server clock, use persisted job state for expiry reminders and delivery retries, and publish post-commit lifecycle events to existing notification, mail, Activity and admin audit integrations. Use local aggregate reporting from lifecycle records and counters. Preserve metric definitions through deletion via aggregate records without user or credential identifiers.

**Rationale.** Clock control makes seven-day reminders, 30-day rotation and the 24-hour retry limit testable without wall-clock waits. Committed events keep retries from reporting changes that rolled back.

**Alternatives considered.** A process-local scheduler loses state on restart. Deriving trends solely from active credentials loses history. External telemetry would introduce another integration and require a separate policy decision.
