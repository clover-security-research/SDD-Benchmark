# Research: Workspace Dashboards

**Feature**: `001-workspace-dashboards` | **Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md)

Each entry follows the format: **Decision**, **Rationale**, **Alternatives considered**. Repository paths are project-relative. Findings marked *verified* were read in the code during planning.

## Unknowns resolved

The spec has no `[NEEDS CLARIFICATION]` markers. The following were the open technical questions, resolved below.

---

### R-1: Which visibility rule decides which projects a viewer's widgets count? (verified)

**Decision**: A viewer's in-app widget scope is `ProjectMember` rows that are active for that user in the workspace, intersected with the widget's projects. This applies to every role, including workspace admins and guests. The helper lives in `plane/utils/dashboards/policy.py` and is shared by widget compute, CSV and drill-in.

**Rationale**: FR-014 says "computed only over the widget's projects that this person is a member of" and "follow the same visibility rule the workspace Analytics page follows today". The Analytics endpoints do this in two ways:

- `DefaultAnalyticsEndpoint` (`plane/app/views/analytic/base.py`, about line 264) allows Admin, Member and Guest, and filters issues by a join on active `ProjectMember`. This is the closest match to "workspace Analytics page".
- `ProjectStatsEndpoint` (`plane/app/views/analytic/project_analytics.py`, about lines 410–440) also lets members see public projects (`network=2`) and admins see every project. That is project-stats, not the workspace Analytics page, and it would count work the spec says a member cannot open.

The membership-only rule is therefore used. It is the stricter of the two and matches the spec's wording.

**Alternatives considered**:
- *Admin sees all projects* (as in `ProjectStatsEndpoint`): rejected because it contradicts FR-014 and the Independent Test in User Story 1 (totals differ by project membership).
- *Member also sees public projects* (`network=2`): rejected for the same reason; a public project's work is not counted unless the person is a member.

**Follow-up**: The Analytics code inlines this rule in each view. Extract it into the shared helper and have `DefaultAnalyticsEndpoint` call it too, so both cannot drift apart. This is a refactor with no behavior change and must be covered by existing Analytics tests before it lands.

---

### R-2: Can widget computation reuse the existing Analytics query builders? (verified in part)

**Decision**: Reuse `plane/utils/build_chart.py` (`get_x_axis_field`, `build_analytics_chart`) and the grouping logic in `plane/utils/analytics_plot.py` for Number, Bar, Line, Pie/Donut counts and groupings. Pass the viewer's visible project ids as the project filter. Add a thin adapter `plane/utils/dashboards/query.py` for: dashboard-level filters (date range, priority, label, assignee), widget-level filters, the Table row listing (limit 50 with chosen columns), and the measures that the existing builders may not cover (estimate points, cycle progress).

**Rationale**: The existing builder already groups work items by the fields FR-012 names (state, state group, priority, assignee, label, cycle, module, created and completed date) and is what the Analytics page uses, so the numbers match the owner's Analytics view. Building a second aggregation would risk the totals disagreeing.

**Alternatives considered**:
- *Write new ORM aggregations per widget type*: rejected; duplicates logic and risks drift from Analytics.
- *Run raw SQL from user-picked fields*: rejected; spec Out of scope excludes custom SQL, and it would widen the attack surface.

**Open point for implementation**: confirm during the foundation phase whether `build_chart.py` supports estimate-point and cycle-progress measures. If not, extend it with a measure parameter rather than adding a parallel path. This is the riskiest reuse; see R-10.

---

### R-3: How do in-app results get cached for 10 minutes, and how do they stop being used after an edit? (verified cache backend)

**Decision**: Use the existing Redis cache (`django_redis`, configured in `plane/settings/common.py`). Cache key = `dash:wres:{widget_id}:{widget_version}:{sha256(settings_json)}:{date_range}:{tz}:{viewer_scope_hash}`, TTL 600 s. Editing a widget bumps `DashboardWidget.version`, so previous entries are never matched again (FR-017). `viewer_scope_hash` is a hash of the sorted visible project ids, so two people with the same project set share results and a guest never reads a member's wider result.

