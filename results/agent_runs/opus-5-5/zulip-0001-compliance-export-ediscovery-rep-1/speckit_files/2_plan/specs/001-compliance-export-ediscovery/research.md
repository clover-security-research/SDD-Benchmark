# Research: Compliance Export & eDiscovery

**Feature**: `001-compliance-export-ediscovery` | **Date**: 2026-11-24 | **Spec**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

This document resolves every open technical question raised while filling
the plan's Technical Context. Each entry gives the decision, why it was
chosen, and what else was considered. Nobody was available to answer
questions during planning, so every choice below was made by the
planner. Entries marked **[confirm]** are the ones most worth checking
with Zulip maintainers, legal, and security reviewers before
implementation starts (AGENTS.md "When to Pause and Discuss": this work
is security-sensitive, needs migrations, and touches several
subsystems).

The codebase facts these decisions rely on were checked against the
checkout at `3ed5a54415` (`ZULIP_VERSION = "14.0-dev+git"`,
`API_FEATURE_LEVEL = 526`).

---

## R1. Where compliance code lives

**Decision**: Put compliance code in new modules that follow Zulip's
existing layering:

- `zerver/models/compliance.py`: models (re-exported from `zerver/models/__init__.py`).
- `zerver/lib/compliance/`: a package for the larger pieces of logic
  (`access.py`, `holds.py`, `scope.py`, `exporter.py`, `bundle_crypto.py`,
  `delivery.py`, `network.py`, `audit.py`, `credentials.py`).
- `zerver/actions/compliance.py`: `do_*` functions that change state and
  write audit entries.
- `zerver/views/compliance.py`: REST endpoints.
- `zerver/worker/compliance_exports.py`: queue worker.
- `zerver/management/commands/`: maintenance and server-administrator commands.

**Rationale**: This matches how existing features are split
(`zerver/models/*.py`, `zerver/actions/*.py`, `zerver/views/*.py`). A
package under `zerver/lib/` keeps the export code out of
`zerver/lib/export.py`, which is already 3,289 lines long.

**Alternatives considered**: A new Django app such as `compliance/`.
Rejected because every other realm feature lives in `zerver`, and a
separate app would make the hooks into retention, deletion, and
user-role code harder to follow. Extending `zerver/lib/export.py` in
place was also rejected (see R8).

---

## R2. Server-level enablement (FR-001, FR-017)

**Decision**: Add a new server setting `COMPLIANCE_EXPORTS_ENABLED = False`
in `zproject/default_settings.py`, documented in
`zproject/prod_settings_template.py`. When it is `False`:

- Every `/compliance/*` endpoint returns the same error a feature
  disabled on the server returns. The view decorator checks the setting
  first.
- `can_manage_compliance_group` is left out of `realm_*` fields in
  `/register` and of the web settings UI. `PATCH /realm` rejects it.
- Hold **enforcement** (R5) does not check the setting. It depends only
  on `LegalHold` rows existing, so turning the feature off never
  releases holds (FR-017).

**Rationale**: Zulip's pattern for optional server features is a
setting in `default_settings.py` (compare `BILLING_ENABLED` and
`S3_EXPORT_BUCKET`). Zulip Cloud can enable it per server and use plan
checks for business gating, which the spec leaves out of scope.

**Alternatives considered**: A per-realm flag that only server
administrators can set, through a `manage.py` command. This was deferred
because nothing in the spec needs per-realm gating beyond the
owner-controlled permission. It can be added later without changing the
API.

---

## R3. The compliance permission setting (FR-002 to FR-007, FR-061) **[confirm]**

**Facts**: Realm permissions are group-based settings declared in
`Realm.REALM_PERMISSION_GROUP_SETTINGS` (`zerver/models/realms.py`) and
validated by `GroupPermissionSetting` (`zerver/lib/types.py`) and by
`check_setting_configuration_for_system_groups` /
`access_user_group_for_setting` (`zerver/lib/user_groups.py`). The value
of a setting is either a named group (system or user-defined) or an
*anonymous* group with `direct_members` and `direct_subgroups`. Some
settings are owner-only, enforced in `update_realm`
(`zerver/views/realm.py`, the `can_manage_billing_group` /
`can_manage_all_groups` block).

**Problem**: FR-003 says only owners may change who holds the
permission, including through group membership. If the setting could
point to a named user-defined group, or to an anonymous group with
subgroups, then anyone allowed to manage that group's membership could
grant compliance access. That is often non-owners: the members of
`can_manage_group` or `can_add_members_group`, or the group itself.

**Decision**: Add `Realm.can_manage_compliance_group` with:

```python
can_manage_compliance_group=GroupPermissionSetting(
    allow_nobody_group=True,
    allow_everyone_group=False,
    default_group_name=SystemGroups.NOBODY,
    allowed_system_groups=[SystemGroups.NOBODY],
    allow_user_defined_groups=False,      # new option
    allow_anonymous_group_subgroups=False, # new option
    allowed_member_roles=HUMAN_NON_GUEST_ROLES, # new option, checked for direct members
)
```

