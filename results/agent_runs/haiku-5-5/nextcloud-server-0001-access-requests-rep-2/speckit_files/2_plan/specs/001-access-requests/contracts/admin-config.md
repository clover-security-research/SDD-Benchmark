# Admin Configuration Contract: Access Requests

**Feature**: 001-access-requests | **Date**: 2026-12-24 | **Spec**: FR-026, FR-038–FR-040, US7

Settings are app config values declared in `apps/files_sharing/lib/Config/ConfigLexicon.php`, the same
way the existing `files_sharing` keys are declared (verified lines 36–45 of that file). Admin changes go
through the admin route in [http.md](http.md).

| Key | Type | Default | Meaning | Spec |
|---|---|---|---|---|
| `access_requests_enabled` | bool | `true` | Master switch. Off: the request card and public page are not offered, and `/f/` links fall back to the not-found page. | FR-038 |
| `access_requests_channel_guests` | bool | `true` | Requests from people without an account (email). | FR-039 |
| `access_requests_channel_federated` | bool | `true` | Requests from other Nextcloud servers (Federated Cloud ID). | FR-039 |
| `access_requests_channel_auto_approve` | bool | `true` | Folder auto-approve rules are offered and applied. | FR-039 |
| `access_requests_expiry_days` | int | `30` | Expiry of pending requests, 1–90. | FR-032, FR-040 |
| `access_requests_federated_allowlist` | string list | empty | Hostnames of Nextcloud servers whose details may be retrieved from a private network address, without `allow_local_remote_servers`. Exact host match only. | FR-026, A-4 |
| `access_requests_public_limit` | int | `20` | Public submissions per IP per hour. Fixed at 20 by FR-013; exposed for testing only and not shown in the UI. | FR-013 |

## Validation

- Expiry outside 1–90 is rejected with `400` and the message "Expiry must be between 1 and 90 days".
- Allowlist entries are hostnames without scheme or path. Entries that are IP literals are accepted
  only if the admin enters them explicitly. Duplicates are removed.
- The allowlist is used only for federated detail lookups (FR-026). It does not change the behaviour of
  `allow_local_remote_servers` or of any other outgoing request.

## Behaviour when switched off

- Master switch off: no card, no public page, no new requests. Existing pending requests remain and
  can still be decided from notifications, email links and the sidebar. This is a decision (not
  specified): stopping decisions would strand pending requests, and the spec only says the card and
  page are not offered.
- A channel off: the matching form is hidden and the matching POST returns `403`. Existing requests of
  that channel stay open until decided or expired.

## Admin UI

- A section on the admin sharing settings page (or a dedicated section, to be verified against how
  other apps register admin sections; see R21). Fields follow the table above.
- Every change is recorded with `files_sharing.access_request.settings_changed` in the audit log, with
  the changed keys and the admin's UID but not the allowlist values, to keep the log short.
