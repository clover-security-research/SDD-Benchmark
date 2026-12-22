# Contract: Email Acknowledge link and public confirmation page

**Feature**: `001-policy-acknowledgements` | Decisions in [../research.md](../research.md) R8, R9, R18.

## Link format

```text
<team.url>/acknowledge/<payload>.<signature>

payload   = base64url("v1." + audienceMemberId + "." + round + "." + linkGeneration)
signature = base64url(HMAC-SHA256(K, payload))         // 43 chars, no padding
K         = HKDF-SHA256(ikm = env.SECRET_KEY, salt = "outline", info = "acknowledgement-link-v1", 32 bytes)
```

- Produced only by `AcknowledgementLinkHelper.url(member, round)` while rendering request and reminder emails.
- Verification uses a constant-time comparison (`safeEqual`). A malformed token, bad signature, unknown member, mismatched `linkGeneration`, `round ≠ request.currentRound`, request not `open`, member removed, user suspended or deleted, covered document archived or deleted, or the feature unavailable all produce **the same** response (FR-023): `AcknowledgementLinkInvalidError`, HTTP 404, `{ error: "link_invalid", message: "This link is no longer valid." }`.
- No secret is stored per link (FR-020).

## Client route

- `GET /acknowledge/:token` serves the SPA shell. It is registered in `app/routes/index.tsx` **outside** `<Authenticated>`, next to `/s/:shareId`.
- The server adds `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex` for this path. The request logger masks the token segment.
- A GET **never** records anything (FR-021, SC-005).

## acknowledgementLinks.info

- `POST /api/acknowledgementLinks.info`. **No authentication** (`auth({ optional: true })` is not used, and any session cookie is ignored for identity). CSRF verification is skipped because there is no cookie-authenticated identity, matching the `shares.info` behaviour.
- **Rate limits**: `TwentyFivePerMinute` per IP, plus 30 requests per 10 minutes per link (`ack-link:<memberId>`, `Redis.ephemeralClient`).
- **Body**: `{ token: string (≤ 512) }`
- **200**:
```ts
{ data: {
  recipient: { name: string };                 // "You are confirming as Ana Ruiz" (no email shown)
  team: { name: string; avatarUrl: string | null };
  request: {
    documentTitle: string; createdByName: string; message: string | null;  // plain text
    dueAt: string; requireTypedName: boolean;
  };
  documents: { id: string; title: string; content: ProsemirrorData; fingerprint: string }[];  // covered, ordered, "as of now"
  existing: { acknowledgedAt: string; method: "in_app" | "email" | "in_person" } | null;      // FR-024
}}
```
- When `existing` is not null the page shows "You confirmed on <date>" and the policy, and offers no Confirm button (US2-4).
- **404**: the generic invalid-link response. The page then shows "This link is no longer valid" and **Open policy**, which links to `<team.url>/doc/<id>` and requires sign-in. It shows no policy text.

## acknowledgementLinks.confirm

- `POST /api/acknowledgementLinks.confirm`. No authentication. Same rate limits as info, but `TenPerMinute` per IP.
- **Body**: `{ token: string, versions: { documentId: string, fingerprint: string }[], typedName?: string }`
- **Effects**: re-validates the token in the transaction and locks the member row. Compares the fingerprints of every covered document (409 `version_changed` with the fresh `documents` payload, so the page can re-render, FR-022). Records responses with `method: "email"`, the device IP and user agent and the version snapshots, using `ON CONFLICT DO NOTHING`. The context is built with `createContext({ user: member.user, authType: null, ip })` so events show the respondent as actor.
- **400**: `typedName` missing when required.
- **200**: `{ data: { created: boolean, acknowledgedAt: string, recipient: { name } } }`. The page shows "Thanks, <first name> — your acknowledgement was recorded" followed by the policy text (US2-2).

## Page behaviour (US2, US6-4)

1. Load: call `info`. While loading, show a spinner only. Nothing is recorded.
2. Show: the recipient banner, the requester's message (plain text), the due date, every covered document rendered read-only with the shared editor (`readOnly`, no comments, no collaboration), the typed-name field if required and a single **Confirm** button.
3. Confirm: call `confirm` with the fingerprints from step 1. On 409, replace the content, show "This policy changed — please review the current version." and keep the button. On 200, show the thanks message.
4. Mobile-first layout, since SC-001 requires under a minute on a phone. Large tap targets, and the button stays visible at the end of the content.