Allowed values are therefore `role:nobody` or an anonymous group whose
members are listed users with no subgroups. Each listed user must be
an active, human (non-bot), non-guest account. Anonymous groups are only
changed through `PATCH /realm`, and the setting is owner-only there.
Owners are therefore the only people who can change membership, which
satisfies FR-003 directly. The new `GroupPermissionSetting` fields
default to today's behavior, so no existing setting changes. The web
group-setting pill widget gets a matching per-setting option to offer
only users, with no groups.

- **Owner-only**: Add `can_manage_compliance_group` to the
  `OrganizationOwnerRequiredError` block in `update_realm` (FR-003,
  US1-AS3/AS4).
- **No implicit owner access (FR-006)**: The access check is
  `user_has_permission_for_group_setting(realm.can_manage_compliance_group, user, ...)`
  plus `not user.is_bot and not user.is_guest and user.is_active`, with
  no `is_realm_owner` shortcut. That differs from many other settings,
  where administrators pass implicitly.
- **Default**: `role:nobody`, applied by a data migration to existing
  realms and at realm creation (FR-002).
- **Display (FR-061)**: The setting goes through the normal realm
  settings path (`/register`, `realm` `update_dict` events), so every
  member sees it the same way they see other permission settings.
- **Revocation (FR-007)**: Access is checked against current membership
  on every request, and credentials are checked against their creator's
  current access on every use (R10). Revocation is therefore immediate
  without any cache invalidation. In addition, hooks in
  `do_change_realm_permission_group_setting`, `do_change_user_role`
  (a change to guest), and `do_deactivate_user` permanently revoke that
  user's compliance credentials and suspend their schedules, and audit
  both. That way, granting the permission again does not quietly bring
  back old credentials.
- **Grant and revoke audit**: When the setting changes, compare the old
  and new member sets and write one `COMPLIANCE_PERMISSION_GRANTED` or
  `_REVOKED` compliance audit entry per user who was added or removed,
  plus the usual `REALM_PROPERTY_CHANGED` `RealmAuditLog` row.

**Alternatives considered**:
- *Allow any group, but require owner permission to edit any group that
  grants compliance.* This would need checks in every user-group
  membership action and in nested-subgroup paths, which is fragile and
  easy to bypass in future code. Rejected.
- *Use a system role only (`require_system_group`).* This cannot name
  individual people, and an "owners" choice would break separation of
  duties. Rejected.
- *A boolean field on `UserProfile`.* That does not match how Zulip
  models permissions, and it would need its own events and UI. Rejected.

---

## R4. Holds: what is preserved (FR-011, Assumptions)

**Decision**: A custodian under an active hold has these messages
preserved:

1. Messages whose `sender_id` is the custodian.
2. Messages whose `recipient_id` is the custodian's personal recipient
   (1:1 DMs to them).
3. Messages whose `recipient_id` is a `DIRECT_MESSAGE_GROUP` recipient
   that the custodian has a `Subscription` row for (group DMs, and 1:1
   DMs stored as direct message groups).

Along with each preserved message, the following are preserved: its
`ArchivedUserMessage`, `ArchivedReaction`, and `ArchivedSubMessage` rows,
the `edit_history` in its row, and its `ArchivedAttachment` links and
files.

The helper `zerver/lib/compliance/holds.py:get_held_message_predicate(realm)`
builds this as one SQL condition from two sets: active held user IDs and
held recipient IDs. Every enforcement point uses that same helper, so
there is only one definition of "held".

**Rationale**: This is exactly the scope the spec states in its
Assumptions. Recipient-based matching uses indexes that already exist on
`zerver_message` and `zerver_archivedmessage`
(`realm_id, sender_id, recipient_id`).

---

## R5. Holds: how preservation is enforced (FR-012, FR-013, FR-016, SC-002) **[confirm]**

**Facts** (`zerver/lib/retention.py`, `zerver/models/messages.py`):
- Every user-facing deletion, as well as retention-policy expiry, *moves*
  rows into `Archived*` tables linked to an `ArchiveTransaction`.
  This covers `do_delete_messages`, deleting a topic,
  `do_delete_messages_by_sender`, `archive_messages`, and the realm or
  user scrub paths, all of which go through `move_messages_to_archive`
  or `run_archiving`. Deleted content then vanishes from all views,
  which is the behavior FR-013 requires.
- Data is only destroyed permanently in these places:
  (a) `clean_archived_data()`, which deletes `ArchiveTransaction` rows
  older than `ARCHIVED_DATA_VACUUMING_DELAY_DAYS` where
  `protect_from_deletion=False`, and cascades to the `Archived*` rows;
  (b) `do_delete_old_unclaimed_attachments()`;
  (c) `do_delete_all_realm_attachments()`, `do_delete_realm()`, and
  `do_scrub_realm()`;
  (d) `do_delete_user_core()`, which overwrites identity and archives
  messages.
- `ArchiveTransaction.protect_from_deletion` already exists. Nothing
  currently sets it.

**Decision**: Keep the deletion user experience exactly as it is today,
and protect held data at the permanent-removal points:

