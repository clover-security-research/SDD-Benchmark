# Research: History Import into an Existing Organization

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-24

Each decision lists what was chosen, why, and what was rejected. Code references use symbol names, not line numbers, as AGENTS.md requires.

## What the existing code does (evidence)

- `zerver/actions/data_import.py` `import_slack_data`: the self-serve flow. It converts an archive with `do_convert_zipfile` (`zerver/data_import/slack.py`), then calls `do_import_realm` (`zerver/lib/import_realm.py`), which creates a new `Realm` and bulk-imports every table, remapping every id.
- `do_import_realm` allocates message ids with `allocate_ids` in `update_message_foreign_keys`. It sorts by date only when `sort_by_date` is set (`zerver/data_import/mattermost.py` and `rocketchat.py` set it). That works only because the realm is brand new.
- `zerver/data_import/import_util.py` `request_file_stream` uses a shared `requests` session with retries and no address or scheme restriction. It raises on non-200 responses.
- `zerver/models/messages.py` `UserMessage` flags include `read`, `historical`, `starred`, `mentioned`, `group_mentioned` (and related wildcard flags). A bulk write can set them directly.
- `zerver/context_processors.py` `is_realm_import_enabled` is keyed on `MAX_WEB_DATA_IMPORT_SIZE_MB`. That is the existing self-serve switch, not the new `HISTORY_IMPORT_ENABLED`.
- `zerver/models/realms.py` defines group permission settings with `GroupPermissionSetting` (for example `can_manage_billing_group`).
- `zerver/models/realm_audit_logs.py` `AuditLogEventType` has `REALM_IMPORTED`; new event types are needed for history imports.
- `zerver/worker/deferred_work_high_latency.py` dispatches long jobs by event `type` (`realm_export`, `import_slack_data`, `scrub_deactivated_realm`).
- `pyproject.toml`: `requires-python = ">=3.10"`.
- `.specify/memory/constitution.md` is the unfilled template. No principles to check.

## D1. Message ordering in an existing realm (BLOCKING: product decision needed)

**Problem**: Zulip orders messages in feeds, narrows, and anchors by `Message.id`. The spec requires that imported messages appear "in the right position relative to existing messages" (US3 scenario 1; FR-033). Inserting history into the middle of an existing channel means choosing ids that sort between existing ids. Sequence ids only grow, so this needs one of the following:

| Option | What it does | Cost and risk |
|---|---|---|
| A. Renumber existing messages | Reassign ids of existing messages so the whole channel sorts by `date_sent`. | Rewrites `Message`, `UserMessage`, `Reaction`, `Attachment` links, and edit history for millions of rows. Changes ids clients may cache. Not feasible within SC-002 (4 hours for 1 million messages) on a large live realm. Rejected. |
| B. Append with original `date_sent` | Imported messages get new ids from the sequence (larger than existing ids). `date_sent` keeps the original time. | Buildable and safe for existing messages. Violates US3 scenario 1 and FR-033: imported history appears after existing messages in feeds, so the "reads as if it had always been there" goal fails. |
| C. Change the ordering key to `date_sent` | Feeds and narrows order by time instead of id. | Core change across queries, caches, and clients, with a large performance impact. Out of scope for this feature. Rejected. |
| D. Reserve id gaps before the run | Pre-allocate id space so imported ids can sort between existing ones. | Not possible with a shared sequence without renumbering. Rejected. |

**Decision for planning**: Escalate. The spec's ordering requirement cannot be met with a safe write path as written. Recommendation: the product owner chooses between (1) amending the spec to option B and accepting that history appears after existing messages in feed order (with original timestamps and per-message dates visible), or (2) accepting option A and funding a separate, reviewed renumbering project. The message-write phase (plan.md phase 4) is blocked on this decision. Phases 1 to 3 and 5 to 8 do not depend on it.

**Rationale**: The spec forbids guessing on a behavior the user sees and that affects data integrity. The constitution-free repo rules say "don't make design or UX decisions silently" (AGENTS.md "What Not To Do").

**Alternatives considered**: Silently picking option B would ship a behavior the spec rejects. Silently picking A would ship an infeasible migration.

## D2. Write path into a live realm

**Decision**: New package `zerver/lib/history_import/` with its own writer. Do not extend `do_import_realm`.

