# Contract: Load-Time Plugin Verification

**Feature**: `001-plugin-hub-catalog` | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) (D1, D2, D4)

This contract defines what the plugin loader checks before any plugin starts, for each trust path. It extends `pkg/plugins/manager/signature` and `pkg/plugins/manager/signature/authorizer.go`. The public-signed path is unchanged (FR-016).

## Trust paths

| Path | Who | Key source | Extra conditions |
| ---- | --- | ---------- | ---------------- |
| Public-signed | `grafana` or `commercial` level | Grafana published keys (`plugin.publickeys`) | Unchanged from current behaviour. |
| Account-signed (private) | `private` level | Account keyring, `kind = account`, `lifecycle = active` (or `retired` for already-installed copies) | Origin must match a manifest `rootUrls` entry. |
| Designated internal | Unsigned, or signature not valid | None | Plugin ID is in the account's internal designation list. Audited on every load. |

A plugin takes exactly one path. A plugin whose manifest declares private signing but cannot pass the private path is rejected. It does not fall through to the unsigned path, even when `allow_loading_unsigned_plugins` lists it (FR-018).

## Account-signed checks

Run in order. Stop at the first failure and report its reason.

1. **Key lookup**: the manifest `keyId` is looked up in the account keyring.
   - Not found: reject. Reason: `key_not_in_keyring`, naming the `keyId` (User Story 3 scenario 2).
   - Found, `retired`, and the install or update is new: reject. Reason: `key_retired`, naming the `keyId` (spec edge case).
   - Found, `retired`, and the plugin is already installed: continue (FR-022).
   - Found, `active`: continue.
2. **Detached signature**: the clearsign block is verified with the key over the manifest's file list.
   - Failure: reject. Reason: `signature_invalid`.
3. **File hashes**: each file on disk is checked against `manifest.files`.
   - Mismatch: `modified`. Reason: `files_modified` naming the first mismatched file.
   - Missing file: `files_missing`.
4. **Origin**: the instance root URL (or the origin the plugin was installed from) must match one entry in `manifest.rootUrls` using the existing `urlMatch` rules.
   - No match: reject. Reason: `origin_mismatch`, stating the instance origin and the manifest root URLs (spec edge case).

Success: the plugin loads with signature status `valid`.

## Designated internal checks

1. The plugin ID must be in the account's internal designation list (FR-019). If not: reject. Reason: `not_designated`.
2. If the plugin has a valid account or public signature, it loads through that path, and the audit trail records a signed load (spec edge case). Otherwise it loads unsigned.
3. Every load on this path writes an audit event `internal_load` with the plugin ID, version, and time (FR-019).

Status: `internal`, as in `SignatureStatusInternal`.

## Unsigned, not designated

Reject, even when the global `allow_loading_unsigned_plugins` setting is off or on for other plugins (FR-018, User Story 3 scenario 5). Reason: `unsigned_not_allowed`.

## Installed-copy rules

- A loaded plugin that is revoked is flagged for stack admins. It is not removed (FR-006).
- Verification at load time uses the keyring state at that moment. A retired key does not stop an already-installed plugin (FR-022).

## Failure reporting

Every rejection produces:

- A reason code from the list above (stable, machine-readable).
- A human-readable message for the admin, naming the specific check.
- A log line at warning level, without secret values or key material.

The reason is shown in the install result (`signature_invalid` and related codes in `catalog-api.md`) and in the stack installation's `failed` state.

## Install-time versus load-time

- **Install time**: the same checks run on the staged archive before it is moved into place. A failure leaves the prior state unchanged (FR-015).
- **Load time**: the loader re-runs the checks for every plugin it loads, including installed copies. This is the guarantee in FR-009 and FR-018 that holds even if the staged check passed.

## Test matrix (feeds SC-001)

| Case | Expected | Reason |
| ---- | -------- | ------ |
| Valid private build, key active, origin matches | Loads | n/a |
| Tampered file after signing | Rejected | `files_modified` |
| Signature from a different key | Rejected | `signature_invalid` |
| Key ID not in keyring | Rejected | `key_not_in_keyring` |
| Key retired, new install | Rejected | `key_retired` |
| Key retired, already installed | Loads | n/a |
| Origin not in rootUrls | Rejected | `origin_mismatch` |
| Unsigned, designated | Loads, audited | n/a |
| Unsigned, not designated, global unsigned on | Rejected | `unsigned_not_allowed` |
| Public-signed, unchanged | Loads | n/a |
| Designated plugin later validly signed | Loads signed, audited | n/a |