1. **`clean_archived_data()`**: Before each block of transactions is
   deleted, call `holds.preserve_held_archived_messages(transaction_ids)`.
   For every realm with active holds, this moves the held
   `ArchivedMessage` rows in those transactions into a new
   `ArchiveTransaction` that copies the original `timestamp`, `type`,
   and `realm`, and sets `protect_from_deletion=True`. It runs in the
   same database transaction as the delete. Child rows follow
   automatically because they reference `ArchivedMessage`, not the
   transaction. Copying the timestamp and type keeps the deletion time
   and reason available for the export's "deleted/expired" marking
   (FR-023, US3-AS6) without adding columns to `zerver_archivedmessage`.
2. **Hold release, and removing a custodian from a hold**: In
   `do_release_legal_hold` and `do_remove_hold_custodians`, recompute
   the held predicate. Then split each protected transaction in that
   realm: messages that are no longer held move into a new unprotected
   transaction with the *same original timestamp*. The next daily
   `clean_archived_data` run removes them if their normal deadline has
   already passed, and not before (FR-016). Content still covered by
   another hold stays protected (US2-AS7).
3. **Unclaimed attachment cleanup**: `get_old_unclaimed_attachments()`
   gets an extra exclusion. It skips `Attachment` and
   `ArchivedAttachment` rows whose `owner_id` is a held custodian. Files
   attached to preserved archived messages are already kept, because
   they still have a `messages` link.
4. **Account scrub** (`do_delete_user`,
   `do_delete_user_preserving_messages`, the `delete_user` management
   command): These raise `LegalHoldPreservationError` when the user is
   an active custodian (FR-015). The view returns the message "This
   user's data is subject to a preservation requirement and cannot be
   permanently deleted." The attempt writes a
   `SCRUB_BLOCKED_BY_LEGAL_HOLD` compliance audit entry.
   Today the callers are `manage.py delete_user` and the Zulip Cloud
   support panel (`corporate/views/support.py`). No organization
   administrator API scrubs accounts, so in practice the
   "administrator" in US2-AS5 is a server administrator or support
   staff. The guard sits in the action functions, so any future API
   caller inherits it.
5. **Realm-level removal** (`do_scrub_realm`, `do_delete_realm`, the
   support panel's scrub action,
   `scrub_deactivated_realm` / `clean_deactivated_realm_data`,
   `delete_expired_demo_organizations`): These refuse while the realm
   has any active hold. Scheduled cleanups log the skip and try again
   next cycle. The management commands `scrub_realm` and `delete_realm`
   get a `--override-legal-holds` flag for server administrators. When
   used, it writes a `LEGAL_HOLD_OVERRIDDEN` audit entry before
   proceeding (Edge Cases: "explicit override that is logged").
6. **Deactivation and channel archiving** are not blocked. They don't
   destroy messages (Edge Cases).

**Rationale**: This approach keeps every existing deletion code path and
the deletion experience unchanged. It adds no columns to the very large
message tables. It uses an existing protection flag that the vacuum
already respects, with "redundant ... extra safeguard" comments already
in place. Tests can cover each path in the FR-012 list, which is what
SC-002 requires.

**Alternatives considered**:
- *Refuse the deletion itself for held content.* This would show users
  that a hold exists, which FR-013 and FR-014 forbid. Rejected.
- *Mark the whole `ArchiveTransaction` as protected at archive time.*
  Transactions mix held and unheld messages, especially retention
  batches. Protecting a whole transaction would keep unheld content
  indefinitely, which is excessive retention and a privacy problem.
  Rejected.
- *Add a per-message `legal_hold_protected` column to
  `ArchivedMessage`.* This would need a migration on a very large table
  and a second protection mechanism next to the existing one. Rejected.
- *Copy held content into a separate compliance store when it is
  deleted.* This duplicates data and needs every deletion path to call
  it, so missing one silently loses data. Rejected in favor of
  protecting the few places where permanent removal happens.

**Known limitations, documented in the help center**:
- A user removing their own reaction from a message that still exists
  deletes that `Reaction` row immediately. This is not a "permanent
  removal of a message", and FR-012's list does not include it, so it
  is not preserved. Reactions on preserved *deleted* messages are kept.
- Editing a held message keeps the earlier content in `edit_history`,
  which is preserved. An attachment removed from a held message by
  editing is protected only through the owner rule (item 3). A file
  uploaded by a non-custodian and then removed by editing a held DM is
  not protected. **[confirm]**: Closing this gap would mean scanning
  `edit_history` for attachment paths during cleanup.

---

## R6. Hold invisibility (FR-014)

**Decision**: Hold models are never serialized outside `/compliance/*`.
No event is sent when holds change. `/register` does not include them.
Hold state is never checked by any code path that changes what users see
(R5 only touches permanent-removal paths). The only time hold state is
revealed is the FR-015 scrub refusal, which only administrators can
trigger. Tests assert that no `send_event_on_commit` call happens during
hold actions, and that a custodian's `/register` payload is identical
with and without a hold.

---

## R7. Export scope computation (FR-020, FR-021, FR-022, US3)

**Decision**: `zerver/lib/compliance/scope.py` computes in-scope message
IDs in SQL, for both the `Message` and `ArchivedMessage` tables. This
covers "preserved" and still-archived messages, as well as anything
deleted within the last `ARCHIVED_DATA_VACUUMING_DELAY_DAYS` even if no
hold existed.

