# Contract: Email link page

A server-rendered page at a fixed path on the workspace's own URL. No JavaScript, and no sign-in. Covers FR-022 to FR-025.

```text
GET  /acknowledge?request=<uuid>&user=<uuid>&token=<hex>[&document=<uuid>]
POST /acknowledge      (form: request, user, token, document, round, versionId, typedName)
```

`token` is `HMAC-SHA256(request.linkSecret, "<requestId>:<userId>:acknowledge")`, compared with `safeEqual`. The route is registered before the share routes and the app catch-all.

## Checks, in this order

1. The address is under the limit of 20 invalid attempts in 10 minutes. If not: `429`.
2. The request exists and the token is valid. If not: count an invalid attempt.
3. The request is open and not paused.
4. The person is a recipient of the current round, and is not suspended or deleted.
5. The person can `read` the covered document.

Failures of 2 to 4 give the **same** page and `404`: "This link is no longer active". It has no name, title or text. Failure of 5 gives a page that says access is needed, also without a name, title or text. Valid links are never rate limited, because many people can share one address.

## GET

Never records a confirmation. It may store the displayed text as an unconfirmed version, once per distinct text. `HEAD` behaves the same without a body.

| Situation | Page |
|---|---|
| Outstanding | "Confirming as **Ana Ruiz**. If you are not Ana Ruiz, do not confirm.", message, due date, title, policy text, typed name if required, **I've read and understood** |
| Document already confirmed | When and how it was recorded, and the policy |
| Pack | Also "3 of 13 documents confirmed" and a link to the next document |

Without `document`, the page shows the first document still to confirm. A `document` that is not covered by the round counts as an inactive link.

## POST

Runs the same checks, then `acknowledgementCreator` with method `email`. The request address and browser are recorded.

| Result | Response |
|---|---|
| Recorded, or recorded before | `303` to the GET page, which says "Thanks, Ana — your acknowledgement was recorded" and shows the policy. For a pack, it leads to the next document |
| Earlier round, or version no longer stored | The current text with a notice. Nothing is recorded |
| Typed name missing | The same page with an error at the field. Nothing is recorded |

The token itself authorizes the action, so no session or CSRF token is used. A session in the browser is ignored, and none is created.

## Response rules

| Header | Value |
|---|---|
| `Cache-Control` | `private, no-store` |
| `X-Robots-Tag` | `noindex, nofollow` |
| `Referrer-Policy` | `no-referrer` |
| `Content-Security-Policy` | `script-src 'none'; frame-src 'none'; form-action 'self'; frame-ancestors 'none'` with the usual image and style sources |

- Text is rendered with `ProsemirrorHelper.toStaticHTML`. Embeds are shown as links. External links use `rel="noopener noreferrer nofollow"`.
- Private attachments in the text are signed for one hour. No other file or document can be reached.
- The page uses the person's language, has one `h1`, a labelled field, visible focus, and works at 320 pixels wide.
- Tokens must not appear in logs or error reports.