**Rationale**: Cache keys that include the widget version satisfy "stop being used" without a delete step and without races. Sharing by project set keeps the 90% served-from-results target (SC-003) realistic for the Monday peak, because most viewers share a scope.

**Alternatives considered**:
- *Delete cache keys on save*: rejected; races with in-flight computes can re-store stale data.
- *Per-viewer keys only*: rejected; lowers hit rate for SC-003.
- *Database cache table*: rejected for in-app use; Redis is already the cache backend.

---

### R-4: How are digest pictures rendered on the server? (verified: no renderer exists)

**Decision**: Add **`matplotlib`** (Agg backend, no GUI) as a pinned dependency in `apps/api/pyproject.toml` via `uv add matplotlib==<version>`, and render light-theme PNGs for Number, Bar, Line, Pie/Donut in `plane/utils/dashboards/charts_png.py`. Table widgets are represented in the email by their row count and CSV attachment, not by an image.

**Rationale**: The spec's Dependencies section assumes "existing chart rendering used for digest pictures". The planning survey found none: the only charting is client-side (`recharts` in `apps/web` and `packages/blocks`) and there is no headless browser in the API. matplotlib is a standard, pure-Python-plus-wheel dependency, renders deterministically, and needs no browser in the worker image.

**Alternatives considered**:
- *Playwright / headless Chromium capturing the in-app chart*: rejected. Adds a large browser runtime to the worker container, is slower per digest, and is fragile under the 2-minute delivery target (FR-030).
- *Server-side SVG with a rasterizer (cairosvg)*: viable, but needs native Cairo libraries in the image; matplotlib avoids that.
- *Send HTML/SVG charts without images*: rejected; email clients do not render them reliably, and the spec requires pictures (FR-028). The spec's Assumptions already record "email clients render light images reliably".

**Risk**: New native-wheel dependency. Confirm the production image builds (psycopg-c is source-built, matplotlib ships wheels for the platform). Record the chosen version in `uv.lock`.

---

### R-5: How are External metric fetches made safe? (verified helpers; one deviation)

**Decision**: `plane/utils/dashboards/external_fetch.py` calls `plane/utils/url_security.py:pinned_fetch_following_redirects` with:
- `allowed_ips` = networks from the workspace's Internal sources;
- `allowed_hosts` = hosts from Internal sources;
- `timeout` = 10 s total (FR-023), with `read_capped_body` at 1 MB;
- `max_redirects` = 5, each hop re-validated and re-pinned (FR-020).

Before any of that, the wrapper **rejects loopback, link-local, unspecified and multicast addresses outright**, including when they appear in Internal sources. It also rejects non-`http(s)` schemes and any URL whose host is `localhost`, reusing the webhook rules from `plane/utils/ip_address.py:validate_url` and `plane/app/serializers/webhook.py` (FR-021).

**Rationale**: `resolve_and_validate` (`plane/utils/ip_address.py`) returns early when an address matches `allowed_ips`, before `is_blocked_ip` is applied, so an operator who lists `127.0.0.1/32` or `169.254.0.0/16` would make them reachable. The spec says loopback and link-local are never reachable (Assumptions, Security; FR-022), so the wrapper must enforce that itself rather than rely on the shared helper.

**Alternatives considered**:
- *Use the webhook path unchanged*: rejected because of the bypass above.
- *Write a new fetcher*: rejected; the pinned-IP adapter and per-hop validation already exist and are the repo's SSRF defense.

**Metric**: count external fetches by outcome and latency per workspace (FR-048).

---

### R-6: How is the workspace `dashboards` flag and the instance-level switch built? (verified: no flag framework)