- **Channel messages**: sender ∈ custodians, **or** `date_sent` falls in
  a custodian's *subscription interval* for that channel. Intervals come
  from `RealmAuditLog` `SUBSCRIPTION_CREATED`, `_ACTIVATED`, and
  `_DEACTIVATED` rows, with the current `Subscription` used for intervals
  that are still open. Messages are then limited to `channel_ids` if
  given, and to `[start, end]` inclusive on `date_sent`.
- **DMs** (when `include_direct_messages`): recipient ∈ custodian's
  personal recipient, **or** recipient ∈ the direct message group
  recipients the custodian is subscribed to, **or** sender ∈ custodians
  on a DM. When a channel set is given and DMs were not requested
  explicitly, DMs are left out (US3-AS3). The API default is
  `include_direct_messages=true`, so callers pass `false` to restrict to
  channels.
- **Consent**: No code path reads `allow_private_data_export` or calls
  `get_consented_user_ids` (FR-022).

**Rationale**: Subscription intervals from the audit log reflect *access
periods* exactly (FR-021, the edge case "custodian leaves a private
channel"). `UserMessage` rows are not reliable for this. Soft-deactivated
(long-term idle) users don't receive `UserMessage` rows until they come
back, and public channels' older history has none.

**Alternatives considered**: Defining scope by `UserMessage` /
`ArchivedUserMessage` rows was rejected for the soft-deactivation reason
above. "Every message in every channel the custodian could read" was
rejected because it goes beyond the custodian's access periods.

---

## R8. Bundle format and exporter (FR-023 to FR-028, US3-AS9) **[confirm]**

**Decision**: Write a new scoped exporter, `zerver/lib/compliance/exporter.py`.
It produces a tarball whose top-level layout follows Zulip's import
format (`realm.json`, `messages-NNNNNN.json`, `attachment.json`,
`uploads/`, `records.json`), with a `compliance/` directory added (see
[contracts/bundle-format.md](contracts/bundle-format.md)). Where the
existing export helpers don't depend on realm-wide assumptions
(`write_table_data`, `write_message_partials`, `orjson_stream`,
`floatify_datetime_fields`, the file-copying helpers), the exporter
reuses them. Table selection is its own, built on **field allowlists**:

- **Custodians**: identity, profile, role, custom profile field values,
  `RealmAuditLog` rows about the account (status history), subscription
  history, and group memberships (FR-024).
- **Non-custodian participants**: `id`, `full_name`, `email`, and
  `delivery_email` only (FR-024).
- **Never exported** (FR-025): `password`, `api_key`, `uuid`, TOTP and
  2FA device tables (`otp_*`), `two_factor_*`, sessions, `PushDevice`
  and device tokens, `UserProfile` SSO-related secrets, social-auth
  tokens, every compliance model, and delivery credentials. A test
  serializes a bundle produced from a fixture that sets every one of
  these fields, and asserts that none of the secret values appear
  anywhere in the bundle's bytes.

**Point-in-time consistency** (Edge Cases): The read phase runs inside a
single read-only `REPEATABLE READ` transaction. The snapshot time is
recorded as `snapshot_time` in the manifest. Attachment files are copied
after that transaction. Any file missing at that point becomes a manifest
exception (US3-AS7).

**Exceptions** (FR-026, FR-027): The exporter collects
`{item_type, item_id, reason}` for each in-scope item it could not
export: a missing or unreadable attachment file, a message that fails
to serialize, or a missing avatar. If there is any exception, the final
state is `completed_with_exceptions`.

**Rationale**: `do_export_realm` is built around whole-realm `Config`
trees and consent-based scrubbing. Making it scope-aware would make
already complex code harder to follow for both export types. A separate
exporter with an explicit allowlist is easier to audit for FR-025, and
the security review (SC-008) can examine it on its own.

**Alternatives considered**: (a) Run `do_export_realm` and then filter
its output. That handles secrets by exclusion rather than allowlist, has
no access-period logic, and wastes work on large realms. Rejected.
(b) A custom non-Zulip format such as EDRM XML or PST. This doesn't meet
FR-028. It could be added later as an extra rendering of the same data.

---

## R9. Review-instance import (FR-028, US3-AS9)

**Decision**: Extend `manage.py import` with `--compliance-review`. This
mode:
- accepts the reduced table set that compliance bundles contain;
- rewrites every `delivery_email` to `user{id}@{review-host fake domain}`
  (the original address stays in `compliance/users.json`), so no email
  can reach the original users;
- imports custodians as active accounts with **unusable passwords** and
  **fresh API keys**, and non-custodians as mirror dummies;
- turns off email and push notification settings for every imported user
  and at the realm level, and sets the realm to `invite_required`;
- imports preserved deleted or expired messages as ordinary messages, so
  reviewers can browse them. Their status remains in
  `compliance/message_status.jsonl`, which is the evidentiary record.

Reviewers open a custodian's view by having the review server's
administrator set a password for that account with `manage.py
change_password`, or by using the review server's own SSO. The
procedure is documented in `docs/production/compliance-exports.md`.

**Rationale**: This meets "no credential from the source organization is
usable" and "no outbound notifications", and it reuses
`import_realm.py`.

**Alternatives considered**: Building a separate "review viewer" UI. The
spec puts that out of scope.

---

## R10. Compliance automation credentials (FR-050 to FR-052, US6)

**Facts**: Zulip API auth is HTTP Basic `email:api_key` and is checked by
`validate_api_key` / `access_user_by_api_key` (`zerver/decorator.py`).
`has_api_key_format` requires 32 alphanumeric characters.

**Decision**:
- New model `ComplianceCredential`. The secret is
  `zulipcompliance_<id>_<32 random urlsafe bytes>`, and only its SHA-256
  hash is stored. The plaintext is returned once, on creation.
- New auth decorator `authenticated_compliance_view` in
  `zerver/decorator.py`, used **only** by `/compliance/*` routes. It
  accepts:
  1. the web session (`credential_type="session"`);
  2. the operator's personal API key through the normal `email:api_key`
     Basic auth (`credential_type="api_key"`). This keeps
     `curl`/python-zulip-api usage working, and it is audited;
  3. a compliance credential sent as Basic `email:zulipcompliance_...`
     (`credential_type="compliance_credential"`, with `credential_id`).
- Because the compliance secret doesn't match `has_api_key_format`,
  every non-compliance endpoint rejects it with the existing
  `InvalidAPIKeyFormatError` (FR-050, US6-AS2). A test sends a
  compliance credential to a representative set of normal endpoints,
  plus `/register` and `/events`, and checks each one refuses it.
- On each use the request is refused unless the credential is not
  revoked, not expired, belongs to the request's realm, and its creator
  is active and currently passes the compliance access check (FR-052).
  `last_used` is updated at most once per minute per credential.
- Listing (FR-051): `GET /compliance/credentials` shows the creator,
  `date_created`, `last_used`, and `expires_at`. Operators see their own
  credentials, and owners see every credential in the realm. Revocation
  is `DELETE /compliance/credentials/{id}`, allowed for the creator and
  for owners. Zulip has no general per-user session or credential list,
  so this compliance listing is the "credential listing" that US6-AS3
  refers to. **[confirm]**

**Alternatives considered**: General-purpose scoped API tokens for all
of Zulip. That is a much bigger API design question and out of scope.
Hiding credential use from the audit trail, as PRD §6.6 proposed, was
rejected by the spec (Deviation 1).

---

## R11. Audit trail storage (FR-040 to FR-044, SC-003) **[confirm]**

**Decision**: Add a dedicated append-only model, `ComplianceAuditLog`,
instead of new `RealmAuditLog` event types.

- `RealmAuditLog` rows are included in ordinary realm exports
  (`custom_fetch_realm_audit_logs_for_realm`), and some types are sent
  to the push bouncer. Matter identifiers and custodian lists would then
  leak to owners running a portability export, and possibly off-server.
  A separate table is listed in `NON_EXPORTED_TABLES`.
- Immutability (FR-043): The model's `save()` refuses updates to
  existing rows, and its `delete()` and queryset `update()`/`delete()`
  raise errors outside the realm-deletion cascade. No view, action, or
  management command edits rows. It is not affected by message
  retention. A PostgreSQL trigger that rejects `UPDATE` on
  `zerver_complianceauditlog` is added in the migration as a database
  safeguard (Zulip already uses SQL triggers, for example for full-text
  search).
- FR-041 fields are columns, so they can be filtered and are always
  present: `acting_user` (FK, `SET_NULL`) plus `acting_user_snapshot`
  (id, name, delivery email at that time), `credential_type`,
  `credential_id`, `matter_id`, `scope` (JSON: custodian IDs, start and
  end, channel IDs, include_dms), `destination_identity` (endpoint and
  bucket, or URL host; never secrets), `outcome`, `event_time`, plus
  `event_type` and `extra_data`. A central helper,
  `audit.log_compliance_event(...)`, is the only place rows are created.
  It takes a `ComplianceRequestContext` so that every action records the
  same fields whether it came from a session or a credential (FR-042).
- Polling and listing (`GET` on lists or single objects) are not audited
  (FR-042). `GET /compliance/audit_log` *is* audited as
  `AUDIT_LOG_EXPORTED`, because it is the export path for FR-044.
- The full set of event types is in [data-model.md](data-model.md).

**Alternatives considered**: Reusing `RealmAuditLog` was rejected for the
export and bouncer leak described above. An external append-only log
such as syslog or WORM storage would leave nothing for the product API
to read back, so it is out of scope.

---

## R12. Encrypting bundles at rest (FR-029) **[confirm]**

**Decision**: Bundles are encrypted by the application before they are
written to storage, whether that is local disk or S3.

- New secret `compliance_encryption_key` (32 random bytes, base64), added
  to `scripts/setup/generate_secrets.py`. If it is missing and
  `COMPLIANCE_EXPORTS_ENABLED` is on, the server refuses to start
  exports.
- Envelope scheme: each bundle gets a random 256-bit data key. The
  tarball is encrypted in 1 MiB segments with AES-256-GCM. The nonce is
  a random 7-byte prefix plus a 4-byte segment counter plus a 1-byte
  last-segment flag; this is the standard "STREAM" construction, which
  stops segments from being reordered or the stream from being
  truncated. The data key is wrapped with AES-256-GCM under a key
  derived by HKDF from `compliance_encryption_key` with
  `info=b"zulip-compliance-bundle-v1"`. The wrapped key and the key
  version are stored on the export row.
- Delivery credentials and webhook signing secrets (FR-035) are
  encrypted the same way, under a separate HKDF-derived key
  (`info=b"zulip-compliance-destination-v1"`).
- Uses `cryptography`'s `AESGCM` and `HKDF`. `cryptography` is already a
  dependency and is already used in `zerver/views/auth.py`, so nothing
  new needs to be provisioned.
- Downloads and deliveries decrypt as a stream, segment by segment, so
  operators and customer buckets receive a plain `.tar.gz` plus
  `manifest.json`.

**Rationale**: S3 server-side encryption depends on how the bucket is
configured and does nothing for local-disk installs. Application-level
encryption gives the same guarantee on every backend. Segmented AEAD
means files of any size never need to be held in memory.

**Alternatives considered**: Rely on the storage backend's encryption.
That isn't consistent across backends. Encrypt the whole file with
Fernet. That needs the whole file in memory. Hand the operator the
decryption key. That only pushes the problem onto customer tooling.

---

## R13. Bundle storage, download links, and expiry (FR-029, FR-038, FR-039a)

**Facts**: The existing realm-export download path stores tarballs under
`/user_avatars/exports/...` (local), or uses presigned S3 URLs valid for
**one week** (`zerver/lib/upload/s3.py`, `get_export_tarball_url`).
That is a long-lived bearer URL and does not meet FR-039a.

**Decision**:
- Encrypted bundles go in a private location: local
  `LOCAL_COMPLIANCE_EXPORTS_DIR/<realm_id>/<random>/`
  (**not** served by nginx), or for S3,
  `S3_COMPLIANCE_EXPORT_BUCKET` (a new setting that falls back to
  `S3_EXPORT_BUCKET` under a `compliance/` prefix). New methods on the
  upload backend (`store_compliance_bundle`,
  `open_compliance_bundle_stream`, `delete_compliance_bundle`) keep
  storage access inside `zerver/lib/upload/`.
- `POST /compliance/exports/{id}/download_url` returns a URL of the form
  `{realm.url}/compliance/bundles/{token}`. The token is a
  `django.core.signing.TimestampSigner` value with salt
  `"zulip.compliance.bundle"`, signing `{export_id, realm_id, nonce}`.
  `max_age` is 15 minutes, set by `COMPLIANCE_DOWNLOAD_LINK_MINUTES`
  with a ceiling of 15. Each issuance is audited as `DOWNLOAD_LINK_ISSUED`
  (FR-039a).
- `GET /compliance/bundles/{token}` checks the signature and age, that
  the realm matches the subdomain, that the export is not
  expired/deleted/cancelled, that the feature is enabled, and that the
  user who requested the link is still an operator. It then streams the
  decrypted tarball using `StreamingHttpResponse`, with
  `Cache-Control: no-store` and `Content-Disposition: attachment`.
  `?file=manifest` serves `manifest.json` instead.
- Expiry: `expires_at = completed + COMPLIANCE_EXPORT_RETENTION_DAYS`
  (default 30). The maintenance command deletes expired bundles and sets
  state `expired` (audited). Once delivery has been confirmed, the local
  copy is deleted (Edge Cases). The job row stays, with
  `bundle_available=false`.

**Alternatives considered**: Presigned S3 URLs with a 15-minute expiry.
That works only for S3, and it would serve *ciphertext*. A one-time-use
token stored in the database was considered unnecessary: FR-039a
requires links that are short-lived and tied to one bundle, not
single-use.

---

## R14. Delivery and SSRF protection (FR-030 to FR-036, US5) **[confirm]**

**Facts**: `zerver/lib/outgoing_http.py:OutgoingSession` sends every
outgoing request through the Smokescreen proxy in production. Smokescreen
refuses private, loopback, and link-local addresses at connection time,
re-checking after DNS resolution and redirects. Server administrators
can allow specific internal addresses with `[http_proxy] allow_addresses`
and `allow_ranges` in `/etc/zulip/zulip.conf`
(`puppet/zulip/manifests/smokescreen.pp`).

**Decision**:
- **Transport**: Every delivery goes through Smokescreen. Webhooks use
  `OutgoingSession(role="compliance_webhook", ...)`. S3 uses `boto3`
  with `endpoint_url`, `botocore.config.Config(proxies=...)` pointed at
  the same Smokescreen proxy, `verify=True`, and `https` required
  (FR-033). The dev environment doesn't run
  Smokescreen, so the development-only setting
  `COMPLIANCE_DELIVERY_ALLOW_DEV_LOOPBACK` allows local MinIO and
  webhook receivers there. It is ignored in production. If `[http_proxy] host` is empty (proxy disabled) in
  production, delivery refuses to run and reports "outgoing proxy
  required for compliance delivery". Smokescreen's checks at connection
  time are the only defense that covers DNS changes and redirects, so it
  is required.
- **Application-level pre-check** (defense in depth, and clearer
  errors): `zerver/lib/compliance/network.py:check_delivery_url(url)`
  requires `https`, resolves the host, and rejects the URL if *any*
  resolved address is loopback, link-local, private, multicast,
  reserved, or unspecified, unless that address is covered by the same
  `[http_proxy] allow_addresses`/`allow_ranges` values (read with
  `get_config`). This means the server administrator has one allowlist,
  and organization users cannot extend it (FR-034). It runs when a
  destination is saved (US5-AS4) and again before each delivery attempt.
- **Webhooks**: Redirects are not followed (`allow_redirects=False`).
  The response body is never stored. Only the status code and a short
  generic reason are kept.
- **Webhook signature** (FR-032): `X-Zulip-Compliance-Signature:
  t=<unix>,v1=<hex HMAC-SHA256(secret, f"{t}.{body}")>`. The signing
  secret is generated by the server and returned once when the
  destination is created (it can be rotated). The payload contains the
  job ID, status, manifest summary, and the **authenticated** API URL
  for requesting a download link. It never contains a bearer link
  (Deviation 4). The full format is in
  [contracts/webhook-notice.md](contracts/webhook-notice.md).
- **S3 integrity** (FR-031): The bundle is uploaded with multipart upload
  and the `ChecksumAlgorithm="SHA256"` checksum, then `manifest.json`,
  then `HeadObject` with `ChecksumMode=ENABLED`. Delivery fails if the
  checksum does not match. For S3-compatible stores that don't support
  checksums (some MinIO versions), the delivery falls back to comparing
  size and the stored `x-amz-meta-sha256` metadata, and the audit entry
  records that the fallback was used.
- **Retries** (FR-036): Each `ComplianceDelivery` row tracks
  `attempt_count`, `next_attempt_at`, and `first_attempt_at`. Retries use
  exponential backoff (1m, 2m, 4m, ... capped at 1h) with jitter, until
  `COMPLIANCE_DELIVERY_RETRY_HOURS` (default 24, minimum 24) have passed
  since the first attempt. After that the delivery is `failed` (audited,
  with a reason containing no secrets). The bundle remains downloadable
  until it expires (US5-AS3).
- **Secret hygiene** (FR-035): Secrets are stored only as encrypted
  `BinaryField` values (R12), are never serialized, and are left out of
  the model's `__str__`. `boto3`/`botocore` exceptions are mapped to a
  fixed set of reason codes before they are logged, because botocore
  error strings can include request details. Tests assert that the
  secret values never appear in logs, audit rows, API responses, or
  bundles.

**Alternatives considered**: An application-only IP check with a pinned
connection. That is hard to get right for `boto3` (urllib3 pools and
redirects) and would repeat what Smokescreen already does. Allowing
user-provided webhook secrets was rejected: generating them on the
server guarantees enough entropy.

---

## R15. Job execution, scheduling, and performance (FR-037, SC-004, SC-005)

**Decision**:
- A new queue, `compliance_exports`, with worker
  `zerver/worker/compliance_exports.py` (`@assign_queue("compliance_exports")`).
  The worker handles event types `run_export` and `deliver`. A separate
  queue keeps long compliance jobs from delaying ordinary realm exports
  in `deferred_work_high_latency`. The puppet and supervisor queue lists
  are updated (`puppet/zulip/manifests/app_frontend_base.pp`, the queue
  list in `zerver/worker/queue_processors.py`, and `tools/` scripts that
  list queues).
- One management command, `process_compliance_exports`, run by a
  `zulip::cron` entry every 5 minutes in
  `puppet/zulip/manifests/app_frontend_once.pp`. It:
  - creates jobs for schedules that are due (`SELECT ... FOR UPDATE SKIP
    LOCKED`) and enqueues them;
  - enqueues deliveries that are due;
  - expires bundles that are past `expires_at`;
  - requeues jobs stuck in `running` with no heartbeat for more than
    30 minutes. The worker updates `last_heartbeat` with each progress
    update. The command marks the job `failed` with reason
    `worker_lost`, then retries it once.
- **Cancellation** (Edge Cases): `DELETE` on a running job sets
  `status=cancelled`. The exporter checks the status between chunks,
  stops, and deletes its temporary directory.
- **Schedules**: `cadence ∈ {daily, weekly}`, with `hour_utc` and, for
  weekly, `weekday`. Each run's scope is the schedule's scope with an
  incremental window starting at `last_successful_snapshot_time` (US6-AS4,
  AS5). After a successful run, `last_successful_snapshot_time` is set
  to that run's `snapshot_time`. A run is in scope as "changed" when
  `date_sent > since`, `last_edit_time > since`, or the message was
  archived after `since`. *Limitation*: reactions added or removed on
  older messages don't make that message "changed", because `Reaction`
  has no timestamp. This is documented. Operators can run a full export
  at any time. **[confirm]**
- **Suspension** (US6-AS6): If the schedule owner fails the access check
  when a run is due, the schedule becomes `suspended` and that is
  audited. Any current operator can resume it with `PATCH
  status=active`, which makes them the owner (audited).
- **Performance (SC-004)**: The work is a single process, streaming
  messages in batches of 1,000 using the indexes on
  `(realm_id, sender_id, recipient_id)` and `(realm_id, recipient_id, id)`,
  writing `messages-*.json` partials, then copying attachments in a
  thread pool (`COMPLIANCE_EXPORT_FILE_THREADS`, default 8). The
  existing realm export handles millions of messages per hour, so
  500,000 messages plus attachments within 2 hours is well within reach.
  A management command, `benchmark_compliance_export`, is planned only
  as part of the test plan, not as a shipped feature. Its results are
  recorded in the PR.

---

## R16. API shape and documentation

**Decision**:
- REST endpoints live under `/api/v1/compliance/...`, registered with
  `rest_path` in `zproject/urls.py`, using `@typed_endpoint`, and
  documented in `zerver/openapi/zulip.yaml` with a new "compliance" tag.
  The API changelog entry is made with `tools/create-api-changelog`
  (`api_docs/unmerged.d/ZF-*.md`). OpenAPI `**Changes**` notes use the
  upcoming release in `api_docs/changelog.md` when the change merges.
  That is "Zulip 14.0" today, even though the PRD targets 15.0. The
  merge tooling rewrites it.
- IDs are integers, as everywhere else in Zulip. Authorization is
  checked on every request (Deviation 5). Every lookup goes through
  `access_compliance_<object>(object_id, ctx)`, which filters on
  `realm_id=ctx.realm.id`. A missing object and an object in another
  realm both raise the same `JsonableError("Invalid ... ID")` (FR-039).
- Standard API rate limiting applies. Creating exports has an extra
  per-realm limit on concurrent queued and running jobs
  (`COMPLIANCE_MAX_CONCURRENT_EXPORTS_PER_REALM`, default 3).
- Details are in [contracts/rest-api.md](contracts/rest-api.md).

---

## R17. Web UI scope (FR-061, Assumptions "Interface")

**Decision**: Keep the web UI minimal, as the spec says:
1. **Organization settings → Organization permissions**: a "Who can
   manage compliance holds and exports" group-setting pill widget that
   accepts users only (R3). It is editable by owners, read-only for
   other members, and hidden when the feature is disabled on the server.
2. **Personal settings → a new "Compliance" section**, shown only to
   operators and owners when the feature is enabled. It has a table of
   compliance credentials (name, creator, created, last used, expires)
   with "Create credential" (shows the secret once, with a copy button)
   and "Revoke". Owners see all credentials, and operators see their own.

Holds, exports, destinations, schedules, and the audit log are API-only
for now. The help center documents curl and python-zulip-api usage for
SC-009.

**Visual testing**: Both UI pieces must be checked with the
`visual-test` skill in light and dark themes, at narrow widths, and with
a long credential name (AGENTS.md, `.claude/rules/ui-testing.md`).

---

## R18. Documentation (FR-060)

**Decision**:
- Help center (`starlight_help/src/content/docs/`): new pages
  `compliance-exports.mdx` (overview, granting the permission, holds,
  exports, delivery, credentials, audit trail) and
  `manage-compliance-permission.mdx`. Update `export-your-organization.mdx`,
  which is currently the only help-center page that documents consent to
  private data export. It should link to the new page and state that
  organizations can enable compliance exports that include private
  channels and DMs without per-user consent. Also check whether the
  user-facing privacy text in the web app's privacy settings (the
  `allow_private_data_export` setting label and tooltip) needs the same
  statement.
