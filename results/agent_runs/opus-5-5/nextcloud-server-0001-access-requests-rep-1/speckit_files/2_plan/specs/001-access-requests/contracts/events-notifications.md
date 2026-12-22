# Contract: Events, notifications, Activity, audit and mail

## Typed events (`OCA\Files_Sharing\Event\AccessRequest\*`)

All extend `OCP\EventDispatcher\Event` and are dispatched with `IEventDispatcher::dispatchTyped()`
**after** the state change is persisted. Consumers: Activity publisher and notification handler in
`files_sharing`, `OCA\AdminAudit\Listener\AccessRequestEventListener` in `admin_audit`.

| Event | Payload (getters) |
|---|---|
| `AccessRequestCreatedEvent` | request (read-only DTO) |
| `AccessRequestVerifiedEvent` | request |
| `AccessRequestApprovedEvent` | request, `IShare` share, `?string` deciderUid, `?int` ruleId, `?string` ruleCreatorUid, `bool` automatic, `bool` upgrade |
| `AccessRequestDeclinedEvent` | request, deciderUid |
| `AccessRequestWithdrawnEvent` | request |
| `AccessRequestExpiredEvent` | request |
| `AccessRequestClosedEvent` | request, reason |
| `AccessRequestRuleAddedEvent` | rule, actorUid |
| `AccessRequestRuleRemovedEvent` | rule, actorUid |

The request DTO exposes: id, fileId, ownerUid, requesterType, requesterId, requesterName,
requestedLevel, decidedLevel, status, resultShareId. Messages and notes are **not** in audit logs.

## Audit log lines (`admin_audit`)

Format follows `OCA\AdminAudit\Actions\Action::log()`:

```text
Access request "%(id)s" %(event)s: requester %(requesterType)s "%(requesterId)s", file ID "%(fileId)s", path "%(path)s", level "%(level)s", decider "%(decider)s", rule "%(ruleId)s" by "%(ruleCreator)s", share ID "%(shareId)s"
Access request rule "%(id)s" %(event)s on folder ID "%(folderId)s" (%(kind)s "%(value)s") by "%(actor)s"
```

Path is resolved from the owner's user folder at logging time (`unknown` if not resolvable).

## Notifications (app `files_sharing`, `OCA\Files_Sharing\Notification\Notifier`)

| Subject | Recipient | Object | Rich subject | Actions |
|---|---|---|---|---|
| `access_request` | each decider | `access_request` / request ID | "{requester} requests {level} access to {file}" + message as plain-text message | Approve ({level}) → `POST …/access-requests/{id}/approve?source=notification` (primary); Approve as View only → `…/approve?level=view&source=notification`; Decline → `POST …/{id}/decline?source=notification`. Actions above the recipient's cap are omitted at `prepare()` time; if none remain except Decline, only Decline is shown. |
| `access_request_decided` | local requester | `access_request` / request ID | "{decider} approved your request for {file} ({level})" / "… declined …" + note / "Your request for {file} expired" / "… is no longer available" | none (link to `/f/{fileId}` on approval) |

`{requester}` is a `user` rich object for local users and a `highlight` object (name + Cloud ID /
email) otherwise; `{file}` is a `file` rich object only for recipients who can access the item.
On any terminal transition: `INotificationManager::markProcessed()` with app `files_sharing`,
object type `access_request`, object ID = request ID (removes all deciders' notifications).
`prepare()` throws `AlreadyProcessedException` if the request is no longer pending.

## Activity

Provider `OCA\Files_Sharing\Activity\Providers\AccessRequests`, setting
`OCA\Files_Sharing\Activity\Settings\AccessRequests` (group "sharing", default stream on, mail off).
App `files_sharing`, type `access_requests`, object type `files`, object ID = file ID. Recipients:
owner + current deciders.

Subjects: `access_request_created`, `access_request_verified`, `access_request_approved`,
`access_request_approved_auto` ("approved automatically (rule by {creator})"),
`access_request_declined`, `access_request_withdrawn`, `access_request_expired`,
`access_request_rule_added`, `access_request_rule_removed`.

## Mail (queued via `AccessRequestMailJob`, `IEMailTemplate`)

| Template ID | To | Content |
|---|---|---|
| `files_sharing.AccessRequest.Decider` | each decider with an email address | requester, item name, level, message (plain text), buttons Approve / Approve as View only / Decline → `/request/decide/{deciderSecret}?action=…` (only allowed actions) |
| `files_sharing.AccessRequest.Verify` | email requester | generic text, no item details, button → `/request/verify/{requesterSecret}` |
| `files_sharing.AccessRequest.Confirmation` | local requester (if email set); email requester after verification | "See your request" → `/request/status/{requesterSecret}` |
| `files_sharing.AccessRequest.Decided` | email requester on decline/expire/close; local requester with email | result + note; approval for email requesters is the standard share-by-mail email (contains the link) |

All user-supplied text goes through `addBodyText()` / escaped `addBodyListItem()`; never into HTML
unescaped. Subjects contain no requester-supplied text.
