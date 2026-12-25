# Support Desk data model

Use site-local, plugin-prefixed ActiveRecord tables with UTC timestamps, required foreign identifiers, database uniqueness and checked enum values. Keep core users, groups, topics, posts and uploads authoritative for their content.

## Desk and conversation

- **Desk** Unique incoming-email group, existing lead group, unique uppercase ASCII alphanumeric prefix (default SD), next number (1), positive response target in minutes, closure days (14), portal title, local logo upload and normalized exact trusted host set seeded from FR-021. Require explicit target at setup. Lock prefix permanently on first allocation. Admin changes to either group update staff PM grants without changing references.
- **Ticket** Unique group PM topic, desk, positive number unique within desk, immutable requester user, optional predecessor ticket on same desk, nullable current assignee, status, priority, received time, response due time, first human answer time and author, last public activity, status entry time, solved and closes times, lock version. Derive reference from prefix and number. Keep subject and tags on topic. Index desk/status/entered time, unanswered deadlines, solved closure time and requester/created time/id.
- **Allocation** Lock desk row and recheck topic and source receipt before incrementing counter in the creation transaction. Never decrement on deletion. Serialize conversion by desk in creation-time then topic-id order, skip existing tickets, retain original sender and timestamps, backfill public activity and first answer from history. Require review for ambiguous requester or multi-desk ownership. Suppress historical mail and automation during import.
- **Participation** Ticket, user, source, added by, joined and removed times. Unique active ticket/user pair, index active user/ticket. Exclude requester and staff. Synchronize TopicAllowedUser and desk TopicAllowedGroup grants transactionally. Removal ends the interval, cancels queued delivery and invalidates access immediately. Rejoining creates a new invitation key.
- **Message** Core Post with regular or whisper type, user, timestamp and UploadReferences. Record origin, human/system classification and source receipt. Public projection includes visible regular posts only. Exclude deleted, hidden, review, action and whisper material and inaccessible quotes. Files inherit the originating post's access. Never derive customer activity from topic bump time.

## State and concurrency

Start New, Normal, unassigned. Priorities are Low, Normal, High and Urgent. Staff may select New, Open, Pending, On hold, Solved or Closed. Under row lock, ignore identical transitions. First public human desk answer sets response time once. Breach when answer is later than due or still absent past due. Keep the original clock across reopening.

Each entry to Solved creates a **resolution** with ticket, sequence, actor, assignee snapshot, solve time, close time and private immutable public transcript snapshot through the resolving reply. Leaving Solved clears active deadlines but retains history. At or beyond deadline mark Closed. Earlier customer replies reopen Solved as Open. Closed customer replies create a fresh ticket owned by the sender, with a staff-only predecessor link and fresh participants. Never copy old access. Other customer replies retain status.

**Feedback** belongs to resolution and recipient, unique together, with Good/Bad choice, optional bounded comment and submitted time. Aggregate by resolution assignee including unassigned.

## Processing records

- **Mail receipt** Unique desk plus canonical Message-ID (raw digest fallback), sender, direction, ticket/post if known, authentication result, review state and restricted payload. Index sent and received IDs for correlation. Approval locks the receipt and processes it once as customer input. Rejection ends processing.
- **Event and delivery** Append desk, optional ticket, actor or system, timestamp, operation id, ordinal, kind and before/after values. Unique operation/ordinal. Persist pending delivery by event, channel and recipient with state and transport id. Dispatch after commit, recheck access and retry pending work. Audit group configuration through StaffActionLogger too.
- **Macro** Desk-unique folded name, optional template, ordered validated actions, revision and last editor. Preserve after editor departure. **Delegation** records desk, target group, approving manager, automation permission and revocation time. Recheck active manager authority. **Rule** links same-desk macro, condition, positive elapsed minutes, optional fallback agent and enabled flag. Unique execution per rule/ticket/condition-entry event, recording outcome. Disable dependent rules on macro deletion.
- **File attempt** Unique post and normalized URL digest, restricted original URL, author, state, first failure, next due, attempt count, reason and optional upload. Lock claim, recheck trust and post before attaching once. Terminal states are attached, cancelled and exhausted.
- **Portal grant** Store token digest, identity, purpose, optional resolution, expiry and consumption. Atomically consume login once within 30 minutes. **Session** stores opaque id digest, user, expiry and revocation. Rotate on identity change and expire after 30 days. Store no ticket lists in cookies or sessions.
