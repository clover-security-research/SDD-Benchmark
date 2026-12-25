# Contract: Digest Email, Renderer and External Metric Fetch

**Scope**: Internal contracts between the API, Celery workers, the digest renderer worker, object storage and outbound email. These are not public APIs, but they define what each side can rely on. The renderer is a new service (research R8).

---

## 1. Schedule dispatch

**Task**: `plane.bgtasks.dashboard_digest_task.dispatch_due_digests`
**Beat**: every minute (`crontab()`).

Behaviour:
1. Select digests where `enabled = true AND next_run_at <= now()` with `FOR UPDATE SKIP LOCKED`, limit 200 per tick.
2. For each: if the owner is no longer an active workspace member, or the dashboard is deleted, skip and notify workspace admins (Assumptions, owner removed). Do not send.
3. Otherwise, in the same transaction, set `next_run_at` to the next occurrence (computed with `zoneinfo`, research R7) and queue `send_dashboard_digest(digest_id, trigger="scheduled", scheduled_for=<old next_run_at>)`.
4. A digest whose dashboard has no widgets: set `last_run_status = skipped_no_widgets`, advance `next_run_at`, send nothing (edge case).

Idempotence: the transaction advances `next_run_at` before the task is queued. A crash after commit but before queueing loses one run, which is logged and surfaced as `failed` on the next digest status poll. A duplicate queue cannot happen because the same row is never selected twice in a slot.

---

## 2. Digest send

**Task**: `plane.bgtasks.dashboard_digest_task.send_dashboard_digest(digest_id, trigger, scheduled_for=None)`
**Trigger values**: `scheduled` | `manual`.

Steps:
1. Build the owner snapshot once: `services/dashboard/snapshot.py` computes every widget as the owner sees it, using the owner's visible projects at this moment (FR-028, Assumptions). The snapshot id is `run_id` (uuid). A new `run_id` per run.
2. Request PNGs from the renderer (§3) for every Plane-data and external widget. Store each PNG and each table CSV in object storage at `dashboards/digests/{digest_id}/{run_id}/`. CSV content comes from `services/dashboard/csv.py`: one row per work item behind the chart, columns `id, title, state, assignee, due_date` (FR-014). Table widgets: CSV attachment, up to 50 rows as displayed in the table widget; the chart-level CSV follows FR-014.
3. For each active recipient (not unsubscribed, not bounced), render the email (§4) with that recipient's own unsubscribe token (FR-028, FR-030) and send it. One email per recipient.
4. Record activity: `digest_sent`, `trigger`, `recipient_count` (the number of emails attempted, not addresses) (FR-032).
5. Update `last_run_at` and `last_run_status = sent` (or `failed` if the renderer failed and no email was sent). If the renderer fails for one widget, the email is still sent with a text notice for that widget; if all renders fail, the run fails and is retried once after 2 minutes.

Limits:
- Manual `send-now` is rate limited to one per 5 minutes per digest (FR-029). Enforced before queueing, under a cache lock.
- Send time target: within 2 minutes of `scheduled_for` for 95% of recipients (SC-004). Task time budget is 90 seconds for snapshot plus renders; emails are sent in a second batch task if recipient count is high.

---

## 3. Digest renderer

**Service**: `apps/digest-renderer` (Python, Playwright with Chromium, managed by `uv`). Runs as its own container. It is not reachable from the browser.

**Endpoint**: `POST /render/widgets` (internal network only, bearer token `DASHBOARD_RENDERER_TOKEN`).

Request:
```json
{
  "render_token": "<short-lived signed token for the snapshot>",
  "dashboard_public_base": "http://space:3002",
  "widgets": [{"id": "<uuid>", "width_px": 960, "height_px": 540}],
  "theme": "light",
  "timeout_seconds": 60
}
```

Behaviour:
- Opens `{dashboard_public_base}/public/dashboards/{render_token}?theme=light&render=1` in headless Chromium and waits for all widgets to report ready (a `data-widget-ready="true"` attribute per widget).
- Captures one PNG per widget by element screenshot, at device scale factor 2.
- Returns `200` with `{"widgets": [{"id", "png_base64", "status": "ok" | "failed", "error"?}]}`.
- Memory and time limits: per-request timeout 60 s; browser recycled after 50 renders; max 4 concurrent pages.

Security:
- `render_token` is signed with `django.core.signing` (salt `plane.dashboard.render`) and carries `{dashboard_id, epoch, run_id}` with a 10-minute lifetime. It is accepted only by the public data route, and only for the same epoch (see public-and-embed.md §1). It is not a user session.
- The renderer rejects URLs that are not the configured space origin.
- No request body is logged. Only ids, durations and status codes are logged.

