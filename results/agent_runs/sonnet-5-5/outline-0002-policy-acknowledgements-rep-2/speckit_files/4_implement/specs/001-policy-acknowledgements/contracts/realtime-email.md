# Contract: Websocket events and email

## Websocket events (privacy-split)

| Event | Audience channel | Payload |
|---|---|---|
| `acknowledgements.progress` | Document room | `{ requestId, confirmed, total, round }` only. |
| `acknowledgements.status` | `user-{id}` | The person's own status. |
| `acknowledgements.response` | Owner/admin per-request channel, authorized with the `manage` policy on join | Row data (name, method, time, device). Never sent to the document room. |
| `acknowledgements.closed` / `withdrawn` | Document room | `{ requestId }` |

## Emails

| Template | Trigger | Content |
|---|---|---|
| `AcknowledgementRequestEmail` | Create, ask again, join, reminder, nudge | Subject `Please confirm: <title> (due <date>)`. Owner message, due date, first 600 characters of the policy with an ellipsis marker when truncated (not translated), **Open policy** and **Acknowledge** buttons. Sent to outstanding members regardless of notification preferences, and transactional (ignores unsubscribe). |
| `AcknowledgementExportEmail` | Export complete | Download link for the ZIP. |

`beforeSend` reloads the recipient and request and skips sending when the user is suspended or no longer outstanding, the request is not open, or the feature is off. In-app and chat notifications ("acknowledgement requested") go through the Notification model and respect user settings.
