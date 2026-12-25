# Contract: notifications, emails, activity, audit, configuration

Everything here is produced by `files_sharing`. Free text supplied by requesters (name, message, note) is always passed as a parameter and rendered escaped; it is never concatenated into markup or subjects for unverified requesters.

## Notifications

App `files_sharing`, object type `access_request`, object ID = request ID.

| Subject | Recipient | Content | Actions |
|---|---|---|---|
| `request_created` | every current decider | requester (user rich object, or name + identifier marked "unverified"), item (file rich object), requested level, message; "owner is away" hint when applicable | `Approve` → `POST` A6 `action=approve`; `Approve as View only` → `POST` A6 `action=approve&level=view` (omitted when the request is for View); `Decline` → `POST` A6 `action=decline` |
| `request_approved` | local requester | item (file rich object), granted level | open item |
| `request_declined` | local requester | fixed wording, optional note; **no item details** | — |
| `request_expired` | local requester | fixed wording; no item details | — |
| `request_closed` | local requester | "The item no longer exists" | — |

- `request_created` notifications are marked processed for all users as soon as the request leaves `pending` or is replaced.
- The notifier throws `AlreadyProcessedException` when asked to render a `request_created` notification for a request that is no longer pending or for a user who is no longer a decider.
- Notification actions hit authenticated routes; the decider is the session user.

## Emails

| Email | To | Contains | Never contains |
|---|---|---|---|
| Decider: new request | each decider with an email address | requester name, identifier (+ "unverified"), inline avatar, message, level, item name, out-of-office hint, reference, three buttons linking to P3 with that decider's own decision token | requester token |
| Requester: confirmation | account address (local) or the typed address (email requesters) | fixed wording, reference, "See your request" → P2 | decision tokens; item details; for typed addresses also no name/message as entered |
| Requester: outcome (declined / expired / item gone) | as above | fixed wording, reference, status link; decline note only for local requesters' account addresses | item details, decider names |
| Requester: approved | local requesters with an address | fixed wording, reference, link to the item | — |
| Share delivery for email requesters | the typed address | the standard mail-share email sent by `sharebymail` | — |

Federated requesters receive the standard federated share on their server; no email is sent to them because no address is known.

## Activity

App `files_sharing`, type `access_request` (new setting "An access request for one of your files is made or answered", stream on, email off by default), object = the file. Affected users: owner and current deciders.

| Subject | Parameters |
|---|---|
| `access_request_created` | requester, level |
| `access_request_approved` | requester, decider, granted level |
| `access_request_auto_approved` | requester, rule creator ("approved automatically (rule by …)") |
| `access_request_declined` | requester, decider |
| `access_request_withdrawn` | requester |
| `access_request_expired` | requester |
| `access_rule_added` / `access_rule_removed` | actor, rule kind and value |

## Audit log

One `OCP\Log\Audit\CriticalActionPerformedEvent` per event.

| Operation | Parameters |
|---|---|
| `files_sharing.access_request.created` | reference, fileId, requesterType, requesterId, level |
| `files_sharing.access_request.approved` | + decider, channel (`app` \| `email`), grantedLevel, shareId |
| `files_sharing.access_request.auto_approved` | + ruleId, ruleCreator, channel `rule`, grantedLevel, shareId |
| `files_sharing.access_request.declined` | + decider, channel |
| `files_sharing.access_request.withdrawn` | reference, fileId, requesterType, requesterId |
| `files_sharing.access_request.expired` | + closeReason |
| `files_sharing.access_rule.added` / `.removed` | actor, folderId, kind, value, ruleId |

Tokens, messages and notes are not logged.

## Configuration

App config (`files_sharing`, declared in `Config\ConfigLexicon`):

| Key | Type | Default | Constraint |
|---|---|---|---|
| `access_requests_enabled` | bool | `true` | master switch |
| `access_requests_allow_email` | bool | follows mail-share availability | effective only while sharing by email is available |
| `access_requests_allow_federated` | bool | follows outgoing server-to-server sharing | effective only while that is allowed |
| `access_requests_allow_rules` | bool | `true` | |
| `access_requests_expire_days` | int | `30` | 1–90, validated on write |

System config (`config/config.php`, documented in `config/config.sample.php`):

| Key | Type | Default | Meaning |
|---|---|---|---|
| `access_requests.lookup_allowed_hosts` | list of host names | `[]` | Hosts that the federated identity lookup may contact even if they resolve to local or private addresses. Exact match; no wildcards. Does not affect any other outbound request. |

## Background jobs

| Job | Kind | Purpose |
|---|---|---|
| `NotifyDecidersJob` | queued, per request | compute deciders, create notifications, decision tokens and emails |
| `ExpireAccessRequestsJob` | timed, daily | expire old pending requests, purge closed requests after 90 days |

## Metrics

OpenMetrics family `access_requests` (opt-in via the instance's OpenMetrics endpoint): totals by requester type and state, decisions by channel, auto-approved total, median seconds to decision, internal-link opens total and not-found total.
