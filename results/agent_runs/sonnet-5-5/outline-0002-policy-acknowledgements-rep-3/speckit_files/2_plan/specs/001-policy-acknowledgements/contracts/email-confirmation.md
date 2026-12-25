# Contract: Email confirmation (unauthenticated)

SPA route: `GET {teamUrl}/acknowledge/:token` serves the app shell; it never records anything.

Token: base64url `requestId.userId.signature`, signature = HMAC-SHA256(`SECRET_KEY`, `acknowledge:<requestId>:<userId>`). Verified with constant-time compare. Not round-scoped.

| Endpoint | Method | Body | Result |
|---|---|---|---|
| `acknowledgementConfirmations.info` | POST | `token` | `{ person:{name}, request:{title,dueDate,message,requireTypedName,status}, documents:[{id,title,text(read-only), confirmed, confirmedAt?}], state }` where `state` is `open`, `already_confirmed`, `closed`, `withdrawn`, `disabled`, `left`. Read-only; records nothing. |
| `acknowledgementConfirmations.confirm` | POST | `token`, `documentId?` (required per document for packs), `typedName?` | `{ acknowledgement }` with method `email`; no-op returning the existing record on repeat |

Rules: invalid/altered/foreign token ⇒ uniform `404`-style response with no detail. Closed, withdrawn, feature disabled, or inactive recipient ⇒ `info` returns an explanatory `state` (no document text) and `confirm` refuses. Typed name required when the request requires it. Packs: the page lists covered documents and records only those the person acts on. Rate-limited (`TwentyFivePerMinute`), CSRF-exempt because token-authenticated, response headers `Cache-Control: no-store` and `X-Robots-Tag: noindex`, `Referrer-Policy: no-referrer`. IP and user agent recorded.

Email: subject "Please confirm: <title> (due <date>)"; buttons **Open policy** (`{teamUrl}{doc path}`) and **Acknowledge** (the link above); excerpt = first 600 characters of the plain text.
