# Contract: Acknowledgement emails, link token and confirm page

**Feature**: `001-policy-acknowledgements` | Related: [api.md](./api.md) (`acknowledgements.emailInfo`, `acknowledgements.emailConfirm`), [research.md](../research.md) R5, R6 and R11.

## Emails

| Template (`server/emails/templates/`) | Trigger | Subject |
|---|---|---|
| `AcknowledgementRequestedEmail` | Member added (create, group join, audience update) or new round | `Please confirm: <title> (due <date>)` |
| `AcknowledgementReminderEmail` | Slot `due-3d`, `due`, `week-<n>`, or a nudge | `Reminder: please confirm <title> (due <date>)`, or `Overdue: …` after the due date |

**Body** (both templates, mobile-first, existing email components):
- The owner's name and the optional message.
- The due date, formatted in the recipient's timezone.
- An excerpt: the first 600 characters of the starting document's plain text (`DocumentHelper.toPlainText`). It isn't localised (spec assumption). For packs, the body also says "and N more documents".
- **Open policy**: a link to `${team.url}${document.path}`.
- **Acknowledge**: a link to `${team.url}/acknowledge/${token}`.
- The footer explains why the person got the email. There is no unsubscribe link (FR-021).

**Send-time guard (`beforeSend`)**: Reload the member, request, user and team. Return `false` unless all of these hold:
- The request is open.
- The member isn't removed.
- The member is outstanding in the round the email was built for.
- The user is active.
- The feature is enabled.
- The delivery ledger row exists and isn't suppressed.

**Language**: `user.language`.

## Token

```text
token   = payload "." signature
payload = base64url(audienceMemberId + ":" + round)
signature = base64url(HMAC_SHA256(env.SECRET_KEY,
            "acknowledgement:" + teamId + ":" + requestId + ":" + audienceMemberId + ":" + round))
```

- The server decodes the payload, loads the member and its request, recomputes the signature from DB values and compares it with `safeEqual`.
- No server-side token state is kept. Validity comes only from current DB state:

| Check | Failure `reason` |
|---|---|
| Malformed payload, unknown member, or bad signature | `invalid` |
| `round !== request.round` | `superseded` |
| `request.state === "closed"` | `closed` |
| `request.state === "withdrawn"` | `withdrawn` |
| `member.removedAt` set | `removed` |
| User suspended or deleted | `inactive_user` |
| `!AcknowledgementHelper.isEnabled(team)` | `disabled` |

Checks run in table order and the first failure wins. Except for `invalid`, reasons are revealed only after the signature has been verified.

## Confirm page — `/acknowledge/:token`

- **Route**: a client route in `app/routes/index.tsx`, mounted for both anonymous and signed-in sessions (signed-in users don't need to sign in to use it). It's lazy loaded from `app/scenes/AcknowledgeConfirm/`.
- **GET behaviour**: The server returns the SPA shell only. **No API call or record happens on page load from the server side.** The client calls `acknowledgements.emailInfo` after mount. A scanner that fetches the URL gets HTML without executing anything that writes (US2-AS5).
- **Layout** (mobile-first, accessible):
  - Header: team name and logo.
  - Identity line: "Confirming as **Ana Ruiz** — not you? Don't confirm."
  - Message and due date.
  - The covered document(s) in a read-only `Editor` with no comments, navigation, search, sharing, or links to other workspace documents. For packs, every covered document is shown in order with headings.
  - A name field when `requireTypedName` is set (`aria-required`, labelled "Type your full name").
  - A single primary button, **I've read and understood**. It is disabled until a required name is non-empty.
- **On confirm**: `acknowledgements.emailConfirm` with `versions` from the loaded `updatedAt` values.
  - 200: "Thanks, Ana — your acknowledgement was recorded."
  - 409 `DocumentChanged`: reload the content and show "This policy was updated. Please review the latest version before confirming."
- **Already confirmed**: Show "You confirmed on <date>" with the policy text and no button (US2-AS3).
- **Invalid link**: Show a friendly message per `reason`, with no policy text, and a **Sign in** link to `${team.url}` for `superseded`, `closed` and `removed`.
- **Headers**: Responses for this route add `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex`, so the token doesn't leak through referrers or search indexes.
