# Contract: Email link and public acknowledge page

## Email (`server/emails/templates/AcknowledgementRequestEmail.tsx`)

- **Props**: `requestId`, `userId`, `round`, `kind` (`initial`, `reminder` or `nudge`) and `slot`.
- **Content**:
  - the owner's name and message
  - the due date, formatted in the recipient's language
  - the first 600 characters of `DocumentHelper.toPlainText(document)`
  - an **Open policy** button, which links to `document.url`
  - an **Acknowledge** button, which links to `${team.url}/acknowledge/${token}`
- `beforeSend` reloads the request, the audience row, the user and the team. It returns `false` when any of the following holds:
  - the request is not open, or the round has changed
  - the feature is disabled
  - the user is suspended or deleted
  - the user has already confirmed every covered document in the round
  - `accessStatus = cannot_open`
- Notification settings are not consulted. The email is transactional (FR-016).
- The template is not subscription-controlled, so there is no unsubscribe footer. The footer explains why the email was received.

## Token

```text
<requestId b64url>.<userId b64url>.<round>.<mac b64url>
mac = HMAC-SHA256(HKDF-SHA256(SECRET_KEY, salt=request.secret, info="acknowledgement-link"),
                  "ack:v1:" + requestId + ":" + userId + ":" + round)
```

- The mac is compared with `safeEqual`.
- The token has no time expiry. It is valid only while all of these hold:
  - the request is open
  - the round is current
  - the user is active and has an active audience row
  - the user can read the document
  - the feature is enabled
- The token is never written to logs, and `token` is in the sanitizer key list.

## Public page: `GET /acknowledge/:token` (SPA route, unauthenticated)

1. The page renders the SPA shell. The server responds with `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex, nofollow`. A GET has **no side effects**.
2. The client `POST`s `acknowledgements.preview`.
   - **Valid token**: the page shows "You're confirming as Ana Ruiz (a•••@example.com). Not you? Don't confirm." followed by the read-only policy content. It shows a typed-name field when the request requires one, and a **Confirm** button.
   - **Already confirmed**: the page shows "You confirmed on <date>" and the policy, with no button.
   - **Invalid token**: the page shows the neutral message "This link is no longer valid." and a **Sign in** link. No policy text is shown.
3. **Confirm** `POST`s `acknowledgements.confirmFromEmail`.
   - **Success**: the page shows "Thanks, Ana — your acknowledgement was recorded".
   - **409 version mismatch**: the page reloads the preview and asks the person to review the updated policy.
4. For packs, the page lists each covered document with its own Confirm button, and shows "N of M documents confirmed".
5. The page works without cookies, and the layout is mobile-first (SC-001).
