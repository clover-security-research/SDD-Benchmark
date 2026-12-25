# Phase 0 Research: Workspace Dashboards, Scheduled Digests & Sharing

**Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

All unknowns are resolved. Decisions were made without a stakeholder. Those marked **(confirm)** are product choices that someone should review; none blocks implementation.

## Repository findings that shape the design

| Finding | Where | Consequence |
|---|---|---|
| Several anonymous endpoints look up a `DeployBoard` by anchor without checking its type, then filter by its `project_id` (null for a workspace-level board) | `apps/api/plane/space/views/{label,cycle,module,state,asset}.py` | A dashboard anchor stored there would open unrelated endpoints. See R4 |
| `is_disabled` on `DeployBoard` is never enforced | `space/views/*` | Same |
| The Analytics chart builder inner-joins labels, assignees, cycles and modules, only counts, and ignores the project guest restriction | `utils/build_chart.py`, `utils/date_utils.py` | New query builder. See R2 |
| The guest rule exists in the workspace work-item list | `app/views/view/base.py` `_get_project_permission_filters` | This is the reference for "what a person can see" |
| The webhook allowlists let operators open private destinations | `settings/common.py` `WEBHOOK_ALLOWED_IPS`, `WEBHOOK_ALLOWED_HOSTS` | Must not carry over to external metrics. See R7 |
| An allowed IP range skips the block check completely, including loopback and link-local | `utils/ip_address.py` `resolve_and_validate` | FR-032 needs a check that runs first |
| `pinned_fetch_following_redirects` sends the same headers to every hop | `utils/url_security.py` | FR-028 needs a new option |
| `encrypt_data` and `decrypt_data` return `""` on failure | `license/utils/encryption.py` | Callers must treat an empty result as an error |
| Celery uses one queue, with no result backend | `bin/docker-entrypoint-worker.sh`, `settings/common.py` | See R9 |
| Instance config is an existing key/value store with an admin UI | `license/models/instance.py`, `utils/instance_config_variables/` | Reuse for the instance switches |
| `sharp` is already a dependency of `apps/live`, and a secret-key middleware exists | `apps/live/package.json`, `lib/auth-middleware.ts` | Reuse for digest images. See R6 |
| Web sends `X-Frame-Options: DENY`, but the all-in-one proxy serves the web app's files directly without it. The public site sends it only on its home page | `apps/web/caddy/Caddyfile`, `apps/proxy/Caddyfile.aio.ce`, `apps/space/app/page.tsx` | FR-052 needs changes in the last two |
| The default anonymous rate limit is 30/minute per IP | `REST_FRAMEWORK` in `settings/common.py` | Would block ordinary wiki traffic. See R5 |
| Soft-delete cascades run later, in Celery | `db/mixins.py`, `bgtasks/deletion_task.py` | Deleting a dashboard must end public access in the same transaction |
| `DashboardStore`, `useDashboard` and both `DashboardService` classes belong to the removed home dashboard and nothing uses them | `apps/web/store/dashboard.store.ts`, `packages/services/src/dashboard/` | Replace them rather than add parallel names |
| The old `dashboards` tables were renamed, then dropped (migrations 0090, 0092) | `db/migrations/` | The names `Dashboard` and `dashboards` are free |

## R1. Visibility and result reuse (FR-016, FR-017, FR-022, SC-002, SC-003)

**Decision**: Work out a *scope* for every request from the primary database: a map of the widget's projects to either `all` or `created_by:<user>`. It includes a project only if the person has an active, non-deleted project membership, an active workspace membership and an active account, and the project is neither archived nor deleted. `created_by` applies to project guests when `guest_view_all_features` is off.

Results are cached in Redis for 10 minutes under a SHA-256 of: workspace, normalised widget configuration, scope, effective filters with dates made absolute, and a format version. Two people therefore share a result only when their scopes are the same. Per-viewer notes such as "some projects were left out" are added after the cache read.

- A lock per key means one computation at a time. If Redis is unavailable, results are computed directly.
- Refresh in advance uses the owner's scope, so it helps only people whose scope matches.
- Every 5 minutes, dashboards opened in the last 7 days are refreshed, spread over the following 5 minutes. A result is therefore at most 10 minutes old.

**Rationale**: A change of membership changes the key, so lost access applies on the next request with no invalidation step.

**Alternatives**: Keying by user is safe but gives almost no reuse. Keying by dashboard is the PRD design and leaks the owner's numbers. Skipping refresh when `max(updated_at)` is unchanged was rejected because queryset `.update()` calls do not change that column.

