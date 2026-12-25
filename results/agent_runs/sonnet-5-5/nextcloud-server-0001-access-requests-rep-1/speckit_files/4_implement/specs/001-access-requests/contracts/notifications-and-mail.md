# Notification, Mail, Activity, Audit Contracts

## Notifications (app `files_sharing`)
| Subject | Recipient | Parameters | Actions |
|---|---|---|---|
| `access_request_created` | each decider | requestId, requester name/type, level, message, file | Approve (requested level), Approve as View, Decline |
| `access_request_approved` / `_declined` / `_expired` | local requester | file, level, decider/note | link to item (approved) |

Object type `access_request`, id = request id. Dismissed for all deciders on first decision, withdrawal or expiry. Names and messages are passed as plain-text parameters.

## Mail (via `IEMailTemplate`)
- To deciders: requester name, avatar, message, level; three buttons pointing to `decide/{deciderSecret}` landing page (one secret per decider).
- To requester: confirmation with status-page link (`status/{statusToken}`); mailbox verification link for email requesters; approval mail with share link (email share), decline/expiry notices.
- Never include the decider secret in requester mail or vice versa.

## Activity
Types: `access_request_created|approved|approved_auto|declined|withdrawn|expired|rule_added|rule_removed` on owner and decider streams.

## Audit (`admin_audit`)
Same events, fields: requester type and identifier, file id and path, level, decider, share id.

## Events (`OCA\Files_Sharing\Event`)
`AccessRequestCreatedEvent`, `…DecidedEvent`, `…WithdrawnEvent`, `…ExpiredEvent`, `AccessRuleAddedEvent`, `AccessRuleRemovedEvent`. Notification, activity and audit listeners subscribe to these.
