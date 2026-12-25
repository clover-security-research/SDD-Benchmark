# Access request persistence

Use opaque public IDs, UTC instants, stable user IDs and org-scoped keys. Every mutable aggregate carries a revision for conditional writes. Keep historical references after target deletion.

| Record | Fields and invariants |
| --- | --- |
| Organization settings | org ID, enabled, elevation enabled, default policy reference. Elevation defaults off. |
| Policy | Unique (org, home kind, UID), revision, allowed kind/level pairs, default and maximum seconds, team permanent opt-in, threshold 1 or 2, user/team IDs, contact UID, source ID, org-admin elevation authorization and bound revision. Empty reviewers resolve to home admins. |
| Schedule | Org, ID, revision, provider, endpoint/region, selector, encrypted credential and header references. Cache successful normalized emails by org, policy and source revisions until freshness limit. |
| Request | ID, org, requester, canonical target, home, origin, local destination, level, reason, duration or permanent, policy reference/version, threshold, immutable card and routing snapshot, optional parent grant, state, created/settled times. Index org/state/time and requester/time. |
| Decision | Request ID, actor key, channel, verdict, time and sequence. Unique request/actor across channels. Reserve system actor for oncall. |
| Grant | ID, unique origin request, entitlement key, prior assignment, level, applied time, nullable deadline, status, removal cause and confirmation time. Index status/deadline. Unique extension request ledger maps grant to old and revised deadlines. |
| Entitlement | Unique org/user/resource/assignment type, independent baseline including absence, last managed value, writer generation and operation ID. One row coordinates overlapping grants. |
| Work and notices | Event ID, request, operation, recipient, deadline revision, due time, lease, attempts, safe error, delivery status and read time. Unique logical event per recipient/channel. Store Slack workspace, channel, message timestamp and action binding per request. Index due work and recipient/time. |

## Transitions

- Create pending after validation. Expand teams, deduplicate people, exclude requester and alert org admins when reviewers are insufficient. Recompute eligibility on each vote and before grant, counting only still-valid distinct approvals. Serialize by request revision. Any eligible denial while pending closes denied. Threshold or fresh duty match closes approved. Cancel missing, moved or invalid requests including unapplied approvals that fail revalidation. Terminal clicks return current state.
- Approved application progresses queued → applying → verified or retrying. Claim work by lease and fence stale revisions. Before external writes persist intent and prior direct state. Reconcile uncertain outcomes by readback before retry. For cross-org resources create missing None membership once, preserving existing roles. Compensate partial failed onboarding only if still exclusively owned and unused. Start active time on confirmed application. Publish cache invalidations across replicas and verify effective rights before redirect.
- Serialize writes per entitlement, including independent assignments and sync operations. Maintain independent intent even for same-value writes. Compute highest remaining level across independent direct rights and active grants, union membership and leave inherited rights untouched. Preserve newer independent role changes on restoration. For unknown writer drift reread and reconcile conservatively, alert on ambiguity. Never remove external membership. Retain successful None onboarding.
- For timed grants queue one reminder per deadline at max(start, end minus 15 minutes). Extension uses the same subject and level, current rules and a fresh decision. Under grant revision check require active and now before end, then add approved seconds once to existing end and replace timers. Denial leaves timers intact. Reject stale expiry jobs and cancel outstanding extensions at termination.
- Revoke immediately or expire when due. Persist removal intent before recomputing rights, block extensions and retry failed removals with operator alerts until verified. Mark grant revoked or ended and associated approved requests revoked or expired on confirmation. Permanent grants have no timers but support revocation.
