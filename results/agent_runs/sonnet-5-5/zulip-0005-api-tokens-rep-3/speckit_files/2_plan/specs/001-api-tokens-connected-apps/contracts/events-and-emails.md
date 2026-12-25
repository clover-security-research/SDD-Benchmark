# Events, notifications and emails

**Event queue (Tornado)**: a channel-limited token's queue only carries `message`, `update_message`, `delete_message`,
`reaction`, `update_message_flags` events for allowed channels (+ `heartbeat`), never DM events; `all_public_streams`
is refused. On revoke/channel change/expiry change the token's queues are dropped (`BAD_EVENT_QUEUE_ID`).
`realm`/`register` payloads for the web app gain the three realm settings; `api_token` events keep the settings lists live.

**Notification-bot DMs**: approver notification on submit (link `/connect/{id}`), requester outcome (approved/declined),
hook failure after retries. **Emails** (`zerver/templates/zerver/emails/`): `api_token_receipt` (name, scopes, channels, expiry,
zuliprc template with `key=<YOUR_TOKEN_SECRET>`), `api_token_expiry_reminder` (7 d and 1 d; to the token's user and the
requester). No message ever contains a secret.