- Production docs: `docs/production/compliance-exports.md` covers the
  setting, the secret, storage, Smokescreen allowlist configuration,
  cron, review-server import, and override flags.
- API docs: OpenAPI and `api_docs/` landing pages.

---

## R19. Migrations

**Decision**: Migrations, in commit order:
1. Add the compliance tables (models in [data-model.md](data-model.md)).
2. Add `Realm.can_manage_compliance_group` as a nullable FK, then a data
   migration setting it to each realm's `role:nobody` system group, then
   make it non-null. This follows the existing pattern used when other
   `can_*_group` realm settings were added.
3. Add the `UPDATE`-blocking trigger on `zerver_complianceauditlog`.

The `ArchiveTransaction` schema does not change. A new
`ArchiveTransaction.type` value, `LEGAL_HOLD_PRESERVED`, is **not**
needed, because R5 copies the original type. All new tables are added to
`ALL_ZULIP_TABLES` handling in `zerver/lib/export.py` as
`NON_EXPORTED_TABLES`, and to the import tool's excluded tables.

---

## Resolved NEEDS CLARIFICATION summary

| Technical Context item | Resolution |
|---|---|
| Permission model that guarantees owner-only membership changes | R3 |
| How to preserve deleted content without changing deletion UX | R4, R5 |
| Scope definition for "had access" periods | R7 |
| Bundle format and re-importability | R8, R9 |
| Credential mechanism restricted to compliance endpoints | R10 |
| Where audit entries live and how they stay immutable | R11 |
| Encryption at rest | R12 |
| Short-lived download links | R13 |
| SSRF-safe delivery with server-admin allowlist | R14 |
| Background execution, schedules, retries, performance | R15 |
| API conventions and versioning | R16 |
| UI surface | R17 |
| Documentation | R18 |
| Schema migrations | R19 |
