# Access requests data model

All persisted identities are stable Grafana identifiers. Every home, target and request lookup includes the owning org. Display titles, email addresses and Slack channel names can change and never serve as authorization keys.

## Records and relationships

| Record | Fields and relationships | Constraints |
| --- | --- | --- |
| Org settings | Org ID, local enablement, elevation enablement, default policy reference, revision | An org admin owns these settings. Instance limits apply first. |
| Home policy | Org, home kind and UID, revision, allowed kinds, named users and teams, required votes, default and maximum term, permanent membership option, optional contact point and schedule | Unique per home. Resolve the closest folder policy before the org default. For a team or data source, consult its own policy before the org default. |
| Elevation delegation | Owning org, authorized home, maximum basic role, permitted decision makers or schedule, revision | Org-admin writes only. Recheck this ceiling and eligible authority at application, including on-call approval. |
| Schedule configuration | Org, policy revision, provider and region, approved destination, selector and encrypted secret references | Keep key/header values out of snapshots and logs. Test and live lookup use one resolver. Cache only verified results scoped to org, home, policy/source revision and lookup parameters. |
| Request | Opaque UID, org, requester, kind, target kind/UID, home kind/UID, level, term, justification, timestamps, policy revision, threshold, state, version, optional grant to extend | Resolve target/home on the server. Reject ambiguous, deleted or mismatched references. Require signed-in human identity and a nonblank short reason. |
| Submission snapshot | Request UID, limited target label, restricted inventory fields, resolved user IDs, contact-point UID and Slack destination details | Immutable evidence of routing. Apply current viewer permissions field by field on preview and every read including notifications. Store only allowlisted description, path, tags, child dashboard inventory, data source configuration and contact fields from FR-004. |
| Decision and history | Request UID, ordered event sequence, actor type and ID, timestamp, channel, action, optional reason and associated grant | Append only. Unique human vote per request and Grafana user across channels. System actor for verified schedule decisions. Use sequence to break timestamp ties. |
| Grant | UID, unique originating request UID, beneficiary, owning org, entitlement key and value, start, optional end, state, version, end reason, reminder generation | One grant per successful original approval. Many approved extension requests may reference it. Only explicitly permitted permanent team membership has a null end. |
| Entitlement contribution | Grant UID, org, beneficiary, entitlement type, target UID, granted value, applied revision | Unique contribution per grant and entitlement. Elevation targets the org even when its approval home is a folder. |
| Entitlement projection | Unique org/user/entitlement/target key, independent assignment and revision, effective value, desired and acknowledged write revisions | Capture the independent direct assignment before the first contribution. Subsequent standing changes update it, including equal-value writes. Preserve external membership ownership and team admin status. |
| Delivery and inbox | Immutable event ID, request or grant, org, recipient or contact point, channel, delivery state, attempts, due time and external message binding | Unique delivery per event, destination and channel. Bind a Slack action to workspace, channel, message and request. Inbox records identify the recipient and read state. |

Home selection is deterministic. Dashboards and dashboard-originated elevation use their containing folder, or the owning org for a root dashboard. Folder, team and data source requests use the target as home. Other elevation uses the owning org. Validate levels against the request kind. A finite term is positive and at most the minimum of policy, instance and 24-hour limits. The instance default maximum is eight hours. Apply the same bounds to policy defaults. A nonmember can submit only an enabled cross-org resource request with an unambiguous owning org. Recheck the applicable restrictions before application.

## State changes and serialization

| From | Event and guard | Result |
| --- | --- | --- |
| Pending | Eligible distinct human approves below threshold | Append vote. Remain Pending. |
| Pending | Final eligible approval or verified delegated on-call approval | Close voting once. Apply the grant, or extend the linked active grant. Expose Approved access after application succeeds. |
| Pending | Eligible human denies, or requester cancels | Denied or Cancelled respectively. No grant. |
| Approved / active | Expiry deadline reached or currently authorized approver revokes | Remove this contribution and record Expired or Revoked on the request and ended or revoked on the grant. |
| Active grant | Approved extension, same beneficiary, home and entitlement, deadline still in future | Preserve UID. Add approved term to the former deadline. Link both requests and reschedule reminder and expiry using the new generation. |
| Pending extension | Linked grant expires or is revoked first | Close as Cancelled with cause and actor in history. A fresh request is required for new access. |

Use one transaction with conditional state/version updates for votes, finalization, history and queued work. Serialize against the linked grant as well for an extension, expiry or revocation. Never extend a past deadline even if the worker has not claimed it. A late decision reports the stored result. Exclude the requester before counting eligible humans. Recheck live decision authority and target/home before accepting a vote. A revoked or transferred target cannot be granted from a stale snapshot.

## Applying ordinary access

Group active contributions by exact entitlement key. Project the highest supported direct level or basic role across standing and active assignments, and the union of ordinary membership sources. Preserve independent team, inherited and built-in grants through their own native paths. On the first approved cross-org resource grant add missing membership with None as a standing assignment. This membership survives expiry. Do not rewrite the role of an existing member.

Serialize ordinary permission, membership and org-role writes with projection updates, including bulk edits, provisioning and sync paths. Always record the caller's independently intended assignment even when the resulting effective value stays the same. On cleanup recompute from that latest assignment and all remaining active contributions. Preserve normal validation and last-org-admin safeguards. Exercise equal-value writes and overlapping grants ending in both orders.

Use the same database transaction where native writes share the store. For an API-backed native write, persist desired revision and application intent first, conditionally reconcile on the authoritative resource version, and acknowledge only after observing the intended state. Make retries and stale workers harmless with the entitlement revision. Track internal applying/reverting progress separately from public decision history. Bump the beneficiary's authorization generation on each effective change. Bind cached role, membership and permission loads to the authoritative generation across Grafana replicas so the next request receives current rights.

Index pending inbox entries by org, approver, state and request UID, personal history by requester, state and UID, grants by active state and deadline, and deliveries by state and due time. Claim due work with a version predicate and expiring lease. The worker runs even when new submissions are disabled. A reminder is due 15 minutes before the deadline or immediately at activation for shorter terms. Deduplicate reminders per grant deadline generation. Recover overdue work on startup; validate lease recovery, stale reminder suppression and grant cleanup with multiple workers and a controlled clock.
