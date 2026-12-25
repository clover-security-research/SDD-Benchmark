# Contract: Notifications, Activity and audit log

## Notifications (app `files_sharing`, object type `access_request`, object id = request id)

| Subject | Recipient | Actions | Removed when |
|---|---|---|---|
| `access_request_new` | every current decider | Approve, Approve as View only (if requested level > View), Decline | request leaves pending |
| `access_request_approved` | local requester | open item | — |
| `access_request_declined` | local requester | — | — |
| `access_request_expired` | local requester | — | — |

Stored parameters are ids only. Rendered text comes from the request record at display time; requester name and message are plain text.

## Activity (owner and current deciders)

Types: `access_request_created`, `access_request_approved`, `access_request_auto_approved`, `access_request_declined`, `access_request_withdrawn`, `access_request_expired`, `access_request_rule_added`, `access_request_rule_removed`.

- `approved` names the decider, the level and "via email link" when applicable.
- `auto_approved` reads "approved automatically (rule by <creator>)".
- One Activity setting ("Access requests") controls stream and email for all types.

## Audit log

One `CriticalActionPerformedEvent` per event above. Parameters:

| Parameter | Present for |
|---|---|
| `requestId`, `reference`, `fileId` | all request events |
| `requesterType`, `requesterId` | all request events |
| `requestedLevel` | all request events |
| `decider`, `decidedVia` (`app` / `email` / `rule`), `approvedLevel`, `shareId` | approved, auto-approved |
| `decider`, `decidedVia` | declined |
| `ruleId`, `ruleCreator` | auto-approved, rule added, rule removed |
| `folderId`, `kind`, `value`, `actor` | rule added, rule removed |

Secrets and message text are never logged.

## Aggregate statistics

Counts only: requests by requester type, median time to decision, share decided by email, share auto-approved, internal-link "not found" rate.
