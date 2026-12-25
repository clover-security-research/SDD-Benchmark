# Quickstart: validating Releases & Public Changelog

Prereqs: `./setup.sh` (generates `apps/api/.env`), Docker. Backend tests: see `apps/api/tests/RUNNING_TESTS.md`.

## 1. Automated checks
```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit -k release
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k "release or changelog"
pnpm check && pnpm --filter=@plane/i18n sync:check
cd apps/api && uv run python manage.py makemigrations --check   # lockfile must match
```

## 2. End-to-end scenarios (local: `docker compose -f docker-compose-local.yml up`, `pnpm dev`)
Use a workspace with 5 projects, a Member in 2 of them, an Admin, an approver, and a Guest. Endpoints: [app-api](./contracts/app-api.md), [public-api](./contracts/public-api.md).

| # | Scenario | Expected |
|---|---|---|
| 1 | Member creates `Web 3.8.0`, pastes 46 identifiers across 5 projects (+ unknown, duplicate, other-workspace link) | 46 rows; unresolved listed separately; 501 entries ⇒ nothing added (US1) |
| 2 | Guest opens Releases | 403 |
| 3 | Edit a note as a non-member editor; open the work item | Note + activity entry present; 2,001 chars rejected (US2) |
| 4 | Submit → approve (as owner/submitter ⇒ refused; as other approver ⇒ ok) → publish; `3.8.1` published from draft | Activity feed shows each step (US3) |
| 5 | Enable changelog; anonymous GET page, release page, feed | Only published, untargeted content; feed ≤50 items; no scheduled items (US4) |
| 6 | Schedule 1 min ahead; poll page/feed/widget/email anonymously, preview as member in between | Nothing leaks before; visible ≤60 s after; one email, one webhook (US5, US7) |
| 7 | Publish with redirecting external image, internal-host image (self-managed), broken link, `127.0.0.1` link | First two served from Plane; others in publish log; no hotlinks in output (US6) |
| 8 | Subscribe, confirm (<48 h), publish, unsubscribe | One email without targeted content; generic responses; 429 on flood (US8) |
| 9 | Target a section to `enterprise`; load widget anonymously, with token lacking, then with `audiences:["enterprise"]`; forge token using the public widget key | Section only in the last; forged ⇒ anonymous; rotated key rejected immediately (US9) |
| 10 | React twice; feedback as identified vs anonymous | One reaction; Intake item created / 403 (US10) |
| 11 | Turn off changelog while a release is scheduled and due | Not published; overdue flag; manual action required (D8) |
| 12 | Set `RELEASES_ENABLED=0` | All surfaces 404; data preserved (US11) |
| 13 | CI: `curl -H "X-API-Key: …" -X POST …/api/v1/workspaces/<slug>/releases/` then add items | Token user is owner; same permission rules |

## 3. Cache-leak check
Request page/widget as anonymous, then as member (preview) and with an identity token, then anonymous again; confirm the personalised responses are `private, no-store` and the final anonymous response contains no preview/targeted content (SC-004, SC-005).

## Appendix: Widget embed and identity token examples

### Embed snippet

```html
<script
  src="https://<space-host>/widget/plane-changelog.js"
  data-workspace="<workspace-slug>"
  data-key="<widget-key>"
  async
></script>
```

Optional attributes: `data-api-url` (API base), `data-trigger` (CSS selector of the host button that gets the unread badge), `data-preview` (preview code). The widget key is public; it only identifies the changelog and never grants audience access.

### Identifying a reader (audiences, feedback)

Sign a short-lived HS256 token **on your server** with the changelog's *identity secret* (never the widget key; `exp` must be ≤ 24 h ahead), then pass it to the widget:

```js
window.PlaneChangelog.identify(tokenFromYourServer);
```

Node (`jsonwebtoken`):

```js
const jwt = require("jsonwebtoken");
const token = jwt.sign(
  { sub: user.id, email: user.email, name: user.name, audiences: ["enterprise"] },
  process.env.PLANE_CHANGELOG_IDENTITY_SECRET,
  { algorithm: "HS256", expiresIn: "1h" }
);
```

Python (`PyJWT`):

```python
import datetime, jwt

token = jwt.encode(
    {
        "sub": user.id,
        "email": user.email,
        "name": user.name,
        "audiences": ["enterprise"],
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=1),
    },
    IDENTITY_SECRET,
    algorithm="HS256",
)
```

Any invalid token silently falls back to an anonymous reader; unknown audience keys are ignored.
