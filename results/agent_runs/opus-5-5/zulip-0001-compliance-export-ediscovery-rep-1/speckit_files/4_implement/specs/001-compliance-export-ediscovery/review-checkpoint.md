# G9 review checkpoint: Compliance Export & eDiscovery

This summarizes what a maintainer and security reviewer should check before
merging (plan.md "Complexity Tracking", G9), the decisions made during
implementation, and how the work was verified.

## Items for maintainer and security review

| Research item | Where it is implemented | What to check |
|---|---|---|
| R3 permission model **[confirm]** | `GroupPermissionSetting` options in `zerver/lib/types.py`, enforced in `check_setting_configuration_for_system_groups` / `check_anonymous_group_configuration_for_setting` (`zerver/lib/user_groups.py`); `Realm.can_manage_compliance_group`; `zerver/lib/compliance/access.py`; owner-only check in `update_realm` | Only `role:nobody` or an anonymous group of active, non-bot, non-guest users is accepted; owners have no implicit access. |
| R5 preservation **[confirm]** | `zerver/lib/compliance/holds.py`; hooks in `clean_archived_data`, `get_old_unclaimed_attachments`, `do_delete_user_core`, `do_scrub_realm`, `do_delete_realm`, `do_delete_all_realm_attachments`, `scrub_deactivated_realm`, `delete_expired_demo_organizations` | Held archived messages are moved into protected `ArchiveTransaction`s with the original timestamp and type; release splits them back out. One test per removal path in `test_compliance_preservation.py`. |
| R10 credentials **[confirm]** | `zerver/lib/compliance/credentials.py`; `authenticated_compliance_credential_rest_view` and `authenticated_compliance_view` in `zerver/decorator.py`; `allow_compliance_credential` view flag in `rest_dispatch` | Secrets don't match `has_api_key_format`, so every other endpoint rejects them (tested against `/register`, `/events`, `/messages`, `/users`, `/settings`, …). |
| R11 audit storage **[confirm]** | `ComplianceAuditLog` (model-level immutability) and migration `0823_compliance_audit_log_trigger` | The trigger rejects every `UPDATE` except clearing `acting_user_id` / `credential_id`, which Django's `ON DELETE SET NULL` needs during realm deletion; the snapshot columns keep that data. |
| R12 encryption **[confirm]** | `zerver/lib/compliance/bundle_crypto.py`, `zerver/lib/compliance/storage.py` | HKDF-derived keys from `compliance_encryption_key`; segmented AES-GCM (STREAM) for bundles and manifests; destination secrets encrypted under a separate key. |
| R13 download links | `do_issue_compliance_download_link`, `get_compliance_export_for_download`, `serve_compliance_bundle` | `TimestampSigner` tokens bound to export, realm, requesting user, and credential; identical 403 for every failure. |
| R14 SSRF and delivery **[confirm]** | `zerver/lib/compliance/network.py`, `zerver/lib/compliance/delivery.py` | Pre-check uses the Smokescreen allowlist; deliveries refuse to run in production without a proxy; webhook redirects aren't followed; botocore/requests errors are mapped to fixed codes. |
| R19 migrations | `0819`–`0823` | Tables; nullable realm field + backfill to `role:nobody` + non-null; trigger. |

## Decisions made during implementation

Nobody was available to answer questions, so these were decided while
implementing; each is worth a second look.

1. **No 1:1 "personal" recipients.** This Zulip version stores every direct
   message, including one-on-one, as a direct message group. "Held" direct
   messages and export scope are therefore defined by the custodian's
   direct message group subscriptions (R4, R7).
2. **No long `REPEATABLE READ` snapshot (deviates from R8).** Heartbeats
   written inside one long transaction would be invisible to the stuck-job
   detector. Instead, message IDs are computed up front, and messages deleted
   while an export runs are read from the archive tables, so nothing in scope
   is lost. `snapshot_time` is the time scope was computed.
3. **Held-message predicate as a Django `Q`**, not raw `psycopg2.sql` (T045):
   same single definition, safer and reusable for both `Message` and
   `ArchivedMessage`.
4. **Group memberships are in `compliance/custodians/<id>.json`** rather than
   in `realm.json` (bundle-format contract). Leaving `zerver_usergroup` out of
   `realm.json` lets the importer create fresh system groups.
5. **Allowlisted rows keep the import format complete.** For `Realm` and
   `UserProfile`, non-allowlisted fields are written with their model
   defaults, and secret fields (`password`, `api_key`, `uuid`,
   `uuid_owner_secret`) are omitted entirely.
