# Contract: Notification Bot messages and audit entries

**Feature**: `001-history-import` | Implemented in `zerver/lib/history_import/notifications.py`

All messages are direct messages from Notification Bot
(`get_system_bot(settings.NOTIFICATION_BOT, realm.id)`), sent with
`internal_send_private_message`. The text is translated with
`override_language(recipient.default_language)`, as other Notification Bot
messages are. Links point to `#organization/import-history/<id>`.
Channel names the recipient can't access are written as "an existing private channel".

| Trigger | Recipients | Content (Markdown, abbreviated) |
|---------|-----------|----------------------------------|
| Preview ready (FR-010) | creator | "The preview for your {source} import is ready: [review it]({link})." |
| Preview failed (FR-010, US2-AS4) | creator | "The {source} import couldn't be previewed: {failure_reason_text}." |
| Submitted by non-owner (FR-013, US3-AS1) | every active owner | "@_**{creator}** wants to import history from {source} ({workspace name}). Start: {as soon as approved \| <time:…>}.\n\n{preview summary}\n\n[Approve or decline]({link})" |
| Approved | creator | "@_**{owner}** approved your {source} import. It will start {…}." |
| Declined | creator | "@_**{owner}** declined your {source} import." |
| Cancelled | creator (if not the canceller) and owners who were asked to approve | "@_**{actor}** cancelled the {source} import." |
| Completed (FR-040, US6-AS2) | creator and every active owner | summary: channels created/merged, accounts created/matched, role increases, messages and files imported, failed files (first 20 + "and N more", "host blocked by the server's outbound proxy" note for `blocked_host`), people not added to private channels |
| Failed (FR-040, US6-AS3) | creator and every active owner | reason + phase reached + counts so far + "Resume" link if resumable |

**Preview summary block** (used in the approval DM): channels to create (count),
channel merges (list, private channels marked 🔒 and redacted as needed), people
matched / new accounts, **each role increase to Administrator or Organization
owner by name** (US4-AS6), estimated messages, files and date range, and
warnings.

The DMs use silent mentions (`@_**name**`), so they don't create extra
notifications beyond the DM itself.

Audit-log entries: see [data-model.md §8](../data-model.md#8-audit-log-realmauditlog-zervermodelsrealm_audit_logspy).
