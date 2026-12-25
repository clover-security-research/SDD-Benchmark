# Research: Custom Workspace Dashboards

**Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions, so every choice below was made from the spec and the code in this checkout. Items marked **Review** deserve a look from the product owner or a maintainer.

## 1. What the repository already gives us, and where it falls short

| Existing piece | Use | Gap this feature must close |
|---|---|---|
| `plane/utils/build_chart.py`, `utils/date_utils.get_analytics_filters` | Axis names and the "active member, unarchived project" rule | No guest rule, no estimate sums, joins that multiply rows; dates are truncated in the *caller's* timezone |
| `bgtasks/export_task.py`, `app/permissions/base.issue_hidden_from_guest` | The correct guest rule: project role above guest, or `guest_view_all_features`, or created by the user | Must be a reusable scope object |
| `utils/filters` (`IssueFilterSet`, `ComplexFilterBackend`) | Rich filter syntax for a widget's own filters, and its UI | Assignee, label, cycle and module filters join, so they must be applied as an `id__in` subquery; the field list must be narrowed |
| `utils/url_security.py`, `utils/ip_address.py` | Resolve once, validate, connect to the validated IP; re-validate each redirect; capped body | Headers go to every redirect hop; an allow-listed range bypasses *all* blocks including loopback; timeouts are per socket operation, not total |
| `license/utils/encryption.py` | Fernet encryption at rest | Both functions swallow errors and return `""` |
| `utils/csv_utils.sanitize_csv_row` | Formula neutralisation | None |
| `DeployBoard` (publish links) | None (see §7) | `is_disabled` is not checked; several public views look boards up by anchor without checking the entity type |
| `Notification` model | None | The inbox endpoint only returns `entity_name="issue"`, so dashboard notices would never be seen |
| `RequestLoggerMiddleware` | Request logging | Logs the full path, which would include share, embed and unsubscribe tokens |
| Default `AnonRateThrottle` (30/min per IP) | None on public routes | One office behind NAT opening a wiki page would exhaust it |
| `apps/space` root providers | Theme, translations | `InstanceProvider` fetches the current user and `/api/instances/` (itself anonymously throttled) on every page |
| `apps/web` Caddy | `X-Frame-Options: DENY` on the app | `apps/space` sends no framing header at all |
| `apps/live` | `sharp`, `requireSecretKey` | No chart renderer; the CLI deployment does not set `LIVE_BASE_URL` for the API, so `settings.LIVE_URL` is `None` |
| Default object storage | None | `AWS_DEFAULT_ACL` is `public-read`, so digest snapshots must not go there |

The old `Dashboard`/`Widget` models were dropped in migration `0092`, so the names are free. The web app's `dashboard.store.ts`, `use-dashboard.ts` and `dashboard.service.ts` belong to the removed home dashboard and call endpoints that no longer exist.

## 2. Data visibility scope (FR-013 to FR-017)

**Decision**: One function, `scope_for(user, workspace, project_ids)`, returns an immutable `DataScope`:

- `full_project_ids`: projects where every work item is visible (role above guest, or `guest_view_all_features`).
- `own_project_ids`: projects where only items created by `user_id` are visible.
- `fingerprint`: SHA-256 of the sorted lists, plus `user_id` only when `own_project_ids` is not empty.

It requires an active user, an active undeleted `WorkspaceMember`, an active undeleted `ProjectMember`, and a live unarchived project. Every query starts from `Issue.issue_objects` and applies the scope. No compute function accepts a query without one.

**Rationale**: Two people with the same access share a fingerprint and so a stored result; anyone else cannot. Memberships are read from the primary database on each request, so removals apply at once (FR-008).