6. **Review imports add a placeholder owner** ("Compliance review owner",
   `compliance-review-owner@<FAKE_EMAIL_DOMAIN>`, no usable password), because
   the importer requires a realm owner and no one from the source organization
   should be one. Documented in `docs/production/compliance-exports.md`.
7. **Local bundle copies are deleted only after verified S3 delivery.**
   Webhook notices ask the receiver to download the bundle, so webhook
   deliveries keep it until expiry.
8. **Retries:** `proxy_required` is retryable (an administrator can fix it
   within the window); `disallowed_address` and `invalid_url` fail at once.
9. **Stuck exports are retried once by requeueing the same export**, using
   `failure_reason = "worker_lost"` as the marker.
10. **Role/active-state changes are audited as permission grants or
    revocations** whenever they change effective access (including
    reactivation), so the audit trail stays consistent with access.
11. **Generic error text for member restrictions**: "'<setting>' setting can
    only contain active users, and cannot contain bots or guests." instead of
    the compliance-specific string in contracts/rest-api.md, since the check is
    a generic `GroupPermissionSetting` option.
12. **`PATCH /realm` passes the credential type** (session or API key) to
    `do_change_realm_permission_group_setting`, so grant/revoke entries record
    how the owner authenticated.
13. **Privacy setting UI**: the "Let administrators export my private data"
    checkbox already links to `/help/export-your-organization`, which now
    contains the FR-060 statement; the checkbox label is unchanged.
14. **`process_compliance_exports` doesn't take the cron lock**, since its
    steps use `SELECT … FOR UPDATE SKIP LOCKED` and are safe to run
    concurrently. Bundle expiry runs even when the feature is disabled.
15. **Changelog file** `api_docs/unmerged.d/ZF-313aff.md` was created by hand
    in the same way as `tools/create-api-changelog`, without staging it.

## Verification

- Backend: all compliance test modules, plus the existing suites touched by
  the change (realm, users, events, user groups, retention, import/export,
  upload, management commands, OpenAPI, docs, home, decorators, auth, signup,
  subscriptions, message deletion, settings, queue workers, support views):
  1890 tests pass, except `test_docs.test_integration_doc_endpoints`, which
  fails in this environment because the `zulip_bots` package was installed
  without its integration `doc.md` files (unrelated to this change).
- Line coverage of every new module (`zerver/models/compliance.py`,
  `zerver/lib/compliance/*`, `zerver/actions/compliance.py`,
  `zerver/views/compliance.py`, `zerver/worker/compliance_exports.py`, new
  management commands) is 100%; a few race-only branches are marked
  `# nocoverage`.
- Frontend: `tools/run-tsc`, eslint, stylelint, prettier, `check-templates`,
  and the full node suite with coverage pass.
- mypy reports no issues in the changed files; `tools/lint` passes for the
  changed files, except linters unavailable here (puppet-lint, shellcheck,
  shfmt, semgrep, gitlint).
- Visual check with Puppeteer (light/dark, 1280px/480px, owner/admin/operator):
  findings were fixed (missing `realm_group_permission_settings` entry,
  missing `#settings/compliance` route, placeholder overwritten to "Add roles,
  groups or users"). Still open for review: at 480px the six-column
  credentials table scrolls horizontally like other wide settings tables; the
  revoke confirmation uses the standard confirm button.
- Performance (SC-004), throwaway benchmark, not committed: 100,000 channel
  messages from 5 custodians over one year exported, encrypted, and stored in
  8.2 s (2.6 MB bundle) on the test database; that extrapolates to under a
  minute for 500,000 messages, excluding attachment copying.

## Quickstart scenarios

The dev server couldn't be run in this environment, so the quickstart
scenarios were exercised by the automated tests instead:

| Scenario | Tests |
|---|---|
| 1. Owner designates an operator | `test_compliance_permission.py` |
| 2. Hold preserves deleted and expired content | `test_compliance_preservation.py`, `test_compliance_holds.py` |
| 3. Scoped, complete export (incl. review import) | `test_compliance_export.py` |
| 4. Audit trail | `test_compliance_audit.py` |
| 5. Delivery (S3 via moto, webhook) | `test_compliance_delivery.py` |
| 6. Credentials and schedules | `test_compliance_credentials.py`, `test_compliance_schedules.py` |
| 7. Feature disabled after use | `test_preservation_with_feature_disabled`, `test_feature_disabled`, `test_maintenance_with_feature_disabled` |

## Commits

Per the instructions for this step, the work is left uncommitted in the
working tree. When splitting it into PRs, follow plan.md "Planned commit/PR
sequence": the `GroupPermissionSetting` prep commit, then US1 … US6, keeping
each preservation hook (vacuum, attachments, user scrub, realm scrub) in its
own commit with its test.
