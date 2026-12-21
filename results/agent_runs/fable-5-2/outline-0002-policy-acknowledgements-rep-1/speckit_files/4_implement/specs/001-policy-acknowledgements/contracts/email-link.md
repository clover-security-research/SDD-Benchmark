# Contract: Email Acknowledge link and page

**Feature**: [../spec.md](../spec.md) (FR-021 to FR-025) | **Research**: [../research.md](../research.md) R7 | **API**: [api.md](./api.md)

## Link

```text
{team.url}/acknowledge/{token}

token   = base64url(memberId) "." base64url(mac)
mac     = HMAC-SHA256(linkKey, "ack-link:v1:" || memberId || ":" || linkNonce)
linkKey = HMAC-SHA256(SECRET_KEY, "policy-acknowledgement-link")
```

- `memberId` is the id of the person's `acknowledgement_audience_members` row, so a token belongs to exactly one person on exactly one request.
- `linkNonce` is 32 random bytes stored on that row and never returned by any API.
- The token is derived when an email is rendered. It is not stored.
- The same token appears in the first email, every reminder and every round, and stays valid for as long as the conditions below hold. It has no expiry of its own.
- Replacing `linkNonce` or deleting the member row invalidates it.

The link is placed only in emails sent to the person's registered address. It is never placed in in-app notifications, chat notifications, webhooks, socket events or API responses.

## Conditions for a working link

Checked on every call to `acknowledgements.email_info` and `acknowledgements.email_confirm`:

1. The token parses, the member row exists, and the MAC matches (constant-time comparison).
2. The installation switch, plan entitlement and workspace preference are all on.
3. The workspace is not suspended or deleted.
4. The request is `open`.
5. The member row has `removedAt` null and `accessState = ready`.
6. The user is not suspended and not deleted.
7. At least one covered document is active, published, and not archived or deleted. Documents that fail this are left out of the response; confirm refuses them.

If any condition fails the response is the uniform `404`. It does not vary with which condition failed, and nothing is recorded.

## Page behaviour (`/acknowledge/:token`, `app/scenes/Acknowledge`)

1. The route renders outside the authenticated layout. It does not read or change the session, and does not load workspace data stores.
2. On load it reads the token, replaces the address with `/acknowledge`, and calls `acknowledgements.email_info`. Loading the page records nothing.
3. It shows, in this order: "This acknowledgement is for **{name}**", the requester, message and due date, then each covered document's title and text.
4. Under each document that is not yet confirmed: a typed-name field when required, and the button **I’ve read and understood**. For a policy pack each document has its own button.
5. Pressing the button calls `acknowledgements.email_confirm` with the `contentHash` that came with the text on screen.
6. After success: "Thanks, {name} — your acknowledgement was recorded", with the policy text still shown. For a pack, progress such as "3 of 13 documents confirmed".
7. A document already confirmed in this round shows "You confirmed on {date}" and no button.
8. On `409 content_changed`: the page shows the new text with the notice "This policy changed while you were reading. Review it and confirm again."
9. On the uniform `404`: "This link is no longer active." with no further detail and no policy text.

The page offers no editing, comments, history, search, navigation to other documents, or names of other people. Links to other workspace documents inside the policy text are shown as plain text. Mentions are shown as plain text.

## Response headers

| Where | Header |
|---|---|
| `/acknowledge/*` page | `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow` |
| `acknowledgements.email_info`, `acknowledgements.email_confirm` | `Cache-Control: no-store` |

## Emails that carry the link

| Template | When | Content |
|---|---|---|
| `AcknowledgementRequestEmail` | Person added to the audience in a round; new round | Requester's name, message, due date, first 600 characters of the policy, **Open policy** button (document URL, sign-in required), **Acknowledge** button (the link) |
| `AcknowledgementReminderEmail` | 3 days before due, on the due date, weekly after; Nudge | Same content, reminder wording |

Both are sent regardless of notification preferences, carry no unsubscribe link and no tracking pixel, and are skipped by `beforeSend` unless the request is open, the feature is enabled, and the recipient is still outstanding, `ready` and active.

`AcknowledgementRecordedEmail` (in-person notice) names the recorder and the policy and links to the document. It carries no Acknowledge link.
