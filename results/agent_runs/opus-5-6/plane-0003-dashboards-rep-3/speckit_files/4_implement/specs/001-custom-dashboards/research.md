# Research: Custom Workspace Dashboards, Scheduled Digests & Sharing

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-26

Every decision was made from the code in this checkout. No one was available to confirm choices, so those needing product review are collected in [Decisions to review](#decisions-to-review).

## What the repository already has

| Area | Finding | Consequence |
|---|---|---|
| Dashboard code | Old tables were dropped in migrations 0090–0092. `apps/web/store/dashboard.store.ts`, both `dashboard.service.ts` files and `packages/types/src/dashboard.ts` still describe endpoints that no longer exist. | Build new tables. Use new `dashboards` file names and `TDashboard*` types. Do not extend the leftovers. |
| Analytics | `utils/build_chart.py` groups through joins; `get_analytics_filters` checks project membership but not `guest_view_all_features`. | Reuse axis names and chart types, not the filters or the aggregation (R2, R3). |
| Guest rule | `_visible_issues_q` in `app/views/workspace/user.py` and `_get_project_permission_filters` in `app/views/view/base.py` apply it. | Use the same rule, expressed as a scope (R2). |
| Public links | `DeployBoard.is_disabled` is never read. `space/views/{asset,cycle,module,label,project}.py` accept an anchor of any type. | Do not put dashboard links in `DeployBoard` (R7). |
| Outbound requests | `utils/url_security.py` pins to the checked address on every hop. `allowed_hosts` skips the address check completely, `allowed_ips` can permit loopback and metadata, and headers are resent on every redirect. | Extend with an address policy and per-hop headers (R9). |
| Encryption | `license/utils/encryption.py` (Fernet) returns `""` on failure instead of raising. | Wrap it so that failures are errors (R10). |
| Activity feed, feature switch, chart renderer | Not present. | Provide small versions (R12, R13, R14). |
| Live server | Has `sharp`, a `requireSecretKey` middleware and a 100 KB JSON body limit. The image installs no system fonts. | Render digest images there and add fonts (R12). |
| Celery | One default queue, `DatabaseScheduler`, no result backend. | Add queues that the default worker also consumes (R5). |
| Redis | `clear_cache` empties the cache each time the API container starts. | Redis holds only data that can be rebuilt (R4). |
| Read replica | Views opt in with `use_read_replica`. The default is the primary. | Access checks stay on the primary, since replica lag would break FR-008. |
| Framing | `apps/web` and `apps/admin` send `X-Frame-Options: DENY`. `apps/space` is server-rendered and sets headers per route. | Put public pages in `apps/space`; leave web and admin headers alone (R8). |

## R1. Access resolution

**Decision**: One module, `plane/utils/dashboards/access.py`, answers "what may this user do with this dashboard" for every endpoint. It returns `None` or a set of capabilities (`view`, `edit`, `manage`, `duplicate`, ...) computed on each request from `WorkspaceMember`, `Dashboard`, `DashboardMember` and the feature switch. `None` always gives the same 404 body, including for people outside the workspace. A person who can view but not perform an action gets 403.

- All child lookups go through the parent: `widget.dashboard_id`, `dashboard.workspace.slug`.
- Workspace admins who cannot view a dashboard get only the management summary (FR-007).
- An owner or editor whose workspace role becomes guest loses those capabilities immediately. They keep viewing only if the sharing level allows it.
- `allow_permission` is not used for dashboards because it returns 403 to non-members, which would reveal the difference between a missing and a hidden dashboard.

**Alternatives**: Extending `allow_permission` (role-based only, wrong status code); a check in each view (easy to miss one).

## R2. Visibility scope

**Decision**: Computation never receives a user. It receives a `VisibilityScope`:

```text
workspace_id
full_project_ids      projects where every work item is visible
own_work_project_ids  projects where only the user's own work items are visible
user_id               set only when own_work_project_ids is not empty
```

`resolve_scope(user, project_ids)` keeps only active, non-archived, non-deleted projects of the workspace where the user is an active project member. A project goes in `own_work_project_ids` when the user's project role is guest and `guest_view_all_features` is false. Work items are then selected with:

```text
project in full_project_ids OR (project in own_work_project_ids AND created_by = user_id)
```

An empty scope returns an empty result without querying. An empty project list is never treated as "all projects". The scope is resolved on every request from the primary database, so membership changes apply to the next request even when results are cached.

The scope is used by results, table rows, CSV, drill-in, filter choices, digests, public payloads and background refresh.

**Rationale**: Project-id conditions avoid the member join, which can multiply rows. The scope is also exactly what the cache key needs (R4).

## R3. Computing results

**Decision**: New module `plane/utils/dashboards/compute.py`.

1. Start from `Issue.issue_objects` (excludes triage, archived, draft) and apply the scope.
2. Apply widget filters and dashboard filters through `IssueFilterSet`, as an `id IN (subquery)`.
3. Aggregate on the filtered set, joining labels, assignees, cycles and modules with `FilteredRelation(... deleted_at IS NULL)`.

Step 2 matters because filtering through a join repeats a work item once per matching label or assignee, which would inflate estimate sums. Step 3 matters because `build_chart.py` puts the soft-delete condition and the grouping on separate joins.

- **Count**: `COUNT(DISTINCT id)`. **Estimate points**: sum of numeric values where the estimate type is `points`; category estimates count as zero and the editor says so.
- **Cycle progress**: completed ÷ total visible work items, as a percentage, for active cycles by default or chosen cycles. `Cycle.progress_snapshot` is not used because it covers work the viewer may not see. It may be grouped by cycle, module, assignee, label or priority. State, state group and date groupings are refused for this measure.
- **Groups**: a work item with two labels counts in both categories, as in Analytics; the total is counted separately. Up to 50 categories are returned, with a `truncated` flag.
- **Dates**: buckets and relative date ranges use the workspace timezone, not the viewer's. Otherwise people with the same visibility could not share results, and digests would not match the page. The dashboard date range applies to created date, as in Analytics.
- **Drill-in** reuses the same query with the clicked category added, so the list matches the bar.

**Alternatives**: Extending `build_analytics_chart` in place (would change existing Analytics figures).

## R4. Result cache

**Decision**: Store results in the existing Django Redis cache under

```text
dash:result:<widget_id>:<config_version>:<filters_hash>:<scope_hash>:<workspace_local_date>
```

- `scope_hash` is built from the widget's own projects only. Two people with different access elsewhere still share a result.
- An entry records `computed_at`, taken **before** the query. Entries aged 9 minutes or more are recomputed and never served after 10 minutes. The API returns `expires_in`, and clients refetch at the earlier of 5 minutes or that time, so an open screen also meets FR-022.
- A widget edit increments `config_version`, so the next load misses the old entry.
- One request computes a missing entry while others wait up to 3 seconds. After that the widget returns `status: "pending"` and the client asks again.
- If Redis is unavailable, in-app requests compute directly. Public requests follow R7.

**Alternatives**: `cache_response` (keyed by path and user, no sharing); keying by project ids without the guest restriction (would leak to guests).

## R5. Background refresh and queues

**Decision**: Refresh by *scope*, not by owner. Because a stored result depends only on the scope, a background result is safe for anyone whose scope matches at request time, which satisfies FR-015.

- Active means opened within 7 days. For each active dashboard, refresh the owner's scope plus up to 10 most recently used scopes from the last 7 days, held in a Redis sorted set. If Redis was cleared, only the owner's scope is refreshed until people return.
- A beat task runs every minute and queues dashboards whose entries are more than 7 minutes old, spread by dashboard id. One task handles one dashboard.
- Sizing for SC-011: 20,000 dashboards in 300 s is 67 tasks/s. At about 450 ms each (12 widgets, 1.5 scopes, 25 ms per query) that needs about 30 worker slots. These inputs are estimates; the load test in [quickstart.md](./quickstart.md) must confirm them. Refresh reads use the replica when one is configured.
- Queues: `dashboards` (refresh), `dashboard_fetch` (external sources), `dashboard_digests`. The default worker entrypoint consumes all of them plus `celery`, so self-managed installs need no new container. `CELERY_WORKER_QUEUES` lets Cloud run dedicated workers so that slow sources and refreshes cannot delay digests.

**Measured, 2026-12-26.** No staging database was available. These are reduced runs on one large development machine (PostgreSQL 15, Valkey and all processes local; 200 dashboards of 12 widgets, 2,000 work items, 300 people). They do not replace the load test on staging, which is still to be done before the rollout.

| Check | Result | Target |
|---|---|---|
| 300 people, 31 scopes, one 12-widget dashboard, 15 requests/s | `results/` p50 95 ms, p95 139 ms, max 439 ms; 36 results computed for 3,600 widget views (99% reused) | p95 < 800 ms; 90% reused |
| Public view endpoint, 20 requests/s for 15 s | p50 12 ms, p95 25 ms, max 187 ms | p95 < 300 ms |
| Refresh of 200 dashboards, owner's scope only, nothing cached | 32 slots: 73/s (440 ms per dashboard); 16 slots: 24-29/s. Newly started workers: 18/s | 67/s for 20,000 in 5 minutes |
| 500 digests due together, 16 slots, images rendered, mail server left out | 32 s, no failures | 99% within 2 minutes |

About 30 warm slots are enough for one scope per dashboard, which agrees with the estimate. More scopes per dashboard and larger workspaces need more, so `WARM_SCOPES` stays at 10 until the staging run shows the real number of scopes.

**SC-003**: Recurring Monday viewers are covered by the 7-day scope history. First-time scopes compute once each.

## R6. Personal filters

**Decision**: Personal filters are sent as a `filters` query parameter and held only in the client. For each key (`date_range`, `priority`, `label_ids`, `assignee_ids`), a missing key uses the saved value, `null` clears it and a value replaces it. Widget filters, widget projects and the scope always apply on top, so a personal filter can never widen access. Saved filter values the viewer may not see still apply on the server and are reported only as `has_hidden_filters: true`.

## R7. Public sharing

**Decision**: A dedicated `DashboardPublicShare` table and a dedicated set of public endpoints. Each time public access is turned on or rotated, a new row is created with a new 256-bit link key, and the previous row is closed permanently.

**Why not `DeployBoard`**: several public endpoints accept an anchor of any type. For a dashboard, `project` would be null, and `ProjectLabelsEndpoint`, for example, would return the workspace-level labels. With a separate table a dashboard link cannot resolve there, now or in endpoints added later. This departs from the spec's "public-link mechanism is reused": the space app and the anchor pattern are reused, the table is not. A regression test sends a dashboard key to every `api/public/anchor/...` route and expects 404.

**Embed codes**: signed with `django.core.signing` (own salt) and containing the share id, widget ids and expiry of at most 365 days. No row is stored per code. A code works only while its share row is the active one, so turning off or rotating ends every code. An activity entry records that a code was issued, without the code.

**The 60-second limit** (FR-051, FR-052, SC-006):

| Step | Bound |
|---|---|
| Public bundle (gate decision and payload together) cached in Redis | 10 s from the gate check |
| Time a request may wait for a computation | 3 s |
| Open pages and embeds check again | every 30 s, and when the tab becomes visible |
| Client clears data without a successful check | 45 s after the last successful request started |

Worst case is about 45 s when the server answers and 58 s when the network fails. Turning off also deletes the bundle at once; the bounds hold even if that delete is lost or races with a rebuild.

The gate checks: share active, dashboard not deleted, workspace not deleted, feature on, instance and workspace allow public dashboards, owner active in the workspace as admin or member, and owner account active. Owner changes happen in many places, some through bulk `update()`, so the gate rechecks the database every 10 s instead of depending on signals. When Redis fails, the gate reads the database. When that fails too, it refuses.

Serving from the bundle needs no database query, which meets SC-007 and the PRD's "no per-load query" aim.

**Payload**: built by a serializer that lists each allowed field (FR-048). It never starts from the in-app payload. Category ids are replaced by position (`c0`, `c1`) because assignee ids are account identifiers. Display names containing `@` become a neutral label. Tables give only `row_count`.

**Alternatives**: Checking the database on each load (simple, but works against SC-007); a denylist of revoked codes (fails open if lost).

## R8. Public page and embed delivery

**Decision**: Three routes in `apps/space`, which is served under `/spaces/`:

| Route | Framing |
|---|---|
| `/spaces/dashboards/:linkKey` | `frame-ancestors 'self'` |
| `/spaces/dashboards/embed/:token` | `frame-ancestors *` |
| `/spaces/dashboards/unsubscribe/:token` | `frame-ancestors 'none'` |

All three send `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer` and `Cache-Control: no-store`. The loader fetches the payload on the server and draws first-paint charts with the shared SVG builder (R12). Interactive charts take over after hydration. This is what makes SC-007 reachable, since `recharts` draws nothing on the server.

The loader and client send the link key or embed code to the API in a request header, not the URL, because `RequestLoggerMiddleware` and gunicorn log full paths. Proxy logs for the space app still contain page URLs, as with any link.

**Rate limits** (FR-056): the global `30/minute` anonymous limit is replaced on these views only. One request returns the whole dashboard.

| Action | Limit |
|---|---|
| Public view and recheck | 600/min per client address |
| Refused public requests | 60/min per client address |
| Unsubscribe page | 30/min per client address |
| Test connection | 10/min per person, 30/min per workspace |
| Send now | 3/hour per digest, 20/hour per workspace |
| Work-item CSV | 10/min per person |

600/min supports about 200 open embeds behind one address. The loader forwards `X-Forwarded-For`; otherwise every visitor would appear as the space server. That header can be forged unless `NUM_PROXIES` is set, so address limits are only a first barrier. The real protection is that visitors cannot supply parameters and at most one computation runs per widget.

## R9. External source fetching

**Decision**: Extend `url_security.py` with an optional address policy and a per-hop header callback. Existing callers keep their behaviour. A new `utils/dashboards/external_source.py` uses them.

Address rules, applied to **every** resolved address at **every** hop:

1. Always refuse loopback, link-local, unspecified, multicast, reserved and cloud-metadata addresses, and IPv6 forms that embed them. Metadata includes `169.254.169.254`, `fd00:ec2::254`, `100.100.100.200` and `192.0.0.192`; two of these lie inside ranges that look like ordinary private networks, so they are listed explicitly.
2. Allow public addresses.
3. Allow any other address only when `IS_SELF_MANAGED` is true, the address is inside an instance-permitted network, and the workspace lists the host or a range containing the address.
4. If any address of a host fails, refuse the host.

`WEBHOOK_ALLOWED_IPS` and `WEBHOOK_ALLOWED_HOSTS` are not consulted.

- **Header**: sent only when the hop's scheme, host and port equal the origin the value was entered for.
- **URL**: `http`/`https` only; embedded sign-in details are refused at every hop, because `_split_target` would otherwise turn them into credentials.
- **Limits**: 5 redirects, 1 MB after decompression, 10 s in total. `requests` timeouts apply per socket operation, so a slow sender could exceed the total. Fetches therefore run only in Celery with `soft_time_limit=10` and `time_limit=12`.
- **Test connection** is also a task. The API returns a test id and the client polls. The result stays in Redis for 5 minutes, readable only by the person who started it. This keeps outgoing calls out of the API process.
- **JSON path**: a small parser for `a.b[0].c`, at most 20 steps. The value must be a finite JSON number or a plain numeric string. No JSONPath library, so no filters or expressions.
- **Schedule**: `next_fetch_at` per source, claimed each minute with `SKIP LOCKED` and a lease. Sources are fetched at their interval whether or not anyone is viewing (FR-026), and skipped when the dashboard, workspace, feature or instance switch is off.

## R10. Header secrets

**Decision**: Encrypt a JSON object of `{origin, value}` with the existing Fernet helper, through a wrapper that raises on failure. Keeping the origin inside the encrypted value ties them together.

- Serializers expose only `has_saved_header_value`.
- On save or test, a changed origin without a new value is refused with "enter the value again".
- Task arguments carry ids only. An unsaved test value travels encrypted.
- Header names must be valid tokens and not `Host`, `Content-Length`, `Transfer-Encoding`, `Connection` or similar. Values may not contain control characters. This is checked before calling `requests`, whose own error message would include the value.
- Fetch errors are logged by category and widget id, never with `str(exception)`.
- Before an excerpt is stored or shown, the value is removed in raw, URL-encoded, base64 and JSON-escaped form, along with the part after a scheme word such as `Bearer`. Removal happens on the full body and truncation to 4 KB afterwards, so a value cut in half is not left behind.
- Deleting the widget or dashboard erases the stored value immediately.

`SECRET_KEY` must be stable. If it changes, saved values cannot be read and the widget asks for the value again.

## R11. Digests

**Decision**:

- **Dispatch**: a beat task every 30 s selects due digests with `SKIP LOCKED`. In one transaction it creates the `DigestSend` row and advances `next_run_at`. `UNIQUE(digest, scheduled_for)` prevents a second send for an occurrence.
- **Snapshot**: computed once as the owner's scope with saved filters, then stored on the send row so all recipients and retries get identical content. It is erased when the send finishes, or after 24 hours. Object storage is not used because the default ACL is `public-read`.
- **Delivery**: one `DigestDelivery` per address, moved from `pending` to `sending` by a conditional update before SMTP starts. Failures before the server accepts the message are retried up to twice. If the outcome is unknown the delivery is marked failed and not retried, because a duplicate is worse than a miss (SC-008). Batches of 25 share one SMTP connection.
- **Recovery**: the dispatcher also requeues sends left unfinished for 2 minutes. It continues deliveries that are still `pending` from the stored snapshot, and marks those stuck in `sending` as failed.
- **Recipients**: resolved at send time. Inactive members are dropped, addresses are compared in lower case so each gets one copy, and any address with an unsubscribed row in that digest is skipped.
- **Time**: `zoneinfo`. Day 29–31 is clamped to the month's last day. A skipped local time moves to the next valid time, and a repeated one uses the first. Occurrences more than 6 hours late are recorded as skipped.
- **Email**: `EmailMultiAlternatives` through the configured SMTP settings, inline images by content id, autoescaped template. Control characters are refused in subject and sender name, and `formataddr` builds the sender. Only the display name changes, never the address.
- **Unsubscribe**: signed token holding the recipient id. Opening the page changes nothing; the button sends a POST. The `List-Unsubscribe` header links to the page, but `List-Unsubscribe-Post` is left out because one-click unsubscribing has no confirming click. The page can also resubscribe.
- **Send now**: the client sends the recipient count it displayed. If the count has changed, the API returns 409 and the dialog is shown again.

## R12. Chart images

**Decision**: One pure TypeScript function, `buildWidgetSvg`, in `packages/utils`, draws every widget type from its result, with all text escaped. It is used for *Download PNG* in web and space, first paint on public pages, and digest images.

For digests the API posts one widget result at a time to `POST /live/render-widget/`, protected by `requireSecretKey`, and `sharp` returns a light-mode PNG. The live server receives figures only and fetches nothing. Changes needed: `LIVE_SERVER_SECRET_KEY` in Django settings, and `font-noto` and `font-noto-cjk` in `Dockerfile.live`, since without system fonts all text would render as empty boxes.

If rendering still fails after retries, the digest goes out with the inline numbers and a note, and the failure is recorded.

**Alternatives**: matplotlib in Python (new dependency, different look); headless Chromium (large image, larger attack surface); DOM screenshots (new dependency, unusable for digests).

## R13. Feature switch and settings

**Decision**: `WorkspaceDashboardSettings.is_enabled` is nullable; null falls back to the instance variable `DASHBOARDS_DEFAULT_ENABLED` (`1` on self-managed, set to `0` on Cloud during beta). Operators change it with `manage.py set_dashboards_enabled <slug> on|off|default`. It is not shown to workspace admins, because it exists for rollout.

Instance settings are `InstanceConfiguration` rows edited in `apps/admin`: `ENABLE_PUBLIC_DASHBOARDS`, `ENABLE_EXTERNAL_METRICS` and `DASHBOARD_INTERNAL_NETWORKS`. The generic configuration endpoint does not validate values, so networks are validated there for this key. An unreadable value counts as "none".

Turning off *Allow public dashboards*, the feature or the instance switch pauses links, and turning it on again resumes them. Only the dashboard's own switch and rotation end a link permanently (FR-052).

## R14. Activity and metrics

**Decision**: A `DashboardActivity` table with an allow-list of detail fields per action. It holds no link keys, embed codes, addresses, emails or header data. Dashboard entries need `view` or `manage`; workspace setting entries need a workspace admin. The dashboard id is stored as a plain UUID so entries outlive deletion.

Counters are incremented in Redis and written to `DashboardMetricDaily` every 5 minutes, then exported by the existing `telemetry_metrics` task. Durations use fixed buckets so p95 can be derived. Clearing Redis can lose up to 5 minutes of counts, which is acceptable for reporting.

## R15. Frontend

- **Grid**: add `react-grid-layout` 2.4.0 to the pnpm catalog. The repository has drag-and-drop helpers but no resizable grid. 3.x was released ten days before this plan, so it is avoided. The widget menu also offers move and resize actions for keyboard users.
- **Layout** is stored on each widget row, and only changed widgets are sent, so edits to different widgets do not overwrite each other.
- **Charts** reuse `@plane/blocks/charts/*` and the existing colour palettes.
- **Presentation mode** is a separate route outside the `(projects)` layout, so it has no navigation. A signed-in session lasts 7 days by default (`SESSION_COOKIE_AGE`), after which a TV shows the access message.
- **Tests**: `apps/web` and `apps/space` have no test runner. Logic is placed in `packages/utils`, which gains `vitest`, already used in four other packages.
- **Translations**: a new `dashboards` namespace in all 22 locales, using the `translate` skill.

## Decisions to review

1. The spec asks the product owner to review its 14 changes from the PRD before planning is finalized. That review has not happened.
2. The public link table is separate from `DeployBoard` (R7).
3. Dashboards use the workspace timezone for date grouping (R3).
4. After an ownership transfer, public pages and digests resume with the **new** owner's view, which may include more work. The transfer dialog says so. The previous owner becomes an editor if eligible.
5. FR-016 lets an editor who is a *restricted guest* in a project add it to a widget. On a public dashboard, or if the owner schedules a digest, the owner's full totals for that project would then be shown. Digests started by that editor are blocked by FR-038. The plan follows the spec; requiring unrestricted access in the picker would close the gap.
6. Workspace and instance switches pause public links instead of ending them (R13).
7. Rate limits in R8 are initial values.
