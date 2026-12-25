# Contract: Holder-facing HTTP (`/share/<id>/…`)

Base: `<root URL or resource root URL>/share/<id>/`. `<id>` is 43 URL-safe characters. No session, crumb or token is used, except that rerun needs a POST with a form content type. Every response applies the gate (see research R4) and the headers in R11.

| Method & path | Section needed | Result |
|---|---|---|
| `GET /` | Summary | Page with the summary and included sections. The label is the title. |
| `GET /console`, `/console.txt` | CONSOLE | Annotated or masked console. The 5 s refresh applies while the build runs. |
| `GET /tests/…` | TESTS | Results summary and per-case pages. |
| `GET /artifacts/`, `/artifacts/<path>` | ARTIFACTS | List, and download with `Content-Disposition` and `Accept-Ranges: bytes`. |
| `GET /related/<job full name>/<n>/` (plus `console`, `tests`) | RELATED | Summary plus Console and Tests as the link includes them, and a Related list. Never artifacts or rerun. |
| `GET /api/json` | Summary + included | Fixed DTO. `tree`, `depth`, `pretty` and similar parameters are ignored. |
| `POST /rerun` | RERUN | Form parameters. Queues one build, then the page shows its number and result. |
| `GET /rerun/status` | RERUN | Number and result of the holder's own rerun only. |

**Errors**

- Unknown id, unknown path, a non-chain related build or an excluded section: `404` with an identical generic page.
- Revoked, expired, switched off or a rerun that is not allowed: `410`, "This link is no longer available".
- Download limit used: `200/403` page with "This link's downloads have been used. Ask the sender for a new link." Other sections are unaffected.
- Too many reruns: `429`, with a clear message.
