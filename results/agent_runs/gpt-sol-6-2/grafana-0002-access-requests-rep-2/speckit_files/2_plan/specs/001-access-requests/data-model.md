# Access Requests Data Model

| Record | Fields and relationships | Constraints |
| --- | --- | --- |
| Org intake settings | Org ID, intake enabled, elevation enabled, default policy reference | One per org. Defaults are off for intake and elevation. |
| Approval policy | Org ID, home kind and stable ID, revision, user and team IDs, threshold, default and max seconds, allowed kinds, contact point UID, optional schedule source and secret reference, permanent team option | Unique per org/home. Threshold 1 or 2. Positive default ≤ max ≤ instance cap. References must belong to the owning org. |
| Request | ID, org and requester IDs, target kind and stable ID, validated origin and home, requested level and duration, justification, effective policy and submit-time routing snapshot, protected target summary, optional extension grant ID, public state, timestamps | Required justification, bounded input and enumerated target/level pair. Null duration only for explicitly allowed permanent team requests. |
| Decision | Request ID, actor kind and ID, approve or deny, channel, timestamp | Unique request/actor key. User actor differs from requester. System actor only approves under a verified single-approval policy. |
| Grant | ID, originating request ID, org, beneficiary, target and level, start, optional end, state, pending operation and retry metadata | Unique originating request. Permanent grants have no expiry. Extension references this row and changes its end. |
| Assignment ownership | Org, beneficiary and affected assignment key, independent value or absence, active grant contributions, last materialized state | Serialize all writers for the key. Org None membership is tracked separately from elevated role. |
| Delivery | Request or grant ID, event and recipient, channel, retry state, external message reference | Unique logical delivery key. Persist Slack message binding per post. Bind reminders to the current grant end. |

Use indexed lookups for org-scoped homes, requester and state lists, request decisions, active grant ends and due deliveries. Use UTC timestamps and opaque IDs in interfaces. Preserve historical attribution when related users or resources are removed. Protect summaries at rest using Grafana's database protections and project them through current disclosure checks. Keep schedule credentials in protected secret storage.

## State transitions

- Pending accepts eligible votes until threshold, denial, or invalidation. A committed threshold reserves application. Keep public state pending and close voting while application retries. Publish approved only after access takes effect. Denial wins only while voting remains open. Deleted or ineligible targets and stale extensions close as cancelled.
- Active grants queue removal when due or revoked. Serialize competing removal and extension operations. Publish expired or revoked only after the contribution is removed. The originating request follows that terminal state. Failed operations retain their retryable state and surface to operators.
- Extension starts a linked pending request. On final approval, recompute expiry as approval time plus requested duration. Update only if the grant remains active and the new end is later. Reset reminder scheduling on successful extension.
- Ownership reconciliation projects the effective union of independent assignments and active grant contributions. Preserve changes from ordinary permission, team and role writers, including writes of the same value. Remove feature-created org membership only when there is no independent membership and no active grant requires it.
