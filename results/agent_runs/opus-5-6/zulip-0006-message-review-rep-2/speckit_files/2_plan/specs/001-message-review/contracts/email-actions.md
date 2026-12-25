# Contract: Email Actions

## Emails

| Template | Recipient | Buttons |
|---|---|---|
| `held_message_waiting` | Sender, once per message | **View**, **Withdraw** |
| `messages_waiting_for_review` | One reviewer, up to 10 messages | **Approve**, **Reject**, **Open** per message |

| Setting | Effect |
|---|---|
| Organization disallows message content in email | No content, topic, sender or one-click links. Only a link to sign in. |
| Only the recipient disabled content | No content; buttons remain |

**Open** links to the item in the web app and requires sign-in.

## Link format

```text
https://<organization>/review/email/<action>#<token>
```

`<action>` is `view`, `withdraw`, `approve` or `reject` and only preselects a button. `<token>` is 32 random bytes, URL-safe base64. Only its SHA-256 hash is stored.

## Requests

`GET /review/email/<action>` returns the same static page for everybody. It does no lookup and changes nothing. Headers: `Referrer-Policy: no-referrer`, `Cache-Control: no-store`, `X-Robots-Tag: noindex`.

`POST /json/review/email/view` with `token` returns one of:

| `status` | Data |
|---|---|
| `pending` | Channel, topic, sender, rendered content, attachment **names**, `version`, `allowed_actions`, `changed_since_email` |
| `claimed` | The same data, no allowed reviewer actions |
| `resolved` | Outcome and time in the recipient's time zone. No content. Reviewers see "Already approved by the review team at 10:42". |
| `invalid` | Nothing else. Used for unknown, wrong-organization and no-longer-eligible links alike. |

`POST /json/review/email/act` with `token`, `action`, `version` and optional `reason`. Results are the error codes in [api.md](api.md#errors-for-a-decision), or success with the outcome.

## Rules

1. Allowed actions come from the stored purpose. `sender`: view, withdraw. `reviewer`: view, approve, approve and trust, reject.
2. Each request re-checks that the recipient is active and could do this when signed in.
3. Decisions apply to the version shown on the page.
4. Rendered images from uploads are replaced with file names; opening a file requires sign-in.
5. Both POST endpoints use CSRF protection and are rate limited by IP address.
6. The audit log records the link's recipient, source `email` and the link's row ID. The token is never logged.
