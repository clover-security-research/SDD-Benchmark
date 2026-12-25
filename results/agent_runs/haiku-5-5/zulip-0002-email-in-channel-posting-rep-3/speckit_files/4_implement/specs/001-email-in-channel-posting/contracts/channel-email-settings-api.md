# Contract: Channel Email Settings API

Covers FR-002–FR-005, User Story 4. Existing endpoint: `get_stream_email_address` in `zerver/views/streams.py` (~L1485). Documented in `zerver/openapi/zulip.yaml`, with changes recorded in the double-entry changelog (`.claude/rules/api-changelog.md`).

All changes are additive, so existing clients keep working (`docs/processes/api-design.md`).

## Read: channel inbound address

Returned with the channel's email-address data.

| Field | Type | Visibility |
|---|---|---|
| `email_in_enabled` | boolean | Realm administrators and subscribers (for private channels) and anyone who can already see channel settings (FR-002). |
| `inbound_email_address` | string, `channel+<id>+<token>@<host>` | Hidden from non-subscribers of private channels (FR-003, A6). Shown to realm administrators. |
| `inbound_email_address_active` | boolean | `false` when disabled, so the UI can show "inactive" (User Story 4, scenario 1). |

Visibility is enforced on the server, not only in the UI.

## Write: enable or disable

- Realm administrators only (A7).
- Sets `email_in_enabled` for the channel (FR-004).
- Rejected with a clear error when `EMAIL_IN_ENABLED` is off (FR-006).

## Write: rotate address

- Realm administrators only (FR-005).
- Generates a new token. The previous address stops posting immediately.
- Rotation is recorded in `RealmAuditLog` (audit of configuration changes).

## Errors

- Non-admin attempting to change email-in: 403 with an explanatory message.
- Server switch off: 400 with a message that email-in is not enabled on this server.
- Unknown channel or not visible to caller: 404, so private channel existence is not leaked (FR-003).

## Changelog and docs

- `zerver/openapi/zulip.yaml`: new fields with `x-changelog` entries.
- Help center: an article on sharing and enabling a channel's email address (user-facing change; `docs/documentation/helpcenter.md`).