## R2. Computing Plane-data widgets (FR-014, FR-015, FR-020)

**Decision**: A new query module starting from `Issue.issue_objects`, which already excludes triage, archived and draft items.

- Filters on labels, assignees, cycles and modules use `Exists` subqueries that ignore soft-deleted links. Only the grouping dimension is joined, so filters cannot multiply rows.
- An item with two labels counts in both label groups. The widget total counts it once. Items with no value fall in a "None" group.
- **Estimate points**: numeric values from estimates of type `points`; anything else is zero.
- **Cycle progress**: completed ÷ (total − cancelled), matching `calculateCycleProgress`. It is always computed from visible items; the stored cycle snapshot is not used because it covers everyone's items.
- More than 50 groups: the 49 largest plus "Other". "Other" cannot be opened as a list.
- Date groups and ranges use the workspace timezone.
- Drill-in and CSV use the same query as the chart, through a dashboard endpoint. The list opens in a side panel whose rows link to the work item.

**Alternatives**: Extending `build_analytics_chart` would change Analytics results. Linking to the existing "All work items" page was rejected: it groups dates in the user's timezone and could show a different count from the bar clicked.

## R3. Permissions (FR-003 to FR-007, FR-013, FR-018, FR-037)

**Decision**: One module decides a person's effective role and is used by every endpoint and task.

- Cannot view: 404 on every route, with the same body as an unknown ID. Can view but lacks the right: 403.
- Workspace admins not on the dashboard use separate administration responses that contain no contents. For them the "before you publish" summary gives only counts by widget type.
- Editors who are now guests are treated as viewers when the role is evaluated. Viewer rows count only while the level is Specific people.
- `scope_covers(person, owner, projects)` is the single check behind the project picker and digests.
- Removing a person from the workspace also deletes their dashboard roles, so rejoining does not restore them.
- After a transfer the former owner becomes an editor if still an active admin or member **(confirm)**.

**Conflict in the spec**: Story 4 scenario 1 says a workspace admin who turns on public access gets the link, but the FR-003 table does not let an admin who is not on the dashboard copy it. The table wins: such an admin sees that the dashboard is public, while the owner and editors get the link **(confirm)**.

## R4. Public links and embeds (FR-042 to FR-053)

**Decision**: A new `DashboardPublication` table, not `DeployBoard`. Each row is one period of public access with a 256-bit random anchor and an `ended_at`. `DashboardEmbed` rows belong to a publication and store only a SHA-256 of a 256-bit token, the widget IDs and the expiry. Rotation ends the row and creates another.

An embed works only while its publication is open, so every way of ending access ends all codes and nothing can revive them. Every anonymous request checks: publication open, dashboard not deleted, feature on, workspace and instance allow public dashboards, and owner is an active admin or member.

- Workspace or instance disallowing **ends** open publications. A minute-by-minute sweep covers env-only configuration and owners who became ineligible. Switching the whole feature off only **suspends** them, because FR-048 does not list it **(confirm)**.
- Open pages ask a small status endpoint every 45 seconds and when the tab becomes visible. On 404 they remove the data. Responses are `no-store`.
- Embed tokens cannot be shown again, so copying the code issues a new one.

**Addresses**: `/spaces/dashboards/public/:anchor`, `/spaces/dashboards/embed/:token` and `/spaces/dashboards/unsubscribe/:token`. Three segments cannot match the existing `:workspaceSlug/:projectId` route, so workspaces already named `dashboards` or `embed` keep working and no slug has to be reserved.

**Framing**: The public site's root sends `frame-ancestors 'self'` and `X-Frame-Options: SAMEORIGIN` by default; only the embed route sends `frame-ancestors *`. React Router uses the deepest `headers` export, so each route that defines one must build on a shared helper. The all-in-one proxy gets the missing header for the web app.

**Alternatives**: Signed tokens for embeds need a revocation list anyway. Reusing `DeployBoard` was rejected because of the first finding above.

## R5. Limiting anonymous traffic (FR-053, SC-005)

**Decision**: Visitors cannot send anything that changes what is computed, so any number of requests causes at most one computation per widget per 10 minutes. On top of that: 300 requests/minute per IP and link, and the existing 30/minute per IP for unknown links.

**Limit of this approach**: The client IP comes from `X-Forwarded-For`, which can be forged unless `NUM_PROXIES` is set. The quickstart tells operators to set it. The per-IP limit is therefore a courtesy control, and the fixed computation is the real protection.

