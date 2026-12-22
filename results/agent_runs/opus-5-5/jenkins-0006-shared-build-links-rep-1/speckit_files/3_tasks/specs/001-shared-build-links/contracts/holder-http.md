# Contract: Holder HTTP endpoints (`/share/<id>/…`)

Unauthenticated. They are served by `jenkins.share.ShareLinksRootAction` (`UnprotectedRootAction`, URL name
`share`). The base is the resource root URL when one is configured, otherwise the Jenkins root URL
(FR-004). The `/share/` prefix is allowed through `ResourceDomainFilter`.

## Common rules (apply to every endpoint below)

1. **Validity first** (FR-018): before any content, cached or not, run in order:
   id known → feature enabled → not revoked → not expired → `SharingPolicy` allows job and all
   ancestors → section enabled controller-wide **and** on the link.
2. Status codes:

   | Condition | Status | Body |
   |---|---|---|
   | id unknown, build/job deleted, path not allowed, section not on link or disabled controller-wide (FR-012), related build not in chain (FR-025) | **404** | Static "Not found" page, identical for all causes |
   | expired, revoked, sharing off for job/ancestor, feature off | **410** | "This link has expired or been revoked" page, no build data (FR-017) |
   | download limit used | **403** | "This link's downloads have been used. Ask the sender for a new link." (FR-033) |
   | Run again refused (busy, limit, unbuildable, cross-origin) | **409** / **403** | Localised one-line reason |

3. Headers on every response: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`,
   `X-Robots-Tag: noindex, nofollow`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`.
   When there is no resource root URL, HTML responses also send a CSP with no inline script
   (research R10).
4. No session is created. Crumb and authentication are not required. `Authorization` headers and
   cookies are ignored (the request is treated as anonymous).
5. Logging: unknown/gone at FINE with the ref only, never the id (FR-059).

## Endpoints

| Method | Path (relative to `/share/<id>/`) | Section | Response |
|---|---|---|---|
| GET | `` (index) | Summary | HTML page: Summary + included sections. Increments `viewCount`. |
| GET | `api/json` | Summary | JSON, see schema below (FR-016). Supports `?tree=`/`?depth=` only over this schema. |
| GET | `console` | CONSOLE | HTML console (annotations + masking as on build page; large logs truncated with link to `consoleText`). |
| GET | `consoleText` | CONSOLE | `text/plain; charset=UTF-8`, `Content-Disposition: attachment; filename="<job>-<number>.log"`. |
| GET | `console/progressiveHtml?start=<n>` | CONSOLE | Progressive fragment; `X-Text-Size`, `X-More-Data: true` while running (FR-015). |
| GET | `tests/` and `tests/<path>` | TESTS | Delegated to the `ShareableSection` implementation (JUnit plugin); 404 when none is installed. |
| GET | `artifact/` | ARTIFACTS | Artifact list (shown inline on index as well). |
| GET, HEAD | `artifact/<relative path>` | ARTIFACTS | File bytes. Supports `Range`/`If-Range` (206). `Content-Disposition: attachment; filename*=UTF-8''<name>`. Counts per research R11. |
| GET | `related/<job full name, '/'-separated, URL-encoded segments>/<number>/` | RELATED | Related build page: Summary + CONSOLE/TESTS if on the link + its own Related list. Never Artifacts or Run again (FR-024). |
| GET | `related/<job>/<number>/console`, `…/consoleText`, `…/tests/…`, `…/api/json` | RELATED + the respective section | As above for the related build. |
| GET | `rerun` | RERUN | Run again form (string/choice editable, others listed by name, secrets omitted). |
| POST | `rerun` | RERUN | Queue a build (FR-034–FR-041). Body: `application/x-www-form-urlencoded` or JSON `{"parameters":[{"name":…,"value":…}]}`. Returns `202 {"queueId": n}`; or 403/409 with `{"message": …}`. Exempt from crumb; requires `Sec-Fetch-Site` ∈ {same-origin, none, absent} and `Origin` (if present) = link origin. |
| GET | `rerun/status` | RERUN | `{"builds":[{"queueId":n,"number":n|null,"building":bool,"result":"SUCCESS"|…|null}]}`. Only builds started through this link (FR-040). |

Any other path under `/share/<id>/` → 404.

## `api/json` schema (FR-016)

```json
{
  "_class": "jenkins.share.ShareLinkView",
  "label": "Acme CM – Dec firmware",
  "expiresAt": "2026-12-20T10:00:00Z",
  "summary": {
    "jobDisplayName": "firmware-nightly",
    "buildDisplayName": "#412",
    "number": 412,
    "result": "SUCCESS",           // null while building
    "building": false,
    "startTime": "2026-12-13T02:00:00Z",
    "durationMillis": 734000,
    "description": "<p>…</p>",      // rendered by the configured MarkupFormatter
    "causes": ["Started by timer"]
  },
  "sections": ["console", "artifacts"],
  "console":   { "url": "console", "textUrl": "consoleText" },              // only if CONSOLE
  "tests":     { "total": 120, "failed": 2, "skipped": 3, "url": "tests/" }, // only if TESTS (shape owned by the section impl, counts mandatory)
  "artifacts": {                                                             // only if ARTIFACTS
    "downloadLimit": 3, "downloadsUsed": 1, "exhausted": false,
    "files": [ { "path": "out/fw.bin", "fileName": "fw.bin", "size": 2147483648, "url": "artifact/out/fw.bin" } ]
  },
  "related": {                                                               // only if RELATED
    "upstream":   [ { "job": "release/orchestrator", "number": 88, "result": "SUCCESS", "url": "related/release/orchestrator/88/" } ],
    "downstream": [ { "job": "compliance-scan", "number": 19, "result": null, "url": "related/compliance-scan/19/" } ]
  },
  "rerun": {                                                                 // only if RERUN
    "available": true, "reason": null,
    "parameters": [
      { "name": "DEVICE", "type": "choice", "value": "x200", "choices": ["x100", "x200"] },
      { "name": "BRANCH", "type": "string", "value": "main" },
      { "name": "SIGNING_KEY", "type": "fixed" }                             // non-editable; value omitted; sensitive params not listed at all
    ]
  }
}
```

Never present: change sets, culprits, environment variables, other actions, artifacts' absolute
paths, sharer email, link id, delivery destinations, other links.
