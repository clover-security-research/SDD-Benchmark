<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Phase 0 research

## Identity and authorization

**Decision** Keep local database users and classify them with a core record. Add an internal passwordless creation and conversion path to lib/private/User/Database.php using an unusable password marker and explicit checks on verification and writes. Preserve normal creation events and quota initialization. Use the delegated settings pattern in apps/settings/lib/Settings/Admin/Users.php for administration.

**Rationale** Existing UID-based storage, groups and shares survive conversion. Delegation controls entry to specific actions. Effective management requires live user, group and policy resolution. Prevent service principals from exercising human administrative privileges even through inherited memberships.

**Alternatives considered** A new backend complicates UID continuity. A random password still leaves a password. Group snapshots go stale.

## Credentials

**Decision** Reuse lib/private/Authentication/Token, including TokenScopes::updateScope and GrantableApps evaluated for the service user. Keep renewable deadlines in inventory and exempt linked rows from generic expiry and inactivity removal while managed. Check deadlines on every use. Preserve earlier provider deadlines during import in inventory before clearing provider expiry.

**Rationale** PublicKeyTokenMapper cleanup can physically remove expired rows. PublicKeyTokenProvider::rotate requires the old secret and keeps the row ID. Client rotation can supply it. Scheduled jobs need a second passwordless provider row and encrypted retry payload.

**Alternatives considered** Storing original secrets for rotation increases exposure. Immediate replacement breaks clients during outages. Never widen malformed or legacy filesystem restrictions.

## Concurrency and delivery

**Decision** Use transactional versioned updates through IDBConnection and bounded retries on contention, with a durable per-token delivery record. Use the server HTTP client with local access enabled only for this receiver, verified TLS, manual redirects and one total deadline. Permit explicitly configured HTTP for internal hubs with a clear plaintext warning. Restrict redirects to the same origin and reject userinfo, fragments and non-HTTP schemes.

**Rationale** Shared NAT rules cannot count mistakes per invitation. A process lock cannot coordinate multiple workers. A receiver may acknowledge after a timeout, so retries reuse a delivery ID and payload.

**Alternatives considered** Global local-address exceptions affect unrelated requests. Unrestricted redirects send credentials beyond the configured trust boundary.

## Files and client surfaces

**Decision** Use recipient-root folder IDs, existing Files preview and stream services and the Files read/write grants in apps/files/lib/TokenScopes.php. Use the existing sharee controller and shared Vue picker for discovery. Store badge privately outside public profile search.

**Rationale** Folder IDs survive renames. The spec explicitly trusts enabled devices with existing files. Badge and username are selectors only.

**Alternatives considered** A separate scan store loses ordinary Files behavior. Path fallback can misdeliver documents. A new grant vocabulary conflicts with existing scopes.
