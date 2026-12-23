# Data Model: Custom Dashboards

## Dashboard

Workspace-owned report container with `owner_id` and workspace foreign keys, name, description, icon, access mode (`private`, `specific_people`, `workspace`), saved default filters, revision/version, and public-enabled state. Inherit UUID, timestamps, and audit fields from the Plane `BaseModel` conventions. Keep board-level filter defaults separate from per-viewer overrides.

**Relationships**: one dashboard has 0–24 widgets, access entries, viewer preferences, digests, one public-share state, activity entries, and many metric/delivery records through its widgets or digests. Owner must be an active workspace member when assigned. Dashboard list/detail queries are workspace-scoped.

**Validation and transitions**:

- Name is required; description/icon may be empty.
- Widget creation and duplication lock or atomically check the dashboard's widget set so concurrent writes cannot exceed 24.
- A private dashboard is visible to its owner and workspace admins; specific-people mode also uses explicit access records; workspace mode grants view access to active members and guests.
- Only owner/workspace admin can transfer ownership; target must be an active member. Workspace admins can delete. Soft-delete using existing model conventions and invalidate cache/share state.
- Public access can only be enabled when instance and workspace gates permit it. Turning it off disables public and embed grants.

## DashboardWidget

Child of Dashboard with stable widget key, title, type (`number`, `bar`, `line`, `pie`, `donut`, `table`, `external_metric`), layout (`x`, `y`, `width`, `height` in a 12-column grid), validated configuration JSON, display options, and order. A through-model relates Plane-data widgets to selected projects. External metric source configuration includes URL, JSON path, unit, refresh interval, encrypted request header, last successful numeric value/time, and latest error status/excerpt.

**Relationships**: belongs to a dashboard; has selected projects, optional external metric history samples, and cached data derived outside persistence.

**Validation**:

- Position and span remain within the 12-column grid; width/height must be positive.
- A table configuration has selected columns and server-enforced maximum of 50 returned items.
- Plane measures are work-item count, estimate points, or cycle progress; groupings and widget-level filters are restricted to the enumerated spec options.
- Selected projects must belong to the same workspace. When calculating data, selected IDs are intersected with current effective project access.
- External URL scheme must be HTTP(S), destination cannot be localhost, and private destinations require workspace approval. Every redirect is independently revalidated. Refresh interval is exactly 5, 15, or 60 minutes. Header values are encrypted at rest and are returned only in owner/editor management responses.
- A failed external fetch updates error metadata but preserves last-good value/sample.

## DashboardWidgetProject

Join entity for a widget's selected Plane projects. Fields: widget FK, project FK, created timestamp. Enforce uniqueness on `(widget_id, project_id)` and same-workspace validity at serializer/service boundary; cascade or remove the join when a project or widget is deleted.

## DashboardAccess

Explicit people access record with dashboard FK, workspace member/user FK, role (`editor`, `viewer`), actor and timestamps. Enforce one access row per dashboard/user. Owners are represented by Dashboard ownership, not duplicated as editors. Guests can be viewers. Owner/editor management must verify eligible workspace roles; guests cannot be editors. Access removal takes effect on the next request.

## DashboardViewerPreference

Per-user dashboard view overrides, keyed uniquely by dashboard and user. Stores only personal filter selections (date range, priority, labels, assignees) and update timestamps. Preferences never change dashboard defaults and are ignored by public pages and digest generation.

## DashboardMetricSample

External metric history row with widget FK, numeric value, sampled timestamp, fetch status, and optional bounded error code/message metadata. Only successful values enter the sparkline series; last-good value is also available on the widget for efficient display. Apply a retention policy appropriate to the selected 5/15/60-minute cadence before release so samples remain bounded.

## DashboardDigest

Dashboard child with active flag, frequency (`daily`, `weekly`, `monthly`), selected weekdays or month day, local delivery time, IANA timezone, computed UTC `next_run_at`, subject, creator, and timestamps. Enforce at most five active digest rows per dashboard. On timezone/schedule edits, recompute the next due instant.

## DashboardDigestRecipient

Digest child with either member user FK or normalized external email, per-recipient unsubscribe state/token, and timestamps. Enforce a single representation per recipient/digest; cap external addresses at 20. Member removal and recipient unsubscribe are checked immediately before delivery. Store only a hash of each unsubscribe token and send the raw token only in that recipient's email link.

## DashboardDigestDelivery

One logical send record with digest FK, trigger (`scheduled`, `manual`), idempotency key/due occurrence, claimed/sent timestamps, status/error metadata, snapshot reference or serialized snapshot, and recipient count. Snapshot data is computed once under the owner's current accessible project scope and reused for all recipients. A unique occurrence key prevents duplicate sends after worker retry. Records satisfy the activity requirement for scheduled/manual sends.

## DashboardShare and DashboardEmbedGrant

`DashboardShare` tracks public enabled state and the current renewable public link token/rotation version. `DashboardEmbedGrant` tracks separately issued embed token, issued time, expiration at issue + 365 days, and revoked state. Store tokens encrypted or as one-way digests according to the API's copy/reissue lifecycle; only reveal clear tokens to authorized editors at issuance/copy. Public links stop working after rotation. All share and embed requests also check workspace/instance gates, dashboard state, and token expiry at request time.

## WorkspaceDashboardSettings

One settings row per workspace containing local public-dashboard and external-metric enablement flags (subject to the instance-wide gate), approved internal hostnames/CIDR ranges, and digest sender display name. Only workspace admins can edit. Internal ranges are parsed/canonicalized before saving and are passed to the SSRF-safe fetch helper, never directly to a general HTTP client.

## DashboardActivity

Workspace/dashboard-scoped activity record with actor, dashboard reference or immutable dashboard ID, event type (`created`, `deleted`, `sharing_changed`, `public_access_changed`), safe event metadata, and timestamp. Avoid recording secret headers, public tokens, recipient emails, or work-item payloads. Dashboard delete history retains enough identifiers to represent the event after soft deletion.

## Authorization and data-flow invariants

1. Workspace membership and dashboard access are checked before the dashboard or widget config is returned.
2. Plane-data queries apply dashboard-selected projects and the requester's current project visibility together; guest checks use the same project scope.
3. Public and digest snapshots use the current owner's access and a server-only aggregate shape. Public table widgets expose a count, never rows.
4. Share gates and token validity are checked before cache reads. Cache keys include dashboard revision and effective project scope; access changes invalidate or bypass old entries.
5. Widget count and digest/external-recipient limits are enforced transactionally on writes, with clear API validation errors for over-limit requests.
