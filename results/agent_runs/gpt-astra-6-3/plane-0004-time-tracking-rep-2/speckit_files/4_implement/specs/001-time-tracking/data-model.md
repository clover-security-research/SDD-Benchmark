# Phase 1 data model

Use Plane UUIDs, actor timestamps and active-row uniqueness for soft-deletable records. Validate all parent workspace IDs together. Protect historical references against cascade. Keep money and feed secrets outside generic serializers, activity payloads and webhooks.

## Configuration

- Instance policy and Project flag follow [research](research.md). Project adds optional client (255) and billable default true. WorkspaceMember adds billing management false, independent of role.
- WorkspaceTimeSettings is unique by workspace with optional active default approver, fixed Monday, increment in {1,5,6,15} default 1, calendar enabled true and allowed host/CIDR list bounded by deployment policy.

## Work and weeks

- Timesheet unique (workspace, person, Monday) holds status, monotonically increasing revision, submission time, routing basis, reviewer IDs, decision actor/time and last owner open. Index workspace/status and reviewer assignments. Upsert on first open or first work. PinnedRow unique (sheet, issue) survives zero hours. Display union with logged issues.
- TimeEntry references sheet, project, issue, credited user and actor. Store local date within sheet, integer minutes 1–1440, description up to 2000, billable, immutable source, optional interval ID and original UTC bounds. Index (workspace,date,project), (sheet,issue,date) and (issue,created_at). Partial unique active timesheet-source entry per user/issue/date. Prevent generic writes from forging grid sources or duplicating contributions.
- Parse decimal hours or explicit h/m units with decimal arithmetic. Reject invalid, nonpositive or over-limit manual durations. Round nearest increment half up, minimum one increment. For grid edits subtract other minutes under lock, reject negative, delete at zero, otherwise round contribution and return actual total.
- TimerState unique per global user holds generation, active issue, UTC start, captured IANA zone and optional frozen stop. Compare expected generation under user lock. Freeze end on stop preview or switch attempt, retry same interval after failure. Split at local midnights using UTC elapsed seconds then round positive segments individually. Require correction for segments exceeding 1440. Commit all entries, clear or replace timer and advance generation together. Preserve frozen state separately on failure. Unique interval/segment prevents replay. Never recompute stored dates on zone change.
- TimeActivity append-only with actor, timestamp, sheet, optional issue/entry IDs, event, safe before/after changes and reason/comment. Record both sides of moves and project item history in the same transaction. Filter history by current access.

## Review invariants

Draft → submitted by owner even when empty. Rank projects by minutes then newest created entry then UUID for exact ties. Snapshot active winning lead else active default else admin recipients. Keep assignment fixed through corrections and reopening. Revalidate active membership and lead eligibility on read and action. Admins always cover queue. Rejection with reason → draft. Resubmission reroutes. Approval → approved with decision metadata. Admin reopen → submitted retaining assignment and prior audit unless any sent line references sheet.

Lock affected issues then sheets in deterministic ID order, including both weeks for moves. Recheck status, access and source membership after locking. Increment revision on mutations and transitions. Compare reviewed revision and digest of displayed content inside approval transaction. Derive every entry lock from sheet status. Guard bulk, archive cleanup, soft/hard delete and parent cascades including membership removal paths. Refuse approved item deletion with authorized history link. Serialize destructive operations with writes. Dispatch notifications after commit.

## Calendar

Feed unique (workspace, owner) stores ciphertext, display host, generation, last manual attempt, last success, consecutive failures, paused flag and safe diagnostic. Suggestion unique (feed, UID, original recurrence ID or singleton) stores owner-only title, start/end, candidate IDs and conversion marker. Upsert pending occurrences, prune vanished pending events only after complete success. Lock occurrence during conversion and link resulting segments atomically. Retain conversion marker after entry deletion. Disconnect invalidates in-flight generation, erases URL and pending records and strips converted event content. Keep opaque deduplication keys for reconnection to same feed.

## Finance

- PersonRate unique (workspace,person,effective date) stores ISO currency, nonnegative decimal hourly bill and cost and contractor flag. BillOverride unique (workspace,project,person,effective date) stores currency and bill price. Index each lookup by scope then descending date. Select latest applicable records independently. Compute billable minutes × bill / 60 and all minutes × cost / 60, round each entry half up to currency precision. Nonbillable value is zero. Group by currency, suppress cross-currency margin and flag missing inputs.
- SavedReport holds workspace, owner, name, grouping, range and validated filters only. No cached amounts in definitions.
- Export holds workspace, requester, kind, calendar month, scope, currency, generation time, state (queued → ready or failed, ready → stale or sent), private object key, checksum and sent actor/time. Immutable lines store entry and sheet IDs, approval version, date, person, issue, description, minutes, eligibility, applied rates and amounts even for grouped payouts. Index sheet/export membership.
- Use a workspace settlement mutex row before sheet locks for generation snapshots, send, approval, reopen and changes to rates, contractor designation or export metadata. Capture lines under lock, render outside transaction and recheck before publishing. At send recompute complete ordered eligible set and financial inputs including additions under same mutex. Reject differences. Reopen invalidates all related unsent files immediately. Sent lines and bytes remain immutable and protect entire sheets permanently.