## R6. Digest images and PNG downloads (FR-019, FR-035)

**Decision**: One pure function in `@plane/utils` turns a widget result into an SVG string with fixed light or dark colours. `apps/live` converts it to PNG with `sharp` for digests, behind the existing secret-key middleware. The browser converts the same SVG through a canvas for Download PNG, on the app and public pages.

- All user text is XML-escaped and written as text nodes. The renderer never emits links, images or external references. The endpoint accepts widget data, not SVG.
- The live image needs `fontconfig` and Noto fonts, including CJK, or non-Latin text shows as boxes.
- The worker finds the service through a new `DASHBOARD_RENDERER_URL`, defaulting to `LIVE_URL`. The self-hosted compose files do not set `LIVE_BASE_URL` today, and setting it would also change the allowed CORS origins.
- If the renderer fails, the digest still goes out with that image marked unavailable and the numbers as text.

**Alternatives**: A headless browser is heavy and new. `matplotlib` would add a second chart style and a large dependency. `html-to-image` does not help the server.

## R7. External metrics (FR-024 to FR-033, SC-008)

**Decision**: Extend `utils/url_security.py` and `utils/ip_address.py`; do not write another HTTP client.

1. **Never-allowed destinations** are checked before any allowlist: loopback, link-local, multicast, unspecified and known metadata addresses, including IPv4 embedded in IPv6.
2. **Private destinations** need a workspace internal source *and* an instance range that contains the resolved IP. The webhook IP and host allowlists are not used. The webhook disallowed domains and Plane's own hosts are refused.
3. **Redirects**: each hop is resolved, checked and pinned as today. A new option drops the custom header when scheme, host or port changes, and does not restore it later in the chain. Redirects to addresses containing credentials are refused.
4. **Time and size**: one 10-second budget covers name lookup, all hops and the body. A watchdog closes the socket at the deadline, because `requests` timeouts restart on each read. 1 MB maximum.
5. **Header**: names that control the connection (`Host`, `Content-Length`, `Transfer-Encoding`, `Connection`, `Proxy-*` and similar) and line breaks are refused. The saved value is encrypted with the existing helper and tied to scheme, host, port and header name. Changing the name also requires re-entry, so a value cannot be moved to a header that the server echoes.
6. **Errors**: stored as fixed codes. Exception text is not stored or logged because it can contain the address. Logs contain the widget ID and host only. The saved value and its common encodings are removed from the whole body *before* it is cut to 4 KB, so a value crossing the cut cannot leave a fragment.
7. **JSON path**: a small evaluator for keys and array indexes (`$.data.items[0].value`). No wildcards, filters or new dependency.
8. **Races**: a fetch result is saved only if the widget's `config_version` has not changed. Changing the address, header or path clears the last value, history and excerpt.

**Residual risk**: an editor may call other paths on the same server with a saved value, which FR-026 allows. A server that echoes a transformed header could reveal it to that editor.

**Alternatives**: Running "Test connection" in Celery would require storing the response, which FR-030 forbids.

## R8. Digests (FR-034 to FR-041, FR-059, SC-009)

**Decision**: `next_run_at` is stored in UTC and recalculated after each run with `zoneinfo`. A task runs every minute, takes due digests with `select_for_update(skip_locked=True)`, creates a `DashboardDigestRun` that is unique per digest and scheduled time, moves `next_run_at` into the future, and queues the run after commit. Several missed slots therefore produce one email.

- The run stores one snapshot, so retries send the same content to everyone. It is cleared when the run finishes.
- Each recipient has a delivery row that is claimed before contacting the mail server. Clear refusals are retried up to 3 times. If the connection drops after the message was handed over, the delivery is marked `unknown` and is **not** retried: missing one email is preferred to sending two.
- Images are attached inline, never hosted.
- One recipient table keeps the unsubscribe token and opt-out even after the recipient is removed, so adding the address again does not undo it. An opt-out applies to that email address across member and external entries of the digest.
- Unsubscribe opens a page with a button. `List-Unsubscribe` points to that page, and one-click `List-Unsubscribe-Post` is left out because FR-039 requires a confirming action.
- Send now sends back a fingerprint of the recipient list the person saw. If the list changed, the request fails with 409.
- The 10-per-hour limit counts run rows while the dashboard row is locked.
- The sender address stays `EMAIL_FROM`; only the display name changes, through `email.utils.formataddr` after removing control characters. Templates auto-escape.
- The CSV for a Table widget holds the rows shown (up to 50), and the text gives the full total **(confirm)**.
- After a transfer, only the new owner can resume the paused digests.

