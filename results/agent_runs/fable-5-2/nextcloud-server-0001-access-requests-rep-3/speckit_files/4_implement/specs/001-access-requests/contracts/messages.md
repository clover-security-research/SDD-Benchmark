# Contract: Notifications, Emails, Activity, Audit, Metrics, CLI

**Feature**: `001-access-requests`

## In-app notifications

App `files_sharing`, object type `access_request`, object id = request id. Prepared by `OCA\Files_Sharing\Notification\Notifier`.

| Subject | Recipient | Content | Actions |
|---|---|---|---|
| `access_request_new` | every current decider | requester (verified identity; self-provided / remote name labelled), avatar where available, message, requested level, item name | "Approve" → `POST …/access-requests/{id}/approve` (only when the recipient may grant the requested level); "Approve as View only" → `POST …/approve?level=1` (only when the requested level is above View); "Decline" → `POST …/decline` |
| `access_request_approved` | local requester | granted level; "View was granted automatically" for rule approvals; link to the item | — |
| `access_request_declined` | local requester | decline note if any | — |
| `access_request_expired` | local requester | — | — |

- `prepare()` re-checks at render time: for `access_request_new`, if the request is no longer pending or the recipient is not a current decider, it throws `AlreadyProcessedException` so the notification disappears.
- When a request leaves `pending`, all `access_request_new` notifications for it are marked processed for every user.
- A replaced pending request re-notifies deciders at most once per hour.
- Notification actions are plain OCS calls; the server applies the same checks as for any other client.

## Emails

Built with `IMailer::createEMailTemplate()`. Every email shows the public reference. Requester-supplied and remote-supplied text is inserted as plain text only.

| Mail | To | Contains | Never contains |
|---|---|---|---|
| Confirm your address | address typed into the public form | fixed text, instance name, reference, confirmation link | name, message, Cloud ID or any other submitted text; item details |
| Request received | confirmed address; local requester's account address | status link ("See your request"), requested level, reference | item details, deciders |
| New request (decider) | owner and individually-shared deciders (all deciders when none are group/team-derived) | requester identity, message, requested level, item name, reference; buttons Approve / Approve as View only / Decline carrying **that decider's** decision token (or sign-in links when email decisions are off) | the requester's status token; any other decider's token |
| Approved | non-local requester (confirmed address) | granted level, whether it was automatic, status link | the share link (email shares are delivered by the ordinary share-by-mail message, to the confirmed address only) |
| Declined / Expired | non-local requester | decline note; status link | item details |

## Activity

New setting `access_request` and provider `OCA\Files_Sharing\Activity\Providers\AccessRequests`, registered in `appinfo/info.xml`. Affected users: the owner and current deciders. Object: the file.

Subjects: `access_request_created`, `access_request_approved` (by whom, level, channel), `access_request_auto_approved` (rule, creator), `access_request_declined`, `access_request_withdrawn`, `access_request_expired`, `access_request_rule_added`, `access_request_rule_removed`.

## Events and audit log

Typed events in `OCA\Files_Sharing\Event`, dispatched after the change is committed:

| Event | Payload |
|---|---|
| `AccessRequestCreatedEvent` | request (dispatched on activation, i.e. after confirmation for public requesters) |
| `AccessRequestDecidedEvent` | request, actor uid, approved?, granted level, channel, rule id, share |
| `AccessRequestWithdrawnEvent` | request, replaced? |
| `AccessRequestExpiredEvent` | request |
| `AccessRequestRuleAddedEvent` / `AccessRequestRuleRemovedEvent` | rule, actor uid |

`apps/admin_audit` adds `Listener\AccessRequestEventListener`, writing one line per event with: requester type and identifier, file id (and path when routable), requested and granted level, decider, decision channel (`app`, `email link`, `rule`), resulting share id, public reference. Requests that were never routable are logged on creation with the file id only.

## Metrics

`OCA\Files_Sharing\OpenMetrics\AccessRequestsMetric` (registered in `info.xml` next to `SharesCountMetric`; exposed only when the admin enables the metrics endpoint):

- requests by requester type and state
- decisions by channel (share of email and automatic decisions)
- median seconds from activation to decision, last 30 days
- internal link opens and how many ended "not found"

## Background jobs

| Job | Type | Purpose |
|---|---|---|
| `AccessRequest\BackgroundJob\ActivateAccessRequestJob` | queued | resolve the item, optional avatar lookup, evaluate rules, compute deciders, notify and mail |
| `AccessRequest\BackgroundJob\SendConfirmationMailJob` | queued | confirmation mail for public submissions |
| `AccessRequest\BackgroundJob\AccessRequestMaintenanceJob` | timed, daily | expire pending requests, delete unconfirmed rows older than 24 h, drop notifications of people who are no longer deciders, purge finished rows after 90 days |

## Command line

`occ sharing:access-requests:show <reference>` — for support staff with shell access: prints state, requester, item id and decision of the request with that public reference. Read-only.
