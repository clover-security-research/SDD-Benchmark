# Contract: Holder routes

**Scope**: Everything a link holder can reach. All paths are relative to the controller root URL (or the resource root URL when configured, FR-006). `{id}` is the 43-character link identifier. No request on these routes carries a session, a crumb or an account (FR-043), except the Run again POST which carries the form token described below (FR-048).

Authorization is decided by the link alone (R-2). A response never contains build content for a link that is not `LIVE` (FR-045, SC-004).

## Routes

| Method | Path | Section | Response |
|---|---|---|---|
| GET | `/share/{id}/` | Summary (always) | HTML summary page: job display name, build display name and number, result, start time, duration, description, causes. Lists only the sections in the link. No sidebar, breadcrumb, search or login (FR-011, FR-012). |
| GET | `/share/{id}/console` | Console | HTML console with the build page's annotations and masking. Auto-refresh every 5 s while the build runs (FR-013, FR-015). |
| GET | `/share/{id}/console.txt` | Console | Plain-text download of the full console (FR-013). |
| GET | `/share/{id}/tests/` | Tests | Test summary (FR-014). |
| GET | `/share/{id}/tests/{caseId}` | Tests | One test case of the shared build (FR-014). |
| GET | `/share/{id}/artifacts/` | Artifacts | Artifact list with original names and sizes, and the remaining downloads message when capped (FR-024, FR-025). |
| GET | `/share/{id}/artifacts/{path…}` | Artifacts | File bytes with original name. Supports `Range: bytes=` (FR-022). Counted per R-9 (FR-023). |
| GET | `/share/{id}/related/` | Related builds | Upstream chain (recursive) and downstream builds with job name, number, result (FR-018). |
| GET | `/share/{id}/related/{jobFullName…}/{number}/` | Related builds | Related build page: Summary, Console and Tests only. No Artifacts, download limit or Run again (FR-020). Its own Related list (FR-021). |
| POST | `/share/{id}/rerun` | Re-run | Queues a new build of the shared build's job (FR-026, FR-027). Redirects to `/share/{id}/rerun/{newNumber}/` or to the summary. |
| GET | `/share/{id}/rerun/{number}/` | Re-run | Progress of the queued build under the same link (FR-029). |
| GET | `/share/{id}/json` | Summary + sections | JSON form of the page content, same information and sections (FR-016). `Cache-Control: no-store`. |

Any other path under `/share/{id}/` returns **not found** and any path outside `/share/` is not served by this feature.

## Responses

| Condition | Status | Body |
|---|---|---|
| Live link | 200 (or 206 for ranged downloads) | Content for the route. |
| Unknown id (FR-046) | 404 | "Not found" page. Identical for every unknown id, so it does not reveal earlier links (US2 scenario 5). |
| Revoked, expired, feature off, or sharing off (FR-045, FR-057) | 410 Gone | Short "This link is no longer available." page. No build content. |
| Section not in link | 404 | Same as unknown route; does not confirm that the section exists on the build. |
| Download cap used up (FR-024) | 403 for file routes, 200 for others | "This link's downloads have been used. Ask the sender for a new link." Other sections unaffected. |
| Artifact deleted after link creation (edge case) | 410 | "The artifacts are no longer available." Download not counted. |
| Rerun for a disabled or non-buildable job (US5 scenario 5) | 403 | Short message. Run again is not offered on the page. |
| Rerun with missing or wrong form token | 403 | Generic refusal. Does not reveal the link state. |

## Holder-visible constraints

- No link to any page outside `/share/{id}/…` (FR-012). Console annotations that would point elsewhere are dropped (R-10).
- No identity of the sharer beyond the label and the sharer's display name shown in the Summary cause (FR-017 bounds what else appears).
- Holder pages are translatable (FR-047).

## Rerun form contract

The POST body is `application/x-www-form-urlencoded` with:

| Field | Required | Notes |
|---|---|---|
| `shareToken` | yes | HMAC of the link id under the controller secret; embedded in the page form. Checked in `SharedLinkCrumbExclusion` (R-12). |
| `param.{name}` | no | Edited value for string and choice parameters only. Other parameter types are ignored and keep the shared build's values (FR-027). |

The request is refused if the `Origin` header is present and differs from the controller root. No other crumb is needed (US5 scenario 6).

## Cache and headers

- Finished-build pages: no cache in this release (R-18).
- Running-build pages: `Cache-Control: no-store`.
- All holder pages: `X-Robots-Tag: noindex`, and no `Referer` leakage beyond the controller origin.