**Alternatives**: One `django_celery_beat` entry per digest cannot express catch-up, claims or "last day of month" cleanly.

## R9. Background work (SC-009, SC-010)

**Decision**: Three new queues, `dashboards` (refresh), `dashboard_digests` and `dashboard_external`, so slow external servers cannot delay digests. The worker script consumes `${CELERY_WORKER_QUEUES:-celery,dashboards,dashboard_digests,dashboard_external}`, so a self-hosted upgrade keeps working with one worker and large installations can run dedicated ones.

**Capacity**: 20,000 dashboards in 5 minutes is about 67 dashboards per second. At an assumed 0.5 to 1 second each that is 35 to 70 worker processes. The cost per dashboard is an assumption and must be measured in the load test.

## R10. Switches, audit and measurement (FR-054 to FR-060)

**Decision**:

- **Per workspace**: `is_enabled` on `WorkspaceDashboardSettings`, changed by the instance administrator in the admin app. Without a row, the instance value `DASHBOARDS_ENABLED_BY_DEFAULT` applies (default on; Cloud sets it off during rollout) **(confirm)**.
- **Instance**: `DASHBOARD_PUBLIC_SHARING_ENABLED`, `DASHBOARD_EXTERNAL_METRICS_ENABLED` and `DASHBOARD_INTERNAL_SOURCE_RANGES` in the existing instance configuration. Internal sources also require `settings.IS_SELF_MANAGED`.
- **Audit**: a table written in the same transaction as the change. It stores the dashboard's ID and name rather than a foreign key, so the soft-delete cascade does not remove it.
- **Measurement**: daily counters per workspace, gathered in Redis and saved to the database, then exported by the existing telemetry task, which already respects the instance's telemetry setting.

**Alternatives**: OpenTelemetry instruments in the API process would be a second export path. The repository only pushes gauges from one periodic task.

## R11. Web interface

**Decision**: Existing chart components in `@plane/blocks/charts`; a CSS grid with the already installed `@atlaskit/pragmatic-drag-and-drop` for moving, pointer-based resize handles, and Move/Resize menu actions for keyboard users. MobX stores in `apps/web/store/dashboards/`. Strings in a new `dashboard.json` namespace for every locale. Viewer filters live in component state and the address bar only.

**Alternatives**: `react-grid-layout` is a new dependency for behaviour the installed library can provide.

## R12. Decisions made during implementation

Nobody was available to confirm these.

- **Data model**: `last_http_status` is stored next to `last_error_code`, so editors can see which status the other system returned.
- **Grouping**: states and labels with the same name in different projects are merged into one group. Grouping by date covers at most the latest 49 periods, and periods without items count as zero.
- **Filters**: `hidden_count` is a sibling of `filters` in responses, not a member, so a client can send `filters` back unchanged. Clearing every value a person can see keeps the hidden ones unless they explicitly remove them.
- **External metrics**: a position in a list can be written `items[0]` or `items.0`. The builder does not offer keys that cannot be written in a path.
- **Public pages**: requests are limited per link and client; the limit on unknown links counts failures only. A widget that cannot be shown has the status `unavailable`, with no reason. Built-in group names, such as "No assignee", are not translated because the snapshot is shared by all readers.
- **Charts**: bars with names are drawn as a horizontal list, because long names do not fit under vertical bars. In digests they are cut to 20 rows; the table has the rest, up to its own limit.
- **Editor**: while a widget is edited, its preview uses the last saved data and says so.
- **Presentation**: phones have no Escape key, so moving the pointer or tapping shows a button to leave for 3 seconds.
- **Digest runs**: Send now fixes the recipients at the moment of confirmation. When a run starts, the task checks again that the person who asked for it may still send the owner's view, and that a scheduled digest was not paused. A transfer ends every unfinished run. New skip reasons: `paused`, `transferred`, `sender_ineligible`.
- **Rights and locks**: changes check the right a second time after they get the dashboard's row lock, so that a transfer or role change that finishes first wins.
- **Fetches after a save**: at most 10 a minute per person start at once. Later ones wait for the task that runs every minute.
- **Credentials**: parts of a header value, such as one cookie, are removed from excerpts too. A number that equals a credential of 6 or more digits is not accepted as a value.
- **Public group names**: a state, label or other group whose name contains an email address appears as "Group 1", as people do as "Member 1".
