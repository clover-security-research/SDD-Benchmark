# Contract: Notifications, emails, Activity, audit and PHP events

## Nextcloud notifications (`app = files_sharing`, `objectType = access_request`, `objectId = request id`)

| Subject | Recipient | Parameters (rich object) | Actions |
|---|---|---|---|
| `access_request_new` | each notified decider (one per request, FR-015) | `requester` (`user` / `email` / `user` with `server`), `file` (rich `file` object: id, name, path from the **decider's** view), `level`, `message` (plain), `verified` | **Approve** (`POST /ocs/v2.php/apps/files_sharing/api/v1/access-requests/{id}/decision` with `{action:'approve', via:'notification'}`, primary), **Approve as View only** (`{action:'approve', level:'view'}`), **Decline** (`{action:'decline'}`) |
| `access_request_decided` | local requester | `decision` (approved/declined), `level`, `file` (only when approved), `note` | – (link to the item when approved) |
| `access_request_submitted` | local requester | `statusUrl` | – (link: the status page) |
| `access_request_expired` | local requester | `level` | – |

- The Notifier re-checks in `prepare()`. If the request is no longer pending, or the recipient is no
  longer a decider, it throws `UnknownNotificationException` so stale notifications disappear.
- Dismissal: after a decision, withdraw, replace or expiry, call `markProcessed()` for
  `(files_sharing, access_request, id)` for every user (FR-018, FR-029).
- The "Approve" label shows the effective level: "Approve (Edit)", or the highest grantable level per FR-015.

## Emails (`IMailer`, `IEMailTemplate`)

| Template ID | To | Content | Buttons (URLs) |
|---|---|---|---|
| `files_sharing.AccessRequest.Decider` | each decider (once) | requester name, type, "unverified" marker, item name, level, message (escaped, no autolink) | Approve / Approve as View only / Decline → `/access-request/decide/{deciderToken}?action=…` (confirmation page only) |
| `files_sharing.AccessRequest.Confirm` | email requester | "Confirm your request" | **Confirm and see your request** → `/access-request/status/{statusToken}` |
| `files_sharing.AccessRequest.Submitted` | local requester with an email address | "Request sent" | **See your request** → status page |
| `files_sharing.AccessRequest.Decided` | email requester | approved: the share link comes from the normal `sharebymail` share email to the confirmed address; this mail only says "approved, see the separate email". Declined: note. | **See your request** |
| `files_sharing.AccessRequest.Expired` | email requester | expired | **See your request** |

- Decider and requester tokens are never in the same email (FR-016).
- Decider emails go to the user's primary email address (`IUser::getEMailAddress()`). If none is set,
  only the notification is sent.
- Plain-text and HTML parts are both produced by `IEMailTemplate`. User strings are passed as
  text only.

## Activity (`files_sharing`, type `access_requests`, setting `AccessRequestsSetting`)

| Subject | Affected users | Rendered (owner/decider view) |
|---|---|---|
| `access_request_created` | owner + notified deciders | "{requester} requested {level} access to {file}" |
| `access_request_approved` | owner + deciders + local requester | "{decider} approved {requester}'s request for {file} ({level})" |
| `access_request_auto_approved` | owner + deciders + local requester | "{requester} was approved automatically for {file} (View, rule by {creator})" (FR-023) |
| `access_request_declined` | owner + deciders | "{decider} declined {requester}'s request for {file}" |
| `access_request_withdrawn` | owner + deciders | "{requester} withdrew their request for {file}" |
| `access_request_expired` | owner + deciders | "The request by {requester} for {file} expired" |
| `access_request_rule_added` / `_removed` | owner + deciders of the folder | "{actor} added/removed an automatic approval rule on {folder}: {group\|domain}" |

## PHP events (`OCA\Files_Sharing\AccessRequest\Event\*`, all `OCP\EventDispatcher\Event`)

| Event | Payload |
|---|---|
| `AccessRequestCreatedEvent` | `AccessRequest` entity (status pending, resolved owner and path) |
| `AccessRequestDecidedEvent` | entity, `?IShare $share`, `?string $deciderUid`, `?AutoApproveRule $rule` |
| `AccessRequestWithdrawnEvent` | entity |
| `AccessRequestExpiredEvent` | entity, reason (`timeout` / `item_gone` / `requester_gone`) |
| `AccessRequestRuleAddedEvent` / `AccessRequestRuleRemovedEvent` | rule entity, actor uid |

The events are emitted only after the DB commit. Consumers:
- `files_sharing` Activity publisher listener.
- `apps/admin_audit/lib/Listener/AccessRequestEventListener.php`. It is registered in
  `admin_audit`'s `Application::register()` with
  `class_exists(...)` guards like the other optional-app listeners. Log line format (FR-035):
  `Access request "%s": %s by %s (%s) for file id %s (%s) at level %s; decider: %s; share id: %s`.

## Capability and initial-state keys (frontend contract)

- `capabilities.files_sharing.access_requests.{enabled,email,federated,rules}`
- `files_sharing/accessRequest`, `files_sharing/accessRequestStatus`,
  `files_sharing/accessRequestDecision` (decision page), `files_sharing/loginAccessRequestUrl`.
