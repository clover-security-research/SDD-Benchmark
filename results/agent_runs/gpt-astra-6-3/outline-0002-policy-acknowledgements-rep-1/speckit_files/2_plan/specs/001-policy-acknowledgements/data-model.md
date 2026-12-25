# Persistence and invariants

Use Sequelize UUID keys, teamId on all tenant records, UTC instants and local DATE fields. Enforce same-team compound references and same-request chapter/round references. Live object IDs are historical values with no cascading deletion into evidence. Keep immutable snapshots separate from mutable projections.

| Record | Fields and constraints |
|---|---|
| Request | rootId, creatorId and identity snapshot, message, requireName, currentRoundId, state, createdAt, endedAt, retainUntil, change counter |
| Chapter | requestId, documentId, position, initial and last retained version IDs, releasedAt. Unique request/document and partial unique team/document where unreleased |
| Round | requestId, number unique per request, zone, deadline, expiresAt, openedAt, frozenAt, final configuration and counts |
| Selection and source interval | roundId, direct user/group/Everyone selector, group label, userId for matched source, start/end and reason. Unique active match per selector/user. Preserve previous intervals |
| Participant | unique round/user, identity and email snapshot, entry generation, joinedAt, removedAt, departedAt, completedAt, confirmed chapter count, frozen status. Index round/status/user and team/user/round |
| Pending addition | request/user, source, capacity or permission reason, firstSeenAt, resolvedAt. Excluded from active totals until admitted |
| Grant | request/document/user, granting actor, membershipId, createdAt, releasedAt, blockedAt. Only remove a still-owned membership. Keep revocation history |
| Version | team/document, revision identifier when present, persisted update time, title, canonical editor JSON, deterministic readable text, content digest, capturedAt. Deduplicate identical revision and payload per document |
| Response | unique participant/chapter, roundId, versionId bound to chapter document, recipient snapshot, recordedAt, app/email/in_person, optional trimmed name, IP and user agent, recorder identity and briefingDate required only for in_person |
| Invitation and delivery | participant, generation, chapter scope, mailbox binding, opaque token digest, revocation, kind, slot, local day, state and handoff time. Unique initial per entry and channel, unique scheduled round/user/slot/channel, unique reminder request/user/local day/channel including nudges |
| Evidence job | team/request/round/requester, capture time, frozen manifest, private object key, state, safe failure reason and expiry. Index requester/createdAt |
| Journal | request, round, actor snapshot or system, action, method, time, change details and audience deltas. Append only, indexed by team/time and request/round/time |

## Transitions

1. Send atomically opens round 1. Resolve distinct active users by union, retain all sources. Reject outside 1–10,000. Additions lock the request, admit once in stable order and retry blocked candidates when capacity or rights return. Last-source loss ends obligations and grants. Keep partial evidence as Removed and completed leavers as Confirmed. Suspension/deletion overrides both as Left the workspace. Re-entry reuses receipts and starts a new entry generation. Never exceed 10,000 active assignees.
2. Count only eligible participants plus retained completed leavers, excluding departed people. Completion time is the last required first receipt. Remaining users are Outstanding through local deadline day and Overdue afterwards. Update counters only on successful insert. Freeze statuses, groups, identity and totals at round end. Preserve historical outcomes separately from later departure labels.
3. Reask freezes the old round and invalidates its invitations. Recompute sources, reconcile grants and create the next numbered round with the same chapters, future deadline and empty responses. Close or withdraw freezes the current round, releases grants and chapter reservations, cancels dispatch and invalidates sessions. Withdrawal hides ordinary listings. Expiry is local midnight following deadline plus 30 calendar days. Enforce at read/write time even if cron lags.
4. Capture last text before archive/deletion and close the whole pack transactionally. Keep insert-only responses, versions, journal and identity history through seven calendar years from termination. Restrict update/delete paths and exempt from ordinary document, user and event cleanup. Afterward apply workspace retention and remove only unreferenced versions. Short-lived delivery secrets and ZIP files expire separately.
