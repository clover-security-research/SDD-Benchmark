# Contract: Notifications, client events and web UI

**Feature**: [../spec.md](../spec.md)

## Notification Bot direct messages

Sent with the existing internal direct-message helper, from Notification Bot,
in each recipient's language. "Owners" means active human owners at the
moment of sending. Messages never contain credentials, archive links or file
URLs with query strings. The link is to the import's page in the web app:
`#organization/import-history/<id>`. Opening it changes nothing (FR-020).

| Trigger | Recipients | Content |
|---|---|---|
| Preview ready or failed (FR-012) | creator | Source, outcome, link. |
| Submitted by a non-owner, or second owner required (FR-019) | every owner (except the creator when a second owner is required) | Who submitted; channels to create and merge; people matched and created; **number of role changes, new accounts and channel access changes**; estimated messages and files; scheduled start; link. |
| Declined (Story 3 scenario 3) | creator | Who declined. |
| Returned for a new preview at run time (FR-026) | creator and owners | Reason: archive differs, people list differs, or the plan would exceed what was approved. |
| Run did not start (FR-023) | owners (and creator if still active) | Reason: creator no longer permitted, approver no longer an owner, or feature disabled. |
| Archive link could not be fetched (Story 8 scenario 6) | creator and owners | Host only; how to supply a fresh link. |
| Completed (FR-061) | creator and owners | Channels created and merged; accounts created and matched; roles changed; people given access to existing private channels; messages and files imported; number of files not downloaded, with a link to the full list on the import's page. |
| Failed | creator and owners | What was and was not written; whether it can be resumed. |

No other user receives anything from an import: no message events, emails,
push notifications, unread counts, mentions or subscription notices (FR-042,
FR-046).

## Client events

A new event type `history_import`, sent on commit to the users who may
currently view imports (owners and members of `can_import_history_group`),
following how `realm_export` events are sent to administrators.

```text
{type: "history_import", op: "update", history_import: SerializedImport without plan}
{type: "history_import", op: "remove", id}      (not used in this version)
```

Progress events are rate-limited (at most one every few seconds per import).
The event schema is added to `zerver/lib/event_schema.py` /
`event_types.py` and the OpenAPI events documentation.

Existing events are produced, as usual, by the standard actions a run calls:
`realm_user` add and update (new accounts, role changes), `stream` create,
`subscription` add and `peer_add`. Clients receive no `message` events for
imported messages; they appear when a conversation is next fetched.

## Web app

| Element | Contract |
|---|---|
| Settings panel | **Organization settings → Import history**, section `import-history`, shown only when `server_history_import_enabled` and the user is an owner or import manager. Layout follows the Export organization panel (`settings_exports.ts`, `data_exports_admin.hbs`): a table of imports with source, status, started by, approved by, scheduled time, progress (FR-059, FR-060). |
| Start import | Dialog: source, credentials for that source, upload (tus, with progress) or link. Upload option hidden when uploads are unavailable. |
| Import page | `#organization/import-history/<id>`: preview sections (channels to create; merges; conflicts needing a decision with the exposure stated; people matched and created; role changes listed individually; access changes; estimates; warnings), channel exclusion checkboxes, conflict resolution controls, schedule control, link replacement, and Submit / Approve / Decline / Cancel / Resume buttons shown according to the capability table in [rest-api.md](./rest-api.md). Approve and Decline are explicit buttons with a confirmation. |
| Permission setting | "Who can import history" in Organization permissions, using the existing group-setting picker; editable by owners only. |
| Secrets | Credential and link inputs are write-only; the page shows only "provided" and the link's host. |

All strings are translatable. The UI is verified in light and dark themes
and at narrow widths per `.claude/rules/ui-testing.md`.

## Help center

- New article `starlight_help/src/content/docs/import-history-into-an-existing-organization.mdx` (FR-068), including the ordering behavior described in research R2 and how new accounts sign in.
- `import-from-slack.mdx`, `import-from-mattermost.mdx`,
  `import-from-microsoft-teams.mdx`: replace the advice to ask support to
  delete the organization with a link to the new article.
