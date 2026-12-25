<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Phase 0 decisions

## Identity and authority

**Decision** Keep a local database UID and add a core service marker. Extend lib/private/User/Database.php with a passwordless creation/conversion path using an invalid hash sentinel and explicit password guards. Preserve user lifecycle events. Use the delegated settings pattern in apps/settings/lib/Controller/UsersController.php for the directory and assignments. Resolve operational rights separately.

**Rationale** The current createUser hashes a required password. Core must enforce restrictions even when settings UI is unavailable. Existing UID references preserve quotas, group relations and shares.

**Alternatives considered** A separate backend requires migrating identity references. A random working password leaves password authentication possible.

## Authentication and scope

**Decision** Retain the provider and TokenScopes blob. Add a service-only read-only restriction to the Files grant, applied as a read permission mask on every mount including shares, plus pre-dispatch denial of mutating DAV and API operations. Expose effective read-only access in inventory. Reject incompatible grants and fail closed on malformed scopes.

**Rationale** lib/private/Authentication/Token/TokenScopes.php requires both Files grants and explicitly lacks mount masking. A read-only backup must never inherit write through another endpoint.

**Alternatives considered** Relaxing global validation changes ordinary clients. Hiding controls leaves filesystem writes available.

## Rotation and pairing

**Decision** Use core/Controller/AppPasswordController.php for self-rotation. Stage a separate passwordless provider token for scheduled delivery. Bind retries to one encrypted candidate and one destination revision. Serialize pairing with conditional database updates and a transaction covering issuance.

**Rationale** PublicKeyTokenProvider::rotate needs the old plaintext secret. Workers lack it. Provider caches require a fresh inventory and current provider hash check on each request. Database revisions survive multiple web workers.

**Alternatives considered** Saving active secrets for cron violates one-time disclosure. IP quotas penalize shared sites. Process locks cannot enforce a cluster-wide limit.

## Delivery and recipient privacy

**Decision** Use the server HTTP client with manual redirects and administrator-approved destinations. Use private profile data with exact badge lookup and recipient-owned folder node IDs. Require unrestricted tokens for destination control and enforce effective Files grants for scans.

**Rationale** Destination changes affect every job. An unrestricted integration is trusted with that authority. Folder IDs survive renames and allow ownership checks. Recheck access on each request.

**Alternatives considered** Automatic redirects skip per-hop approval. Directory search exposes badges. A stored path can silently target a replacement folder.
