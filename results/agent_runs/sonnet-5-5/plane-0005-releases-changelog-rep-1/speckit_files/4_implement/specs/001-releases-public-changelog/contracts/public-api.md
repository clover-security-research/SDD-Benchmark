# Contract: Public API (`plane/space`, no session required)

Base: `/api/public/changelog/<workspace_slug>/`. Unknown workspace, disabled changelog, unpublished or archived release → identical `404 {"error":"Not found"}` body and headers.

## Response classes (see research R7)
| Class | Trigger | Headers |
|---|---|---|
| anonymous | no session, no assertion | `Cache-Control: public, s-maxage=60`, `ETag`; identical for everyone |
| preview | valid session of workspace Member/Admin | `private, no-store`, `Vary: Cookie`; adds `preview: true` entries |
| audience | verified assertion | `private, no-store` |
Cache bypass is decided before any cache lookup.

## Endpoints
| Method & path | Notes |
|---|---|
| `GET /` | changelog meta (title, logo, accent, back link) + published releases newest first (paginated) with sections, sanitized HTML, reaction counts. Never includes audience-targeted content in anonymous class. |
| `GET /releases/<slug>/` | one release |
| `GET /feed.xml` | Atom, last 50 published, full HTML, anonymous class only; published only (A1) |
| `POST /subscribe/` | `{email}` → always `202 {"status":"ok"}`; throttled |
| `GET|POST /subscribe/confirm/?token=` | 48 h; expired → no effect (neutral page) |
| `GET|POST /unsubscribe/?token=` | one-click; immediate; supports `List-Unsubscribe-Post` |

### Widget (`X-Widget-Key` required, validated every request; stale/regenerated → 401 immediately; optional `Authorization: Bearer <assertion>`)
| `GET /widget/entries/` | latest 20 visible entries, `unread_count`; anonymous class cached ≤ 60 s keyed after key validation; assertion ⇒ `no-store` |
| `POST /widget/seen/` | clears unread for the reader |
| `PUT /widget/reactions/` | `{release, entry, emoji}` one per reader per entry (replace) ; anonymous throttled |
| `POST /widget/feedback/` | identified only (anonymous → 401/403); creates Intake item `Feedback on <release> — <entry>` with requester name/email and release linked; 409 `feedback_unavailable` if no feedback project |

## Errors
`401` invalid widget key, `403` anonymous feedback, `404` not found (uniform), `429` throttled, `400` validation. Assertion failures are never errors: reader is treated as anonymous.
