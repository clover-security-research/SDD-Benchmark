# Dashboard data model

Use Django BaseModel UUIDs, audit timestamps and soft deletion. Scope all references through the parent workspace and constrain live uniqueness. Lock the board for nested mutations and enforce limits before committing. Use new WorkspaceDashboard-prefixed models to avoid historical model collisions.

| Record | Fields and invariants |
|---|---|
| WorkspaceDashboard | Workspace FK, owner user FK, required name, optional description and icon/emoji, private/specific/workspace mode, defaults JSON, revision, last_opened_at indexed for sweeps. Start private. |
| Grant | Unique live board/user pair, viewer or editor. Validate active workspace roles on write and use. Remove grants on departure so rejoining cannot restore them. |
| Widget | Board FK, author, title, kind, revision, x/y/w/h integers, typed settings JSON, project links. Require nonnegative origins, positive sizes, x+w ≤12, no overlap and ≤24 live widgets. |
| WidgetProject | Unique widget/project pair. Require one or more owner projects for Plane widgets at configuration. Preserve inaccessible selections as inactive on scope changes. |
| Source | One per external widget. URL, origin-bound encrypted header, optional header name, path, unit, sparkline flag, interval minutes in {5,15,60}, indexed next_due, last status and sanitized excerpt, last success. |
| Reading | Source, configuration version, observed timestamp, finite decimal. Keep successful points for 30 days (design choice) and last good value separately until recovery. |
| Digest | Board, creator, subject, IANA zone, local time, frequency, weekday set or day 1–31, indexed next_due UTC, last_sent, revision. Maximum five live per board. |
| Recipient | Digest, member FK or external email, normalized address, unsubscribe timestamp. Require ≥1 configured recipient, ≤20 external. Keep per-digest suppression across removal/re-addition. |
| Dispatch and Delivery | Unique digest/occurrence or manual request ID, trigger, owner and board revision, snapshot reference, recipient count, state. Unique dispatch/address with pending, claimed, sent, skipped or failed status. |
| Publication | One enabled generation per board, random page token digest and protected recoverable link, issued/retired timestamps. Embed grants reference generation with unique token digest and expiry at issue +365 days. |
| Settings | Workspace one-to-one enabled, public_allowed=true, sender name, approved host/CIDR entries. Instance public_allowed and external_allowed default true. |
| Activity and usage | Workspace, actor when known, event, board ID, timestamp and minimal changed fields. Preserve deletion event independently. Dispatch events include digest ID, trigger and distinct sent count. Deduplicate weekly viewer by board/week/user. |

## Computed results

Redis key includes workspace, board and widget revisions, effective project IDs, visibility fingerprint including applicable user and role predicates, normalized filters, date bounds, local day, timezone and output class. Store typed values, computed_at and expiry ≤600 seconds. Resolve current visibility before lookup. Invalidate on visibility-affecting work changes via scope revision in the write transaction. Advance revisions for edits and transfer, reject obsolete worker writes and reauthorize files. Never send raw owner cache entries publicly.

## Transitions

- Creation or copy → private. Deep-copy layout, defaults, widgets and protected source settings server-side with fresh IDs. Omit grants, results, readings, diagnostics, digests and publication. Bind copied credentials to unchanged request settings. Require replacement credentials for destination changes.
- Owner departure → suspended owner operations. Transfer to active member/admin → recompute project eligibility, clear old owner results and resume future occurrences. Deletion retires publication and prevents queued work.
- Source pending → current on success → stale after failure or unavailable without a value. Destination/path change starts a new series. Check current policy before fetch and commit.
- Resolve each calendar occurrence locally, skip absent dates, choose first fold and advance gaps to first valid instant. Beat polls every minute, locks due rows, inserts unique dispatch and advances next_due atomically. Send now leaves recurrence intact. Render one private immutable snapshot per dispatch, expire after delivery and cancel on owner change. Recheck suppression and board status before each message. Retry confirmed failures only and flag ambiguous SMTP outcomes for reconciliation.
- Page rotation changes page token only. Disable or delete permanently retires generation and its embeds. Re-enable with fresh generation. Higher-level public switches deny all reads while off.