**Decision**:
- **Workspace flag**: a small `WorkspaceFeatureFlag` table (`workspace`, `key`, `is_enabled`, unique on `workspace`+`key`). The key `dashboards` is read by a helper in `plane/utils/dashboards/policy.py`. Default is **enabled** for every workspace. A workspace admin can switch it off in Settings.
- **Instance switches**: `ENABLE_PUBLIC_DASHBOARDS` and `ENABLE_EXTERNAL_METRIC_WIDGETS`, added to `plane/utils/instance_config_variables/core.py` with default `"1"`. They are exposed through the existing instance configuration endpoint (`plane/license/api/views/configuration.py`) and read by the API on each request. When off, the public-link and external-metric endpoints return a refusal.

**Rationale**: The survey found no feature-flag framework, so the smallest addition that fits the repo is a table for the per-workspace flag and the existing instance-config mechanism for instance switches. Both defaults are "on", which follows FR-046, and the spec's rollout says the feature is delivered as new data only.

**Alternatives considered**:
- *Add a JSON column on `Workspace`*: rejected; migrates a core table for one flag.
- *Third-party flag service (Unleash, LaunchDarkly)*: rejected; no existing integration and needs a new service.
- *Default off for existing workspaces*: rejected for this plan because FR-047 says the sidebar entry appears when the flag is on; a reviewer may choose "off" for GA. The default is a one-line change.

---

### R-7: How are digests, delivery and unsubscribe built with the existing email stack? (verified pattern)

**Decision**:
- Send each recipient one email in a new task `plane/bgtasks/dashboard_digest_task.py`, following the pattern in `plane/bgtasks/analytic_plot_export.py` and `forgot_password_task.py`: `render_to_string` + `EmailMultiAlternatives` + `get_connection`.
- Templates in `apps/api/templates/emails/dashboards/` (`digest.html`, `digest.txt`).
- **Schedule**: a Celery beat entry `dispatch-due-dashboard-digests` runs every minute, finds digests whose next run is due, computes the owner-view snapshot once per digest, and fans out one task per recipient. This meets the "within 2 minutes" target (FR-030) with margin.
- **DST**: schedule evaluation uses the digest's IANA time zone via `zoneinfo`. A local time that does not exist (spring forward) is sent at the first instant after the change; a repeated local time (fall back) is sent once, on the first occurrence (spec edge case).
- **Unsubscribe**: a link carrying a token signed with `django.core.signing` (salt `dashboards.digest.unsubscribe`), containing digest id and recipient id. It needs no login. Clicking it sets `unsubscribed_at` on that recipient row only (FR-032). It is served from the `space` surface so it works without a Plane session.
- **Delivery record**: `DashboardDigestDelivery` stores digest id, trigger (scheduled or manual), recipient count and outcome, and a bounce is recorded against it when the SMTP error identifies a refused recipient. Bounce handling beyond that is out of scope (see R-9).
- **Sender name**: workspace name unless set in `DashboardWorkspaceSettings` (spec Assumptions).

**Rationale**: Reusing the proven send pattern keeps email configuration and logging consistent. A per-recipient task means one bad address cannot delay others, which the spec requires (bounce edge case).

**Alternatives considered**:
- *One email to all recipients*: rejected; FR-030 requires individual emails and it would expose addresses to each other.
- *Use Celery `crontab` directly instead of a minute-level dispatcher*: rejected; `django_celery_beat`'s `DatabaseScheduler` is already in use, and a dispatcher keeps per-digest time zones and DST in one place.

---

### R-8: How do public pages and embeds stay fast and revocable? (verified patterns)

**Decision**:
- **Public address**: `DashboardPublicLink` holds a random slug (`secrets.token_urlsafe(16)`), `is_enabled`, and `link_version` (integer). Rotate sets a new slug and bumps `link_version`. Disable sets `is_enabled = False`. Both take effect on the next request, with no cache window (FR-039, FR-040, SC-007).
- **Embed codes**: a signed token (`django.core.signing.TimestampSigner`, salt `dashboards.embed`) containing dashboard id and `link_version`. It is accepted only if `max_age` is ≤ 365 days, the link is enabled, and the embedded `link_version` equals the current one (FR-041). Rotation or disable therefore invalidates all earlier codes at once.
- **Hot path**: the public page and embed read `DashboardSnapshot` rows (owner-view widget payloads, PostgreSQL). A Celery beat job `refresh-dashboard-snapshots` recomputes snapshots for dashboards with an enabled public link or an active digest, in batches, every 10 minutes (FR-042, SC-005). On a snapshot miss the endpoint computes once and stores the result, with a lock to avoid a stampede.
- **Data boundary**: the public serializer is a separate, allow-listed shape. It contains widget type, title, numbers, group labels and counts. It never contains work-item titles, comments or person fields (FR-038). Table widgets return `row_count` only.

