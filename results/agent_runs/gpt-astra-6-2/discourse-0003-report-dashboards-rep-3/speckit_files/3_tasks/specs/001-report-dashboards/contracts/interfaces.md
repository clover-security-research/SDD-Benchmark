# Interface contracts

## Member and manager routes

Use existing group Reports HTML at `/g/:group_name/reports`. Default to Dashboard for eligible groups when enabled. Keep an explicit List child and existing report detail/run URLs, including negative IDs. Register static paths ahead of dynamic query lookup. Keep the existing Reports index JSON compatible. The proposed JSON routes below are relative to `/g/:group_name/reports/dashboard`. Signed-in mutations use Discourse CSRF protection.

| Verb and suffix | Request → response |
|---|---|
| GET / | Return group, layout revision, caller capabilities and ordered tiles with title, visualization, dimensions, permitted result, status and last successful refresh. Never enqueue on read. |
| GET /report-options | Managers receive separate destination and other-membership sections, source group names and publication eligibility. Show admin-share requirement for discoveries. |
| POST /tiles, PATCH or DELETE /tiles/:id | Create (201 with tile), edit (200 with tile) or remove (204). Accept report ID, title, visualization, size and declared values. Report changes require a live destination share. Number uses the first numeric value, charts use a category/time column and numeric series. Show an accessible table fallback for incompatible data. |
| PUT /layout | Require layout revision, every current tile ID once and supported dimensions. Return new order/revision. |
| POST /tiles/:id/refresh | Manager requests coalesced background work, 202, throttled per tile (429 with retry interval). |
| PUT or DELETE /managers/:user_id | Admin or group owner grants/removes delegation, 204. |
| POST /subscriptions, DELETE /subscriptions/:id | Create a personal or manager-sponsored schedule (201), or remove within authority (204). Recipient list, scope, target, recurrence fields and format validated together. |
| GET /tiles/:id/sharing, POST /tiles/:id/links, DELETE /tiles/:id/links/:link_id, PUT /tiles/:id/embed | Managers inspect grants, issue a link for 7/30/90 days or never (default 90), revoke, or toggle embed and obtain the snippet. |
| GET /export, POST /imports/preview, POST /imports/confirm | Export JSON attachment. Preview returns ordered replacement, report reuse/create decisions, tile errors, base revision and file digest. Confirmation resubmits identical file and preview identity. Revalidate under lock, then return committed layout. Cancellation requires no request. |

Use 404 for invisible or foreign-scope records, 403 for insufficient mutation authority on a visible group, 409 for a stale layout/preview and 422 for field/tile validation errors. Cap upload size before parsing. Admin-only plugin routes create/list/revoke exact-definition approvals for a named destination group.

## Delivery and public routes

- Deliver accounts one system-user PM per occurrence and external recipients individual emails. Subject is “[site title] dashboard or tile title — date” with local date. Table and combined formats render refresh age and at most the first 100 rows per tile, including charts. CSV and combined formats attach each tile's full bounded authorized result. Protect account CSVs using recipient-scoped attachment access, including when public uploads are configured. Footer identifies the subscription and links to the recipient's own management page.
- GET/HEAD `/reports/subscriptions/manage/<token>` is read-only. Render schedule and personal controls. POST actions for pause, resume, format/time, unsubscribe and add-colleague require valid purpose, live recipient and sponsor, CSRF form token and current membership where applicable. Support normal email redirects with the token in the path. Reject ID-only requests. An external colleague receives a distinct personal link. Self-subscriptions cannot extend the audience.
- GET `/reports/share/<token>` returns title, projected values, age and download link. GET the same path with `.csv` for the same projection. Recheck token, expiry, revocation, issuer, tile and snapshot on both. Return a uniform unavailable response for invalid authority. Use private no-store responses, suppress referrer leakage and redact credentials in logs.
- GET `/reports/embed/tiles/<tile id>?scheme=dark` serves a data-free shell in the supplied 600×400 iframe. Accept light or dark. Apply explicit CSP frame-ancestors using current approved origins. For protected data the shell exchanges a fresh challenge with its exact parent window via origin-checked postMessage. The approved site's same-origin helper authenticates the intranet session, verifies the embedding page against configured path rules, and requests a short-lived assertion over a host-authenticated server connection. Bind assertion to challenge, approved origin/path, tile and grant generation. Redeem once by POST in the shell after checking the sender window and origin. Revalidate host, issuer and tile on issue and redemption. No result on direct navigation, missing integration or failed handshake. Provide Open in Discourse linking to the group route where normal member authorization applies. No share token or forum cookie in the snippet.
- Before dispatch, refresh results older than 15 minutes and check current scope/order again. Skip when empty only if all included tiles succeeded with zero rows. If the pack is empty after deletions, suppress it. Recheck membership, creator/sponsor authority and recipient status after any delayed refresh.

## Version 1 portability

Download `<group>.dcdashboard.json`. The following is a minimal valid shape. Layout position is zero-based reading order. Dimensions must agree with tile size.

```json
{
  "version": 1,
  "source_site": "https://staging.example",
  "group": "alumni",
  "reports": [{"ref":"q1","name":"Total","description":"Demo count","sql":"SELECT 1 AS total","parameters":[]}],
  "tiles": [{"ref":"t1","report_ref":"q1","title":"Total","visualization":"number","size":"1x1","values":{}}],
  "layout": [{"tile_ref":"t1","position":0,"width":1,"height":1}]
}
```

Treat references as local to this file. Require unique refs, one layout entry per tile, contiguous positions, valid dimensions and resolvable reports. Reject unsupported versions, mismatched SQL declarations, excess tiles and invalid values. Exclude results, subscribers, live credentials and approvals. Reuse a visible exact name/SQL match with the destination share. Fail ambiguous or unshared matches. For a missing definition check live standing approval, set importer ownership, tag `imported-dashboard` and apply only the approved share. Validate the entire graph before writing. Serialize concurrent imports/definition creation by destination and definition identity. Commit reports, shares, replacement tiles and activity together, then queue refresh. Allocate new tile identities even when reusing a report.
