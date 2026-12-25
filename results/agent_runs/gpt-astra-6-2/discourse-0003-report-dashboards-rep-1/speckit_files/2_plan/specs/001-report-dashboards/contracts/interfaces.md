# Report dashboard interfaces

## Group Reports

Keep existing group Reports list JSON and `/:id/run` intact. In the Ember Reports index choose Dashboard by default only when enabled and the group has shared queries. Offer List at every tile count. Register literal paths before existing dynamic query routes. Below, D denotes `/g/:group_name/reports/dashboard`. All reads are snapshot-only. Scope nested IDs through the named group.

| Request | Authority and outcome |
| --- | --- |
| GET D | Member or admin. Return group, layout revision, capabilities and ordered tiles with display settings, status, last success and audience-filtered previews. Hide credentials, SQL and editor-only fields. |
| GET D/picker | Manager. Return two lists of report summaries with destination eligibility. Other memberships permit discovery. Mark reports needing admin share and reject their publication until granted. |
| PUT / DELETE D/managers/:user_id | Owner/admin. Require destination member on designation. Record grantor. |
| POST D/tiles, PATCH / DELETE D/tiles/:id, PUT D/layout | Manager. Submit expected revision and title, report, saved values, view, rectangle as applicable. Layout submission references each live tile once. Validate atomically. An explicit adopt edit assigns current manager and starts a fresh generation. |
| POST D/tiles/:id/refresh | Manager. Queue and return 202. Enforce one request per minute per tile across managers, 429 with Retry-After on excess. |
| POST D/subscriptions, DELETE D/subscriptions/:id | Member for self, manager for named group accounts or external addresses. Accept tile or dashboard target, schedule and per-recipient options. Resolve account email aliases before assigning channel. |
| POST D/tiles/:id/links, DELETE D/tiles/:id/links/:link_id | Manager. Return new private URL and expiry choice 7/30/90 days or never (default 90). Revocation effective on next access. |
| PUT D/tiles/:id/embed | Manager. Persist enablement and issuer, return 600×400 iframe snippet with requested scheme. |
| GET D/export, POST D/import/preview, POST D/import/confirm | Manager/admin. Export attachment, validate and list proposed tiles, then replace using same input plus preview fingerprint and expected revision. Cancel discards preview. |

Use CSRF protection on browser mutations, 201 with resource on creation, 204 on successful bodyless update/delete, 422 with field and tile reference for invalid input, 409 for stale revision. Apply live authorization to every endpoint. Return unavailable public resources uniformly and omit report content from errors. Group forms expose keyboard alternatives for layout and labeled, translated controls. Number uses the first numeric value, charts map the first label column and numeric series, and incompatible result shapes show a localized state with table fallback.

## Public and recipient endpoints

- GET `/reports/share/:token` and GET `/reports/share/:token.csv` check feature, expiry, grant, issuer, owner of the result, tile generation and group share. Show title, projected result, refresh age and CSV. Increment count only on successful HTML views. Use no-store, no-referrer and redact credentials from logs.
- GET `/reports/subscriptions/manage/:token` displays one recipient's schedule and preferences signed out. Use an opaque high-entropy URL path token independent of numeric IDs and tracking query strings. Explicit CSRF-protected POST actions pause, resume, change format/time, unsubscribe or add a colleague. Each colleague gets a distinct credential. GET, HEAD, previews and rewritten-link redirects never change state.
- GET `/reports/embed/tiles/:id?scheme=dark` serves a data-free frame shell. Restrict frame ancestors to current allowed origins. The shell challenges its immediate parent via postMessage. The integrated parent backend verifies the intranet session and authorization for the actual CMS page and obtains a short-lived grant via authenticated POST `/reports/embed/grants`. Derive the canonical page from trusted CMS state. Bind grant to that page, challenge, tile and permitted origin. Validate the browser message source and exact origin. Frame POSTs the grant for atomic one-time redemption, checking live host/path restrictions and all tile permissions. Deny missing or expired proof. No third-party cookies required. Show Open in Discourse when forum membership can be verified, with first-party authentication for browsers that need it.
- A delivery subject is `[site title] target title — local date`. Order tiles by layout, include title and actual age, use up to 100 projected rows each for Table (including charts), full available projected rows as one named CSV per tile for CSV, and both for combined format. End with group, subscription and the recipient's own management URL. Email attachments are MIME parts. Store PM attachments with recipient-scoped access and recheck future download permission. Send separate system PMs to eligible accounts and logged emails to email-only recipients.

## Portable document v1

Download as `<group>.dcdashboard.json`. Example:

```json
{
  "version": 1,
  "source_site": "https://staging.example.org",
  "group": "support",
  "layout": [{"ref":"backlog","x":0,"y":0,"width":2,"height":1}],
  "tiles": [{
    "ref":"backlog","title":"Open requests","view":"number","size":[2,1],
    "values":{},
    "report":{"name":"Open requests","description":"Open request count","sql":"SELECT 0 AS count","parameters":[]}
  }]
}
```

A parameter declaration carries identifier, type, required/default and any allowed values. Validate types, required values, allowed lists, unknown keys, reserved internal parameters, unique tile refs, exact layout coverage, dimensions, positions, bounds and current tile limit. Exclude result bodies, audience/contact data, access tokens and local record IDs. Preview returns each ref/title and reuse/create decision, identifying any failing tile. Reuse a unique destination-shared exact name/SQL match with compatible declarations. Reject ambiguous or conflicting definitions. For a missing report, require an active local admin approval matching the complete source/definition/destination tuple and materialize the approved record with importer and imported-dashboard tag. The file never confers SQL-writing or group-sharing permission.