**Rationale**: `do_import_realm` assumes an empty realm, a fresh id space, and a `Realm` row it creates. Its id remapping (`update_id_map`, `re_map_foreign_keys`) is global module state, which is unsafe when two imports run at once (FR-053). Keeping the self-serve path unchanged satisfies FR-052 with a smaller diff to review.

**Reuse**: The converters' output (the export-format records and message files) is the input to the new writer. Reuse converter logic, not the realm-creating step.

**Alternatives considered**: Extend `do_import_realm` with a merge mode: rejected for risk coupling and review size. Write a converter for each source directly into the database: rejected because it duplicates three converters.

## D3. Preview computation and archive handling

**Decision**: Setup stores the source type, credentials (encrypted), and either an uploaded archive or an https archive link. A background job downloads the archive (for links) to a temporary local directory, runs the converter to produce records without creating a realm, computes the preview, and deletes the temporary directory. The run repeats the download at its scheduled start.

**Rationale**: FR-006 forbids storing an archive copy in Zulip storage during setup or waiting. A temporary download still reads the archive, but nothing persists. SC-001 (preview within 2 minutes for up to 118 GB) requires streaming, and a full conversion is the only reliable way to count messages and files. If the 2-minute target is not reachable with a full conversion, the preview may need an index-only pass; that is a follow-up question, recorded as a risk.

**Risk**: Preview conversion of 118 GB within 2 minutes may be infeasible. Measure during implementation. Add to D1's escalation list if it fails.

**Alternatives considered**: Storing the archive in Zulip upload storage (violates FR-006). Counting from archive metadata only (cannot count messages or files reliably).

## D4. Matching rules

**Decision**:
- People: match by `email` case-insensitively (FR-022). Duplicate matches block submission (spec edge case). Source person without email: placeholder, not able to sign in (spec edge case).
- Channels: match by name case-insensitively (FR-029). Two source channels matching one Zulip channel block submission until one is excluded.
- Re-check both matches at run time, because channels and accounts can change between preview and run (spec edge case).

**Rationale**: Matches the spec's stated rules exactly. Case-insensitive email matching: compare `delivery_email` or `email` as the realm's existing lookup does. Verify in `zerver/models/users.py` during implementation which field the realm uses for lookups.

**Alternatives considered**: Matching by source user id (no stable id across sources). Automatic duplicate resolution (spec says block).

## D5. Outbound requests for archive links and files (SECURITY-SENSITIVE: review before implementation)

**Problem**: FR-040 requires fetching from any host the export references, including private networks. Today's `request_file_stream` has no address or scheme restriction. An import manager who can supply an arbitrary URL could make the Zulip server request internal services or cloud metadata endpoints (SSRF).

**Decision**:
1. https only for archive links and file URLs (FR-005, FR-041). Non-https file URLs are left as links and listed in the summary.
2. Reject link-local addresses (IPv4 169.254.0.0/16, IPv6 fe80::/10) and cloud metadata addresses. Reject the loopback range (127.0.0.0/8, ::1) so the import cannot reach services on the Zulip host. Permit RFC 1918 and other private ranges, because FR-040 requires customer networks.
3. Resolve the host once, check every resolved address against the rules, and connect to the checked address (pin it), so a DNS rebind cannot change the target after the check. Keep the original host for TLS SNI and certificate checks.
4. Follow redirects only if the target stays https and passes the same checks. Cap redirects.
5. Timeouts and a maximum response size. Credentials are sent only to the source vendor's hosts that the source requires (FR-039); never send Slack or Teams credentials to a customer host.
6. Owners approve the set of hosts as part of the preview (spec Assumptions), so the approver sees every outbound host before approval.

**Rationale**: Blocking link-local and loopback keeps the feature's main SSRF targets closed while keeping FR-040. Pinning prevents DNS rebinding between the check and the request. The spec explicitly asks for this review, and the plan does not decide it alone.

**Open for security review**: whether RFC 1918 ranges should also be blocked by default with an owner opt-in; whether the Zulip host's own addresses (its public and private IPs) should be excluded.

**Alternatives considered**: Allow everything (rejected: SSRF). Allow only the vendor's domains (violates FR-040). Route downloads through an external proxy (adds infrastructure not in the spec).

