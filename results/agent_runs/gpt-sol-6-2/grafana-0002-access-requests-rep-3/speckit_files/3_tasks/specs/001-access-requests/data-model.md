# Data Model — Access Requests & Just-in-Time Access

Use Grafana SQL migration conventions. Every domain lookup carries the owning org. Use server-generated opaque request and grant IDs, UTC timestamps and integer seconds for durations. Membership and target identifiers reference existing Grafana entities.

| Entity | Fields and relationships |
| --- | --- |
| Approval policy | Unique org and home kind/UID, revision, configured approver user/team IDs, quorum (1 or 2), allowed kinds, default and maximum seconds, permanent-team flag, org enable/elevation flags for org defaults, same-org Slack contact point reference, optional schedule source |
| Schedule source | Policy reference, provider and region, schedule ID or authorized destination reference, email extraction configuration, encrypted credentials or secret reference. Cache by org, policy ID and revision with fetch time and freshness limit |
| Access request | ID, org, requester, typed target and home, optional context dashboard UID, level, trimmed justification, duration or permanent selection, status and revision, policy snapshot, candidate IDs, routing problem, optional linked grant ID, timestamps |
| Resource summary | Immutable request snapshot with identifiers and disclosure-approved labels, effective limits and safe routing summary. Evaluate viewer disclosure at read and delivery time. Omit protected metadata, approver identities and destinations unless the viewer has separate authorization |
| Decision | Request ID, Grafana actor or schedule evidence reference, approve/deny, channel, creation time. Uniqueness on request and actor. A system actor is valid only for verified single-approval schedule decisions |
| Access grant | Grant ID, original request ID (unique), grantee, org, entitlement references, start, optional end, lifecycle state/version, last application or removal error and active deadline revision |
| Entitlement and contribution | Org, grantee, entitlement kind and target, independent baseline and revision, per-grant contribution, applied revision and reconciliation intent. Preserve role None membership provisioned for cross-org access |
| Delivery | Event ID, channel, recipient or contact point, request or grant ID, event revision, idempotency key, retry and lease state, and Slack message reference when available |

## Validation and lifecycle

- Resolve typed targets using owning-org context. Validate the explicit home against target and context. Validate enabled state, allowed kind and level, and membership for team and elevation. Cross-org resource requests require the instance switch and a supported resource.
- Require a nonempty justification after trimming, capped at 500 characters. Require either positive seconds up to the lower of policy and instance limits or explicit permanence for policy-enabled team Member requests. Validate policy defaults against policy and instance limits. Instance cap defaults to eight hours and accepts at most 24 hours.
- New requests start Pending. A valid denial moves to Denied. First approval under quorum two leaves Pending. Final approval moves to Applying. Successful reconciliation moves to Ready and starts the grant clock. Applying failures remain visible with a retry status and recorded diagnostics. Eligible denial or approval is serialized against the current request revision.
- Active grants move through removal processing to Expired or Revoked after successful reconciliation. Preserve the first accepted ending reason. Retry cleanup and retain failure history. Project the end reason to the original request and its linked extensions without changing historical decisions.
- A linked extension authorizes the same access and repeats review under current policy. At final approval, atomically require an active, unexpired grant and move its deadline to the earlier of old end plus approved duration and approval time plus effective cap. Require a strictly later deadline. An invalidated pending extension closes as Grant ended if the parent ended, or Extension unavailable if the deadline cannot advance.
- Remind once per deadline revision at end minus fifteen minutes, or immediately if already within that window. Skip obsolete delivery jobs after extension or grant ending. Index pending requests by org, requester and state, and worker work by due time and state. Index grant deadlines and contributions by entitlement key.
