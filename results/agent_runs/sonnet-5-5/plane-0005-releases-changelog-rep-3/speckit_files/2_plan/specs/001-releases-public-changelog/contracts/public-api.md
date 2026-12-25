# Contract: Public changelog API (`/api/public/workspaces/<slug>/changelog/…`)

Anonymous. Every endpoint returns **404** (identical body) when the changelog is off, the workspace is unknown, or the resource is unpublished/archived/scheduled for the requester. Responses to anonymous, key-valid requests carry `Cache-Control: public, s-maxage=60`; anything personalised (member session, identity token, preview code) is `private, no-store` with `Vary: Cookie, Authorization, X-Changelog-Identity, X-Changelog-Preview` (research R8).

| Method & path | Notes |
|---|---|
| `GET /` | Settings (title, logo, accent, back link) + published releases, newest-published first, sections, images, reaction counts; untargeted content only. Signed-in Member/Admin ⇒ adds unpublished releases with `preview: true` (private) |
| `GET /releases/<slug>/` | One release; unknown/old slug/archived/unpublished ⇒ 404 |
| `GET /feed/` | Atom 1.0 (`application/atom+xml`), 50 latest **published**, full sanitised HTML, untargeted only, never scheduled (D1) |
| `GET /widget/entries/` | Header `X-Changelog-Key` (required every request; invalid/rotated ⇒ 401 empty); optional `X-Changelog-Identity: <JWT>`, `X-Changelog-Preview: <code>`. Returns latest 20 visible entries, `unread_count`, `feedback_enabled`. Audience-targeted entries are absent unless token grants them |
| `POST /widget/seen/` | Identified: updates read state |
| `POST /subscribe/` | `{email}` ⇒ always `202 {status:"ok"}`; throttled (429) |
| `GET/POST /subscribe/confirm/?token=` | Valid 48 h; expired ⇒ 400 generic |
| `GET/POST /unsubscribe/?token=` | One-click (`POST` honours `List-Unsubscribe-Post`) |
| `PUT /releases/<slug>/entries/<entry_key>/reaction/` | `{emoji, browser_id?}`; anonymous allowed; one per reader per entry; size/throttle limited |
| `POST /releases/<slug>/entries/<entry_key>/feedback/` | Identified only (else 403); 404 when no feedback project; creates Intake item `Feedback on <release> — <entry>` |

Entry shape: `{key, section, html, images[], reactions:{emoji:count}, published_at, audiences?(never returned to non-members)}`.