## D6. Approval and role elevation

**Decision**: The preview lists every role change (FR-010) and every new subscription to an existing private channel (FR-011). The writer applies role changes only after approval. An owner-started import is treated as approved by that owner (FR-015 and spec Assumptions). Non-owner submissions require approval by an owner who is not the import manager.

**Rationale**: Makes G5 hold for role changes that the import manager cannot make directly. Matches spec Assumptions.

**Open**: whether an owner who started an import may approve it themselves when another owner exists. Spec says no separate approval is needed; keep that.

## D7. Batching and commits

**Decision**: Each batch is a database transaction of up to 5,000 messages, plus its `UserMessage` rows, reactions, and attachment links. The batch and its source-to-Zulip id mappings commit together. On resume, the run skips batches already marked committed.

**Rationale**: FR-046 requires that a resumed run never writes the same message twice. A single transaction per batch makes that exact.

**Alternatives considered**: One transaction per run (too large to resume, and holds locks for hours). Per-message commits (slow, and more partial states to reason about).

## D8. Running in workers and concurrency

**Decision**: Use the existing `deferred_work_high_latency` queue, adding event types `history_import_preview` and `history_import_run`. Enforce the limit of two concurrent runs per server (FR-053) with a database-level counter or lock keyed on the import row state, not with in-memory state, so it holds across worker processes.

**Rationale**: The existing queue already runs multi-hour jobs (Slack imports and realm exports). A DB-backed limit survives restarts and multiple workers.

**Alternatives considered**: A dedicated new queue (adds configuration and deployment work; revisit if the queue is starved). In-process semaphore (does not hold across workers).

## D9. Source identity and resume state

**Decision**: New table `HistoryImportSourceRecord` stores, per import, the source key (for example Slack channel id plus message ts) and the Zulip message id assigned to it. A unique constraint on (realm, source, source key) supports the duplicate-import check in the spec's edge cases.

**Rationale**: Resume (FR-045) and duplicate detection need durable source keys. Keys are not derivable from Zulip messages.

**Risks**: Table size (about 1 million rows for a 1-million-message workspace). Retention and deletion policy must be decided (see data-model.md). Privacy: the table stores source ids, not content.

**Alternatives considered**: Storing the source key in message content or a message field (changes visible data; violates FR-035). In-memory maps (lose progress on restart).

## D10. Feature flags, group setting, and roll-out

**Decision**:
- `HISTORY_IMPORT_ENABLED` server setting in `zproject/default_settings.py`. Enabled by default on Zulip Cloud and off by default on self-hosted until 13.1 (FR-049). Set in `zproject/dev_settings.py` for development.
- Per-organization flag for design partners (FR-051). Use the existing per-realm feature mechanism if one exists; check during implementation, since the repo may already have one for other betas.
- "Who can import history" group: a `GroupPermissionSetting` named `can_import_history_group` on `Realm`, default the Administrators group, changeable only by owners (FR-050). Follow `can_manage_billing_group` for the pattern.

**Rationale**: Mirrors the spec's rollout exactly. A group setting avoids a bespoke role check.

## D11. API and documentation

**Decision**: The endpoints in `contracts/history-import-api.md` are internal web-app endpoints under `/json/`. They are not part of the public REST API, so this plan makes no change to `zerver/openapi/zulip.yaml`. If they are exposed publicly, update OpenAPI, the changelog, and the API docs per `.claude/rules/api-changelog.md`.

**Help center**: New article and updates under `starlight_help/src/content/docs/`, following `docs/documentation/helpcenter.md`. Part of rollout.

## D12. Audit log and events

**Decision**: New `AuditLogEventType` values for history import creation, submission, approval, decline, start, completion, failure, and cancellation (FR-048), each recording the import id and summary counts. Progress and status go to clients through a new `history_import` event type (FR-043) using `docs/subsystems/events-system.md`, sent only to the import manager and owners.

**Rationale**: Matches FR-021 and FR-043, and reuses the existing event and audit patterns.

## Resolved NEEDS CLARIFICATION

No `NEEDS CLARIFICATION` markers remain in `plan.md`. Unresolved decisions are recorded above: **D1 is blocking**; D5 is security-sensitive and requires review before implementation; the preview timing risk (D3) needs measurement.