**Rationale**: Keeping the link version in the token makes revocation immediate without a token store. Serving from the snapshot keeps embeds well under the 300 ms target.

**Alternatives considered**:
- *Store embed codes in a table and check them each time*: rejected; more state and no benefit over a versioned signature for this need.
- *Compute on every public request, cached in Redis only*: rejected; a Redis eviction would put compute on the public hot path, against FR-042.

---

### R-9: Digest external recipients receive work-item titles in CSV attachments (risk, kept as the spec requires)

**Decision**: Implement FR-029 as written: every recipient, including external addresses, receives the owner's full snapshot, and the CSV for each Table widget lists work-item titles, assignees and due dates from projects the external recipient cannot open. The CSV builder (`plane/utils/dashboards/csv_export.py`) is the single place where this is decided, so the fallback in the spec (exclude CSV attachments for external recipients) is a one-function change.

**Rationale**: The spec records this as a deliberate PRD requirement, with a note that the security review must confirm it before GA. The plan keeps that decision explicit instead of changing the product rule silently.

**Alternatives considered**:
- *Exclude CSVs for external recipients now*: a reasonable safer default, and the spec names it as the fallback. Not chosen because it overrides the stated PRD requirement, which the user did not ask this step to change. **Recommendation to the reviewer**: decide before GA; the code is ready for either choice.

**Required action**: Put this on the GA checklist and in the security review (`/security-review`) before release.

---

### R-10: Risks and unknowns to confirm during implementation

| # | Risk | Mitigation / check |
|---|------|--------------------|
| 1 | `build_chart.py` may not cover estimate points or cycle progress as measures | Check in phase 1; extend with a measure parameter if needed |
| 2 | Matplotlib wheel availability for the production image | Build the production image in CI before merge |
| 3 | Extracting the Analytics visibility rule could change Analytics results | Keep the refactor behind existing Analytics tests; add a parity test |
| 4 | "Workspace activity feed" does not exist as a general feed | New `DashboardActivity` table; read endpoint in the workspace API; decision recorded in plan Complexity Tracking |
| 5 | No bounce webhook exists in the repo | Bounces recorded only from SMTP refusal in the send task; note as limitation |
| 6 | Owner removal handoff (ownership to the admin who removed them) needs a hook in workspace-member removal | Locate the removal path in the workspace members API during foundation |
| 7 | 20,000-dashboard refresh within 5 minutes (SC-010) | Batch by dashboard id; refresh only dashboards with public link, digest, or opened in the last 24 h; load-test in phase 8 |
| 8 | Header secret at rest | Encrypt header value with `cryptography` (already a dependency; the instance config code already encrypts secrets); decrypt only for owner and editor requests |
| 9 | Existing deprecated dashboard migrations (`0090`, `0092`, `0093`) | New models use new table names (`dashboard_*`); do not reuse `DeprecatedDashboard*` names |

---

### Decisions taken in planning (summary for review)

The spec was written without a stakeholder answer, and this plan takes further decisions. Each is reversible:

1. Membership-only visibility for every role, including admins and guests (R-1).
2. matplotlib for digest pictures, rather than a browser (R-4).
3. External-metric loopback and link-local are always refused, even when listed (R-5).
4. Workspace `dashboards` flag default on, implemented as a new `WorkspaceFeatureFlag` table (R-6).
5. Public page and embeds served from `apps/space`, read from owner-view snapshots (R-8).
6. A new `DashboardActivity` table as the workspace activity record for dashboard events (R-10 #4).
7. Digest external CSV exposure kept as the spec requires, flagged for security review (R-9).
