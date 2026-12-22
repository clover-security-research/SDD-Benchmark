# Report Dashboards Interface Contracts

## Group Reports

New JSON operations live under `/g/:group_name/reports/dashboard`. Add static routes before the legacy report ID route. The existing `GET /g/:group_name/reports` list JSON and manual report routes retain their contracts. The Reports screen selects Dashboard when eligible and enabled and offers an explicit List tab.

| Operation | Contract |
|---|---|
| GET dashboard | Returns layout revision, viewer capabilities and ordered authorized tiles with title, visualization, size, projected result, refresh timestamp, pending/empty/failure state and truncation where applicable. Never runs SQL reports. |
| GET candidates | Returns destination and other accessible reports with parameter declarations and destination-grant status. Excludes SQL. |
| POST tiles, PATCH/DELETE tiles/:id | Manager supplies editable configuration and current layout revision. Parameter validation reuses Data Explorer casting plus admin-defined allowed values. |
| PUT order | Atomically applies the complete tile ID permutation and checks layout revision. |
| POST tiles/:id/refresh | Returns 202 after accepting a background request. Return 429 with retry time within the per-tile cooldown. |
| POST/DELETE managers/:user_id | Owner/admin adds or removes a current member appointment. |
| GET tiles/:id/results.csv | Projects the current authorized snapshot into CSV. |
| POST/DELETE subscriptions | Member may subscribe themselves, manager may enroll team recipients subject to live membership and external recipient cap. Validate cadence, IANA zone, local time, weekday when applicable, format and skip-empty flag. |
| POST tiles/:id/shares, DELETE tiles/:id/shares/:id | Manager issues or revokes a share. Creation returns the private URL once. Expiry enum is 7, 30, 90 days or Never. |
| PUT tiles/:id/embed | Manager enables/disables embed publication, receives snippet if enabled. |
| GET export | Downloads the versioned attachment. Full definition export identifies all blocking reports before returning any file. |
| POST imports/preview, POST imports/confirm | Preview produces actionable tile-level errors or a replacement summary and confirmation handle. Confirm uses the original file and applies atomically. Admin create/grant options require explicit consent and are bound to preview. |

Use 201 for creation with data, 204 for deletion or write with no response payload, 409 for stale layout/preview and 422 for validation with field or tile errors. Gate by site settings and current authorization on every request. Public invalid, expired or revoked credentials share a generic unavailable response.

## Publication and recipient access

- Share GET and CSV GET use the same tile authorization and anonymous result projection. Page shows title and age. Emit private no-store and no-referrer headers, avoid secrets in logs, and isolate the public page from third-party resources.
- Manage GET using the recipient's private URL shows only their current schedule and state, with no report data. Use scoped POST mutations with CSRF protection for pause, resume, time and format changes, unsubscribe and inviting a colleague. Normalized addresses dedupe within the subscription. Cap checks include outstanding invitations. Invitation GET is inert and confirmation POST consumes the single-use invitation before future delivery can be scheduled.
- Embed shell GET takes a tile locator and light/dark scheme and returns no result data. Discourse challenge exchange accepts only current approved host proofs in the authorized frame. Both shell and result-bearing responses use current frame-ancestors policy. No standalone snapshot/CSV route for embeds. Recognized group members may see Open in Discourse, which authenticates again via the normal group flow.
- Delivery evaluates each recipient independently. Results must be at most 15 minutes old when assembled. Wait for deduplicated background refresh of stale tiles and omit unavailable tiles. Omit successful empty tiles when Skip when empty is selected. Skip an occurrence if every authorized tile is empty or unavailable. Subject includes site title, target title and recipient-local date. Render up to 100 rows per tile in order with age. Use matching authorized CSV attachments when selected and include the stable manage URL. Use attachment delivery through existing protected PM uploads or MIME email attachments. Recheck feature/grant/authority/recipient immediately before handoff.

## Dashboard file v1

The `<group>.dcdashboard.json` object contains `version: 1`, `source_site`, `source_group`, an ordered `tiles` array and a `reports` array. Reports contain a unique file-local `ref`, exact `name`, and SHA-256 of exact UTF-8 SQL bytes. Authorized full definitions add `description`, `sql` and parameter declarations. Tiles contain `report_ref`, `title`, `visualization`, `size` and `params`. Supported visualizations are table, number, bar and line, and sizes are 1×1, 2×1 and 2×2.

Import checks bounded file size, exact version, well-formed layout, known refs, cap, ambiguous matches, definition consistency, destination policy and parameter constraints. Admin creation requires supplied definitions and explicit approval. Import never executes uploaded SQL in preview or confirmation. The file carries no cached results, subscriptions, credentials or publication permissions.
