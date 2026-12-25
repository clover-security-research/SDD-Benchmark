# Contract: Public Page, Embed and Unsubscribe (no login)

**Scope**: Unauthenticated endpoints in the space API (`apps/api/plane/space/`) and the space UI (`apps/space`). These are the only dashboard endpoints a public visitor can reach. Base path: `/api/public/dashboards/` for data and `/public/dashboards/` for pages in `apps/space`.

**Hard rules** (apply to every response on this contract):
- No work-item titles, comments, email addresses, or other contact details (FR-036, SC-006). Person names appear only as display names in chart labels (Assumptions, public names).
- Tables show a row count only (FR-035). No rows, no column values.
- No CSV download. PNG download only (FR-037).
- No drill-in links, filter controls or editing controls (FR-035).
- Data endpoints send `Cache-Control: private, no-store`. Embed and public HTML pages may be cached for at most 60 seconds (`max-age=60`), which keeps SC-007 (stop within 1 minute). Server-side results may come from the precomputed cache (research R3), but a token is always checked against the current epoch on every request, so a revoked epoch never returns data.
- A token that is tampered, expired, from an older epoch, or for a disabled dashboard gets the same response: `404 {"code": "dashboard_unavailable"}` and no data (FR-041). The page shows "This dashboard is unavailable." The response does not reveal which check failed.

---

## 1. Token format

`token = django.core.signing.dumps({"d": dashboard_id, "e": public_epoch, "i": issued_at_unix, "k": kind}, salt="plane.dashboard.public")`

- `k` is `"link"` or `"embed"` (added in T021). Only embeds expire after 365 days, and a public link does not, so the data endpoint needs the kind to apply the right check.

- The token is URL-safe and is the only credential.
- Public link tokens use `i` = the rotation time. Embed codes use `i` = the copy time (FR-040).
- Validity check order: signature → `public_enabled` → `e == public_epoch` → for embeds, `now - i ≤ 365 days`.
- **Render tokens are accepted too (D8, D21).** The public data route also accepts a render token (salt `plane.dashboard.render`, 10 minutes, `{dashboard_id, epoch, run_id}`, see digest-and-metrics.md §3). It is accepted only when the signature and age are valid, the dashboard exists and is not deleted, the workspace has dashboards on, and `epoch == public_epoch`. Render tokens do not need `public_enabled` or the instance and workspace public switches, because digests are not public surfaces. Every failure returns the same `dashboard_unavailable`. Render-token responses are not cached (D28).

---

## 2. Public data

### `GET /api/public/dashboards/{token}/`
- 200:
```json
{
  "dashboard": {"id", "name", "description", "icon", "theme": "light | dark"},
  "widgets": [
    {
      "id", "widget_type", "title", "layout": {"x","y","w","h"},
      "results": {},
      "hidden_project_count": 0,
      "empty_reason": null,
      "computed_at": "...",
      "external": null
    }
  ],
  "expires_at": "... or null for public links",
  "generated_at": "..."
}
```
- `results` by widget type: number `{value}`; bar/line `{series: [{label, value}]}`; pie `{slices: [{label, value}]}`; table `{row_count}` only (no rows and no column values); external `{value, unit, status, sparkline}`.
- `hidden_project_count` is shown because it is a count, not a title (FR-013 applies to the owner's view snapshot).
- `external`: `{status: "ok" | "warning"}` only. No `last_error` excerpt, no URL, no header (FR-024). The warning badge shows without the tooltip detail on public surfaces.
- Data is the owner's view: the owner's visible projects at the time of the last precompute (spec Edge cases: owner lost access → counts drop on the next run). Results come from the same cache as the app (research R3), so SC-003 (300 ms) is served from cache.

Errors:
- `404 {"code": "dashboard_unavailable"}` for any token failure (§1).
- `403 {"code": "instance_disabled" | "workspace_disabled"}` is **not** returned here. Those states are reported as `dashboard_unavailable`, so a visitor cannot learn the workspace's settings.

---

## 3. Public image of a widget

### `GET /api/public/dashboards/{token}/widgets/{widget_id}/png/`
- 200: `image/png`, light theme, the widget only (FR-037 PNG download). Rendered by the digest renderer's read-only route, not by the owner's session (research R8).
- `Content-Disposition: attachment; filename="{widget_slug}.png"`.
- 404 under the same rules as §2.

---

## 4. Embed

### `GET /embed/dashboards/{token}` (apps/space page)
- Standalone, no site chrome. Renders the same read-only layout as §2. Supports `?theme=light|dark`.
- Sets `Content-Security-Policy: frame-ancestors *` for this route only, so the embed works in Confluence, Notion and Google Sites. All other space routes keep their existing frame policy.
- Unavailable state shows "This dashboard is unavailable." with no data (FR-041).

### Embed code format (returned by the owner's copy endpoint, see dashboards-api.md §5)
```html
<iframe src="{origin}/embed/dashboards/{token}" width="100%" height="720"
  style="border:0" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
```

---

## 5. Unsubscribe

### `GET /public/dashboards/unsubscribe/{token}` (apps/space page) and `POST /api/public/dashboards/unsubscribe/{token}/`
- No login (Assumptions, unsubscribe).
- Looks up the recipient by `unsubscribe_token_hash` (SHA-256 of the token). Sets `unsubscribed_at` on that recipient row for that digest only (FR-030).
- Response: a confirmation page or `200 {"status": "unsubscribed"}`. The page does not show the dashboard name, the recipient email or the workspace name; it says "You will no longer receive this digest."
- Invalid or unknown token: same confirmation text, nothing changed (no existence oracle).
- Idempotent: a second call returns the same confirmation.

---

## 6. Test checklist (for tasks)

- [ ] Public data response contains no `title` field of a work item and no email field (SC-006). Automated scan over every public JSON response in the contract tests.
- [ ] CSV URL or `format=csv` is not accepted on public routes (FR-037).
- [ ] Table results contain only `row_count`.
- [ ] Rotate: old public link and every old embed code return `dashboard_unavailable`; new link works (US5 scenario 5).
- [ ] Turn off: all links and embeds return `dashboard_unavailable` on the next request (FR-039, SC-007).
- [ ] Turn on again: embed codes issued before the off do not work (FR-039).
- [ ] Embed code older than 365 days returns `dashboard_unavailable` (FR-040).
- [ ] Tampered token returns `dashboard_unavailable` with no data (FR-041).
- [ ] Workspace `public_dashboards_allowed = false` after a link was created: link returns `dashboard_unavailable` (edge case).
- [ ] Frame policy: only `/embed/dashboards/*` allows framing.