Failure modes:
- Renderer down: digest run `failed` (retried once). Email is not sent with partial PNGs without a notice.
- Single widget fails: that widget shows a text notice in the email; the rest is sent.

---

## 4. Digest email

**Template**: `apps/api/templates/emails/dashboards/digest.html` and `.txt`, following existing email templates. Light theme (FR-027).

**Headers**:
- `From`: `"{digest_sender_name}" <{DEFAULT_FROM_EMAIL}>` (FR-031).
- `Subject`: digest subject (default `{dashboard name} – {send date in owner's time zone}`).
- `List-Unsubscribe`: `<{origin}/public/dashboards/unsubscribe/{token}>` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click` (FR-030). The POST form in §5 of public-and-embed.md must accept this.

**Body**:
- Dashboard name, send time in the owner's time zone, and a "View dashboard" link only for recipients who can log in. External recipients get no login link.
- For each widget: title, the number (or the table row count, plus a note "see CSV"), and the PNG inline via `cid:` (FR-027). If the PNG failed, a text notice.
- Footer: unsubscribe link for this recipient (FR-030) with the sentence "You are receiving this digest from {workspace name}."
- No email addresses of other recipients. No recipient list.

**Attachments**: one CSV per table widget (FR-027). CSVs for Plane-data widgets are attached only to the digest, never to public pages (research, Assumptions "CSV on public surfaces").
- The digest CSV includes work-item titles. This is deliberate (spec Assumptions, "digests carry owner's data to outsiders"). It is the main privacy risk and needs review before beta (research §4, item 2).

**Size**: if the total of inline images and attachments exceeds 10 MB, PNGs are replaced with links to a signed object-storage URL valid for 7 days, and CSVs are linked the same way (research §3, decided without clarification).

---

## 5. External metric fetch

**Tasks**:
- `plane.bgtasks.dashboard_metric_task.dispatch_due_metric_fetches` — every minute; selects external widgets with `next_fetch_at <= now()` using `FOR UPDATE SKIP LOCKED`, sets `next_fetch_at = now + refresh_minutes`, queues `fetch_metric_widget(widget_id)`.
- `plane.bgtasks.dashboard_metric_task.fetch_metric_widget(widget_id)`.

`fetch_metric_widget`:
1. Load the widget's `url`, decrypt `header_value_ciphertext` (research R6). If decryption fails: status `error`, message `header_unreadable`, ask editors to re-enter the header.
2. Validate the URL against the workspace's `internal_sources` (FR-019, FR-020), then fetch with `pinned_fetch_following_redirects`:
   - Method GET, timeout 10 s (FR-021), body cap 1 MB via `read_capped_body` (FR-021).
   - Header: `header_name: header_value` if set. Never logged.
   - Redirects: follow up to 5; each hop re-validated with the same rules (FR-018). Refusal reason is recorded (edge case: redirect to localhost or unlisted private address).
3. Extract the number with `json_path` (dotted path with `[index]`). Accepts int or float; rejects booleans and strings (edge case).
4. On success: store `ok` sample; set `last_good_value`, `last_good_at`; clear `last_error`.
5. On failure: store `error` sample with `status_code` and a 4 KB `response_excerpt`; set `last_error`; keep `last_good_value` (FR-022).

**Error codes** (surfaced in test connection and in `last_error.message`):
`scheme_not_allowed`, `localhost`, `internal_address`, `redirect_refused`, `timeout`, `too_large`, `too_many_redirects`, `not_a_number`, `path_not_found`, `http_error`, `header_unreadable`, `network_error`.

**Test connection**: uses the same function with `persist=False` and returns the excerpt and HTTP status to the editor (FR-017). It makes one request only.

---

## 6. Retention and cleanup

| Job | Schedule | Action |
|-----|----------|--------|
| `prune_metric_samples` | daily 04:00 UTC | delete `dashboard_metric_samples` older than 7 days (FR-023) |
| `delete_digest_artifacts` | daily 04:30 UTC | delete S3 objects under `dashboards/digests/` older than 30 days |
| `precompute_owner_views` | every 5 minutes | fill owner-view cache for active dashboards (research R3) |

---

## 7. Observability

- Structured JSON logs (existing `JsonFormatter`) with `dashboard_id`, `digest_id`, `widget_id`, `run_id`, `trigger`, and durations. No addresses, tokens, header names or values, or work-item titles in logs.
- Metrics: digest runs (sent, failed, skipped), delivery lag (`now - scheduled_for` at send), renderer duration per widget, metric fetch outcomes by error code. Exposed through the existing OpenTelemetry setup.
