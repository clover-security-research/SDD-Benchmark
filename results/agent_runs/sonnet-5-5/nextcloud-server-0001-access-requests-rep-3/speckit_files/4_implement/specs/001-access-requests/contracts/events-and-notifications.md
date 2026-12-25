# Events, Notifications, Emails, Activity, Audit

## Typed events (`OCA\Files_Sharing\AccessRequest\Event`)

`AccessRequestCreated`, `AccessRequestApproved` (carries `automatic`, rule ID, rule creator), `AccessRequestDeclined`, `AccessRequestWithdrawn`, `AccessRequestExpired`, `AutoApproveRuleAdded`, `AutoApproveRuleRemoved`. Every event carries: request/rule ID, requester type + identifier, file ID + path, level, decider (if any), resulting share ID. Consumers: Notification listener (create/dismiss), Activity provider, `admin_audit` `SharingEventListener`, metrics.

## Notifications (`INotifier`, app `files_sharing`, object type `access_request`)

- Created per decider; subject params: requester name/avatar/unverified flag, item, level, message.
- Actions: `approve` (requested level), `approve_view`, `decline` — each a POST to the OCS endpoint.
- Dismissed for all deciders on any terminal state; requester (local) gets a "decision" notification, and an "expired" notification.

## Emails (`IMailer`, all content escaped; every mail shows the request reference number)

| Mail | To | Buttons / links |
|---|---|---|
| Request | each decider | Approve (requested level), Approve as View only, Decline → decide GET links (per-decider token) |
| Confirmation | requester (email/federated with email) | "See your request" → status link; throttled per address and per item |
| Verification | email requester | verify link |
| Decision | requester | status link; share link when approved |
| Expiry | requester | status link |

"Already answered by <name>" is rendered by the decide page when the request is no longer pending.

## Activity (`AccessRequests` provider, owner + decider streams)

created, approved, approved automatically (rule by <name>), declined, withdrawn, expired, rule added, rule removed.

## Audit log lines (`admin_audit`)

One line per event with requester type and identifier, file ID and path, level, decider, resulting share ID. Email decisions attribute the decider derived from the credential.