**Alternatives**: Cache per user (safe, but misses SC-003). Cache per widget (leaks the owner's figures).

**Coverage rule** (FR-016, FR-041): an editor covers a widget when, for each of its projects the *owner* can see, the editor sees at least as much. Two restricted guests do not cover each other.

**Project picker**: offers projects where both belong *and* the editor's visibility covers the owner's. The second condition is stricter than FR-015 requires. Without it an editor who is a project guest could save a widget that locks them out immediately, and read wider totals from a public page.

## 3. Stored results (FR-014, FR-022, SC-002 to SC-005)

**Decision**: Django's Redis cache, 600-second lifetime.

Key: `dash:res:{widget_id}:{config_version}:{part}:{filters_hash}:{scope_fingerprint}`

- `part` is `totals`, `rows` or `row_count`, so public code never loads rows.
- `filters_hash` covers the effective filters with relative dates resolved to actual days.
- Editing data settings increments `config_version`. Moving or retitling does not.
- Dates are bucketed in the **workspace timezone** through an explicit override. `TimezoneMixin` activates each user's own timezone, so sharing results without this would give wrong day totals.
- `SET NX` single-flight lock: later requests wait up to 2 seconds, then compute.
- Responses carry `computed_at` and `expires_at`. Clients refetch at `expires_at` or after 5 minutes, whichever is first, so an open page never shows older figures.
- Compute may use the read replica. Access and scope checks always use the primary.

**Warming**: every 5 minutes, for dashboards opened in the last **8 days** (a 24-hour window would miss weekly Monday viewers). `DashboardVisit` records who opened each dashboard. The refresher computes those people's *current* scopes, groups by fingerprint, and warms the three most common, plus the owner's when the dashboard is public. Entries with more than 5.5 minutes left are skipped.

**Capacity**: 20,000 dashboards × 12 widgets in 300 seconds is about 800 aggregate queries per second for one scope each. That needs horizontally scaled workers and a read replica. `DASHBOARD_TASK_QUEUE` lets Cloud route this to dedicated workers. It defaults to the existing queue because self-managed workers start without `-Q` and would not consume a new one.

**Review**: SC-002, SC-003 and SC-005 depend on hardware and the spread of access. They are release gates measured in [quickstart.md](./quickstart.md#load-checks), not assumed. If varied audiences miss 90%, raise `DASHBOARD_WARM_SCOPES`. Never widen result sharing.

**Alternatives**: Skip recomputation when nothing changed: rejected, because bulk updates and link tables do not touch `Issue.updated_at`. Materialised tables: more moving parts than a 10-minute cache needs.

## 4. Measures, groupings and filters

- **Counts and sums**: filters apply as subqueries, then one grouping join, so multiple labels or assignees never multiply unrelated rows.
- **Estimate points**: sum `estimate_point.value` where it is a plain number. The result carries `non_numeric_excluded` when others were left out.
- **Cycle progress**: completed ÷ all visible work items, as a percentage. *Number* covers the cycles in the widget filter, or running cycles when none are chosen. *Bar* groups by cycle. No other combination is allowed.
- **Date range** applies to created date, or completed date when grouping by completed date.
- **Date buckets**: day up to 92 days, week up to 1 year, otherwise month.
- **Large groupings**: the top 50 groups, with the rest as "Other", which has no drill-in.
- **Personal filters** replace the saved value for that field only. Widget filters always still apply. Hidden label or assignee ids in saved filters are reported to the viewer only as a count.

The full matrix is in [data-model.md](./data-model.md#supported-combinations).

## 5. Drill-in and CSV

**Decision**: A side panel in the dashboard, served by a paginated endpoint that uses the same query builder as the chart. CSV is a streamed response from the same builder.

**Rationale**: One builder guarantees the list matches the bar. Mapping to existing workspace views would duplicate the guest rule and cannot express every filter. At 10,000 rows of five columns, a background export and stored file are unnecessary. Truncation is reported in `X-Plane-Truncated` and shown as a notice.

## 6. Chart images (FR-018, FR-039)

**Decision**: One pure TypeScript SVG renderer in `packages/utils/src/dashboards/`, used in three places:

- **Digests**: `apps/live` gets a `/render-widget` endpoint behind `requireSecretKey` that renders SVG and converts it with the `sharp` it already has.
- **Download PNG**: the browser draws the same SVG to a canvas.
- **Public page and embeds**: show the SVG directly, so `apps/space` needs no charting library.

All text is XML-escaped and the renderer never emits links, scripts or external references. The live image needs `fontconfig` and Noto fonts, including CJK, or labels will be blank.

**Alternatives**: Headless Chromium (large, more attack surface). Matplotlib (heavy, looks different). Recharts on the server (needs a DOM to size, relies on Tailwind classes).

**Deployment**: `LIVE_BASE_URL` must be set for the API and workers in the CLI and AIO deployments. Rendering is retried twice. If it still fails, the email is sent with figures as text and the image marked as missing.

## 7. Public pages and embeds (FR-047 to FR-058)

**Decision**: A new `DashboardPublicShare` model, not `DeployBoard`.

- Public link: a 256-bit random token on the share row.
- Embed code: `django.core.signing` with its own salt over `{share_id, expiry}`, 1 to 365 days.
- Turning off or rotating revokes the row. Turning on creates a new one. Embed codes name a share id, so they end with it and cannot come back.
- The share stores the owner it was created for, so an ownership change invalidates it even if the revoke step failed.

Every request runs one indexed query covering share, dashboard, workspace, owner account and role, workspace setting and feature state, plus the instance switch. This costs a few milliseconds, which reconciles FR-053 with SC-004. Results come from the owner-scope cache in one bundle.

**Rationale for a new model**: existing public views that look up any `DeployBoard` by anchor would start matching dashboard anchors.

**Output**: a dedicated serializer built field by field from an allow-list, never by removing fields from the app payload. Group ids become positions. Email-like text is masked in titles, units and every group name, not only assignees.

**Framing**: embed route sends `frame-ancestors *`. The public page sends `frame-ancestors 'none'` and `X-Frame-Options: DENY`. Existing project boards are unchanged (out of scope). All three new routes send `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow` and `Cache-Control: no-store`.

**No sign-in**: public views set `authentication_classes = []`, clients use `credentials: "omit"`, and the new routes sit outside `InstanceProvider`.

**Rate limit**: 1,200 per minute per link and address, and 30 per minute per address for invalid tokens. Data is fetched by the browser, not a server loader, because a loader would make all visitors share the space server's address.

**Review**: FR-050 lists exactly what may be delivered and does not include the dashboard's name or description. The plan follows it literally, so public pages have a generic heading.

## 8. External metrics (FR-027 to FR-037)

**Decision**: Extend `url_security.py` with optional arguments whose defaults leave webhooks and link previews unchanged.

- **Address policy**: a callable decides per resolved IP. Loopback, link-local, unspecified, multicast and metadata addresses are always refused, including `fd00:ec2::254`, `100.100.100.200` and `168.63.129.16`, which look like ordinary private or public addresses. Addresses embedded in IPv6 forms are unwrapped first. A private address passes only if the instance permits its range **and** the workspace lists that host or range. `WEBHOOK_ALLOWED_*` does not apply.
- **Secret header**: decided per hop. Sent only while scheme, host and port equal the saved origin. Once a chain leaves that origin the header is never sent again, even if it returns.
- **Credentials in URLs**: refused in the configured address and in redirect targets.
- **Total time**: a 10-second deadline over DNS, connect, redirects and body, enforced by waiting on a bounded worker thread. The fetch checks the deadline before each new connection, so an abandoned attempt opens no more.
- **Body**: 1 MB cap, `Accept-Encoding: identity`.
- **Header rules**: valid token name, no control characters, and a deny-list of framing, routing and proxy headers (listed in the contract).
- **Value path**: a small parser for `a.b[0].c`, with no expression evaluation. Only finite JSON numbers count.

**Secrets**: encryption goes through a wrapper that raises on an empty result. Decryption failure is a source error, never a request without the header. Excerpts are masked over the whole body *before* cutting to 4 KB, covering the full value, the part after a scheme such as `Bearer`, and URL-encoded, Base64 and JSON-escaped forms. A number equal to the secret is rejected. Logs carry a category code, never exception text, since `requests` errors include URLs.

**Refresh**: a task each minute claims due sources with `SKIP LOCKED`. Results are written only if `config_version` is unchanged since the fetch began.

**Known limit**: the spec lets an editor test other paths on the same server with a stored token (US5 scenario 3). An editor can therefore read whatever that token can read there. The editor UI should advise narrowly scoped tokens. **Review**.

## 9. Digests (FR-038 to FR-046)

- **Scheduling**: a minute task claims digests with `next_run_at <= now` using `SKIP LOCKED`, inserts a run unique on `(digest, scheduled_for)`, and advances `next_run_at`. Runs more than 60 minutes late (long outage) are recorded as missed, not sent.
- **Clock changes**: a pure function computes the next run from local calendar dates. A skipped time moves to the first valid minute. A repeated time uses the first occurrence. Short months use the last day.
- **Snapshot**: built once per run with the owner's current scope and saved filters, then kept in Redis for one hour. All recipients get the same content.
- **Exactly one copy**: one delivery row per run and address. A task claims it with a conditional update to `sending`. Only failures that definitely happened before the server accepted the message are retried. Anything ambiguous becomes `uncertain` and is not resent, because the spec ranks "never twice" above "always once".
- **Checks**: feature state, owner eligibility, pause state and recipient eligibility are checked again before each delivery.
- **Unsubscribe**: a random token per recipient row. Rows are deactivated, never deleted, so a re-added address keeps its state (and `hard_delete` does not remove it). The link opens a page in `apps/space`, and only its button changes state.
- **CSV attachments** contain the rows the table displays (up to 50), with its columns.
- **Injection**: Django escaping for HTML, control characters removed from subject and sender name, one address per message.

**Notices** to owners and admins are sent by email, because the inbox does not show non-work-item notifications.

## 10. Ownership and suspension

The owner is eligible when their account is active and they are an active workspace admin or member. This is checked on every public request and delivery. A 5-minute sweep also makes it permanent: it revokes the share, pauses digests and emails workspace admins once. Otherwise a former owner who is later re-invited would silently revive an old public link.

An ineligible owner who is still in the workspace as a guest is treated as a viewer.

## 11. Feature control

- **Per workspace** (FR-062): `WorkspaceDashboardSettings.is_enabled`, nullable. Null follows `DASHBOARDS_DEFAULT_ENABLED` (on; Cloud sets it off during beta). Only instance admins can change it. When off, all dashboard routes return 404.
- **Instance** (FR-060, FR-033): three `InstanceConfiguration` keys. The generic configuration endpoint does not validate values, so ranges need explicit validation there. Unparseable ranges are ignored at runtime. The anonymous `/api/instances/` response exposes only the two switches, never the ranges.
- **Cloud** (FR-034): decided by `settings.IS_SELF_MANAGED`.

## 12. Frontend

- **Grid**: add `react-grid-layout` to the pnpm catalog. It provides 12 columns, dragging, resizing and collision handling. The existing Atlaskit drag library has no grid or resize support. Move and resize are also offered from the widget menu for keyboard users.
- **Charts in the app**: existing `@plane/blocks/charts/*`, with an added optional item-click callback for drill-in.
- **Tests**: `apps/web` has no test runner, so logic (SVG, layout, schedules, formatting) goes in `@plane/utils`, which gains the catalog's Vitest.
- **Old home-dashboard code**: replace the unused store, hook and service in `apps/web`. Remove `packages/services/src/dashboard` and the old types only if a final search shows no use.

## 13. Measurement (FR-066)

Redis counters are flushed each minute to `DashboardMetricDaily`. Rows hold date, metric, count and sum, with no names or addresses. Counters cannot live only in Redis because the API clears the cache on start. Weekly viewers come from `DashboardVisit`. `telemetry_metrics.py` exports the totals when instance telemetry is on. Latency is also logged with ids and category codes only.
