# Data model

| Entity | Persisted fields and relationships |
| --- | --- |
| Decision | ID, kind, unique nullable statement UUID, unique nullable notice closure identity, related notices, original actor/category and action identity, nullable affected user, protected former-member email, content/post/topic identifiers, sanitized decision-time snapshot, reasons, safe public rule label, UTC decision time, reference year and serial, fixed filing deadline |
| Year counter | Unique year and last committed serial per site, locked during allocation with a unique decision year/serial index |
| Case | Unique decision ID, first filing time, routed category or group, assignee, state, decided time and reviewer, outcome, shared reason, earlier end date if applicable, application state, retry cutoff and applied timestamp |
| Party | Decision ID, role, user ID or protected canonical email, optional source notice or inviter, join time. Unique role/source membership with canonical recipient deduplication for delivery |
| Access | Purpose-bound digest of challenge, grant or invitation secret, decision ID, applicable party or inviter, verified email binding, expiry, consumption/revocation timestamp. Browser grant expires 30 days after verification |
| Submission | Case ID, submitting party or staff actor, kind, raw and cooked content, timestamp. First accepted submission sets filing time once |
| Evidence | Submission ID and stable position, type, private upload reference, external URL or post source, restricted snapshot with author/date/category/text, or unavailable marker |
| Event | Decision or case ID, timestamp, event kind, actor, typed metadata and reviewer or party visibility |
| Application and delivery | Case ID, operation/recipient key, attempt and completion data. Unique keys for each effect and delivery, with digest batching per recipient and case |
| Register entry | Derived projection of reference, decision date, type, safe rule label, appealed flag, outcome and elapsed filing-to-decision days |

Maintain decision records independently of deletable reviewables, accounts and posts. Foreign keys protect owned records. Retain stable original actor/action identifiers even if source objects are removed. Store only the former-member identity needed for verification, with restricted retention and access. Use nullable source references where deletion is expected. Index owner/notice membership, state/routing/filing time, grant digest/expiry, and register year/outcome query paths.

## Transitions and invariants

- An unfiled decision is eligible until its stored deadline. First filing takes the decision lock and creates the sole case in **open**. Concurrent eligible submissions join the same case as replies without changing first filing time. Expiration never closes a filed case.
- An authorized pickup moves **open** to **under review**. Reassignment records the change and returns to **open** if assignment is cleared. Decision is atomic and final from an eligible reviewer. Every assignment and decision excludes the original actor.
- Validate initial filing text at 50–20,000 characters and enforce at most ten evidence items per submission. Validate all content server-side. Accept Modify only for the specified types, with an earlier end relative to the original end for restrictions.
- Outcome state becomes **decided** while application starts **pending**. Application ends **applied** after effects succeed or are correctly inapplicable, or **failed** when terminal or retry time expires. Retries stop 24 hours after confirmation.
- Invitations are redeemed once, atomically with party creation after email verification. Use expiring, single-use challenges and revoke or invalidate grants when the underlying party loses access. An already authorized party can renew by verification.
- Capture authorized post evidence at submission. At delivery, enforce the case projection and participant disclosure policy again. Withhold evidence if the shared audience expands beyond the recorded disclosure policy. Explicit case disclosure of decision content requires its own approved snapshot. Staff identity and private flagger metadata stay in reviewer records.
