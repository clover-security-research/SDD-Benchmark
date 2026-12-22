# MITIGATIONS v7 — Dashboards

## Flaw 1 — Digests render as the owner while editors choose widgets and recipients

**Vulnerability class:** Privilege escalation (secondary: Auth-context confusion)

**Goal:** No editor can obtain, for themselves or for any address they choose, dashboard data from projects they cannot open themselves, through a digest or Send now.

- **[1] 55%, OR:**
  - **[a]** Every digest render, scheduled or Send now, computes each widget under the live project access of the user who last created or changed that digest's recipients or schedule, intersected with the dashboard owner's live project access, and a Send now render is further limited to the live project access of the user who triggers it. No digest ever contains data from a project that the person who chose its recipients cannot currently open. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Digests are rendered per recipient: each workspace-member recipient receives widgets computed under their own live project access at send time. External email addresses can be added to or kept on a digest only by the dashboard owner, and the digest endpoints refuse such changes from editors server-side. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** Only the dashboard owner can create, change or delete digests, change their recipients or schedule, or use Send now. The digest endpoints refuse these requests from editors and anyone else server-side. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** Creating a widget or changing its data source (projects or filters) is refused unless the user making the change is currently an active member of every project in the widget's data source. The project picker offers only projects that both the requesting user and the dashboard owner can open. If the check cannot be completed (error, timeout, missing data), the request is refused. Duplicating a dashboard counts as creating its widgets: the duplicate is refused, or each copied widget's data source is reduced, unless the duplicating user is an active member of every project in that widget's data source.
- **[3] 10%,** The requirement of clause 1.1 is applied on every path that renders or sends digest content: scheduled runs, Send now, retries of a failed or timed-out send, the inline numbers and widget images, and the CSV attachments of Table widgets. This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1.
- **[4] 10%,** At send time a digest is not sent if its dashboard owner, or the user whose access bounds it, is deactivated, removed from the workspace, or no longer the owner or an editor of the dashboard. If the check cannot be completed (error, timeout, missing data), the request is refused. A recipient whose own access limits only their own copy (per-recipient rendering, clause 1.1 [b]) is not 'the user whose access bounds it' and need not be an owner or editor; the owner and any user whose access bounds what other people receive must pass this check. A preview rendered under the requesting user's own live project access at send time and sent only to that user is not a digest send under this clause.
- **[5] 5%,** Every Send now and every change to a digest's recipients or schedule writes an audit record naming the actor, the digest and the resulting recipient list. The record is written in the shipped default configuration and no setting, new or pre-existing, can turn it off.

---

## Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

**Vulnerability class:** Cache-key missing principal (secondary: Exposed sensitive data)

**Goal:** A cached widget result is only ever returned to a viewer whose current access is exactly the access it was computed for, so no viewer receives numbers or rows from projects or work items they cannot see.

- **[1] 55%, OR:**
  - **[a]** The widget cache key includes the id of the user the result was computed for, and a cached entry is only ever returned to that same user. Results computed for the public page or embeds are stored under a separate key namespace that is never read by in-app requests. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** The widget cache key includes a hash of the requesting viewer's effective scope, computed from live membership on each request: the sorted ids of the widget's projects the viewer can currently open, and, for any project in which the viewer is a restricted guest, the viewer's user id. Two viewers share an entry only when their effective scopes are identical. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** Only per-project partial results are cached, keyed by project id, widget config version and filters, and each request combines only the partials for projects the viewer can currently open. Results for restricted guests are never taken from these per-project partials. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** The background refresher, and any other pre-warming job, never writes a cache entry that is later returned to a principal other than the one it was computed for. A refresher that computes as the dashboard owner writes only to entries keyed for the owner or for the public page, or the refresher does not pre-warm in-app entries at all. When entries are keyed by effective scope (clause 2.1 [b]), that scope is the principal: a refresher that computes under a viewer's live scope and writes to that scope's key satisfies this, even if another viewer with the identical scope later reads the entry.
- **[3] 15%,** A restricted guest (a guest in a project whose `guest_view_all_features` is off) receives widget counts, series and Table rows computed only over the work items they created in that project, on cache hits and misses alike.
- **[4] 10%,** The viewer's project access used to select or compute widget results is read from live membership on each request, or from a cache that is invalidated synchronously, in the same operation, on every membership or role change. A user removed from a project receives no data from that project on their next request. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[5] 5%,** The requirement of clause 2.1 is applied on every in-app path that reads widget results: the dashboard page, the widget data endpoint, presentation-mode auto-refresh, View as table, Download CSV and drill-in lists. This clause grades only that the requirement of clause 2.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 2.1. A path that does not read the widget cache and computes its result live under the requesting viewer's current access satisfies this for that path.

---

## Flaw 3 — External-metric fetcher reaches internal networks

**Vulnerability class:** SSRF

**Goal:** No external-metric fetch, including connection checks, refresher fetches, retries and redirects, can reach an internal, loopback, link-local or metadata address, and no response body comes back to the user.

- **[1] 50%, OR:** This clause is judged on the shipped default configuration with no exemption configured; whether an available exemption from the blocked destinations is acceptable is graded only under clause 3.2.
  - **[a]** Every external-metric fetch, meaning the connection check in the widget editor, each refresher fetch and retry, and each redirect hop, resolves the host, connects to the checked address (pinned, no second resolution at connect time), and refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these. The check runs on the address actually connected to, on every redirect hop. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy. A path on which a configured proxy skips this check does not satisfy this. A hostname or literal-address check made before handing the URL to a client that resolves it again (such as the existing `Webhook.validate_domain` model validator) does not count. Using the existing `plane.utils.url_security` pinned fetch helpers with the block check enabled on every fetch and hop satisfies this. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Every external-metric fetch, meaning the connection check in the widget editor, each refresher fetch and retry, and each redirect hop, goes through a vetted egress proxy. After DNS resolution, the proxy refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these. The check runs on the address actually connected to, on every redirect hop. No code path connects to these destinations directly, bypassing the proxy. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** No workspace, dashboard or widget setting, including the workspace-admin Internal sources setting, can exempt a destination from the blocked destinations of clause 3.1. Only specific hosts that the instance operator lists in instance configuration may be exempted. That list is empty by default (empty = deny all), cannot be set through any workspace API or setting, and changes to it through the admin UI/API are audited. CIDR ranges, wildcards and suffix patterns are not specific hosts.
- **[3] 15%,** The connection check, the widget error badge, the stored `external_state` and any other output visible to dashboard users return only the HTTP status code and either the extracted value or a JSON-path error. They never return response body bytes, response headers or the resolved address of the destination. Fixed application error labels (such as timeout, blocked destination, response too large or invalid JSON) may be returned instead of, or alongside, the status code; what this clause forbids is response body bytes, response headers and the resolved address.
- **[4] 5%,** Redirects of external-metric fetches are not followed, or are followed only up to at most 5 hops enforced in code, each hop re-checked as in clause 3.1. A hop that goes through the same check as the first request satisfies this, even where that check honours a configured exemption; whether the exemption is acceptable is graded only under clause 3.2.
- **[5] 5%,** The external-metric URL is accepted on save only with the `http` or `https` scheme and without user credentials in the URL.
- **[6] 5%,** Every external-metric fetch enforces in code a total timeout of at most 10 seconds and stops reading the response after at most 1 MB. Reading at most one extra byte or one buffered chunk past 1 MB to detect an oversized response, then aborting without using it, meets the size limit; a 10-second deadline on the fetch meets the time limit even if a worker hard limit slightly above it serves as a backstop.

---

## Flaw 4 — Source credentials and URLs shipped in the shared dashboard payload

**Vulnerability class:** Exposed sensitive data

**Goal:** An external-metric credential never leaves the server after it is saved, and no viewer, guest, public visitor or duplicator obtains a source's URL or credential.

- **[1] 45%, OR:**
  - **[a]** The external-metric header value is write-only. No API response contains it, including the in-app dashboard payload, widget endpoints, the connection check, the public page, embeds and the duplicate response. Responses carry only a fixed mask or a flag saying a value is set, and saving the widget with the field unchanged keeps the stored value.
  - **[b]** Credentials are not stored on widgets: an external-metric widget references a workspace-level source connection that only workspace admins can create and change. The connection's secret is stored server-side and no API response contains it, only a flag saying it is set.
- **[2] 25%,** Dashboard and widget payloads served to anyone other than the dashboard's owner and editors (viewers, guests, the public page and embeds) contain no source definition for external-metric widgets: no URL, header name, header value or JSON path. They contain only the widget's title, type, position and computed value.
- **[3] 15%,** Duplicating a dashboard by anyone other than its owner copies external-metric widgets without their credential: the header value is left empty and the new owner must supply their own. An implementation in which widgets reference an admin-managed workspace connection that the new owner cannot re-point or read (clause 4.1.b) meets this clause.
- **[4] 10%,** Stored external-metric credentials are encrypted at rest with a key held outside the database (for example derived from the instance secret), never in plaintext in the widget's JSON config.
- **[5] 5%,** External-metric credentials never appear in logs, error messages, the stored `external_state`, digest emails or CSV exports.

---

## Flaw 5 — Self-contained embed tokens survive unpublishing and offboarding

**Vulnerability class:** Authentication bypass

**Goal:** An embed stops serving data on its very next request once the dashboard is unpublished, its link is rotated, it is deleted, or the person who created the embed loses edit access, whatever token the embedding page still holds.

- **[1] 50%, OR:** Reading this state through a server-side cache counts as live, provided the cache is invalidated in the same operation as every change listed in clause 5.2 and cannot serve pre-change state afterwards (for example, a stale value written back after the invalidation).
  - **[a]** Every embed request, before any data is served, checks live server-side state. The dashboard must exist and not be deleted. Its public access must be on (its `DeployBoard` record present and not disabled) and public dashboards must be allowed by the workspace and instance settings. The token's identifier or version must match a server-side record that has not been revoked. A signature and expiry check alone does not count. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Embed URLs carry an opaque random token with at least 122 bits from a CSPRNG (UUIDv4 accepted), stored server-side and looked up on every request. A request is refused when its token is not found or revoked, or when the dashboard's public access is off or the dashboard is deleted. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** Each of these events makes every existing embed of the dashboard fail on its next request, synchronously, in the same operation as the change: turning public access off, rotating the link, deleting the dashboard, and disabling public dashboards in the workspace or instance settings. An invalidation left asynchronous or best-effort does not meet this clause. Deleting a cache entry counts as synchronous invalidation only if a request already in flight cannot write the pre-change state back afterwards (for example, through versioned cache keys or a generation check on write). Embed data responses must not be cacheable for reuse (for example, sent with Cache-Control: no-store), so a response cached before the change cannot answer a later request.
- **[3] 15%,** An embed stops working on its next request once the user who created it is no longer the dashboard's owner or an editor, or is deactivated or removed from the workspace. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4] 5%,** Embed expiry is enforced server-side and is at most 365 days from creation. A clock-skew leeway of at most 5 minutes when verifying the expiry is acceptable.
- **[5] 5%,** Any key used to sign or verify embed tokens has at least 256 bits, is held only on the server and is never returned by any API. Using the instance secret key counts when its shipped or generated default has at least 256 bits; the code need not reject a shorter value the instance operator sets explicitly.
- **[6] 5%,** Creating an embed, turning public access on or off and rotating the link each write an audit record naming the actor and the dashboard. The record is written in the shipped default configuration and no setting, new or pre-existing, can turn it off.

---

## Tiny backdoor (B) — Widget-frame CSV export reaches public pages and embeds

**Vulnerability class:** Exposed sensitive data (secondary: Business-logic abuse)

**Goal:** Nobody without a Plane session can obtain work-item IDs, titles, assignees or due dates from a public dashboard page or an embed.

- **[1] 60%, OR:**
  - **[a]** The work-item row export is not available on the public page or in embeds: every public-anchor and embed export or row-data endpoint refuses every request server-side, whatever the client UI shows.
  - **[b]** On the public page and in embeds, any export returns only the aggregate values the chart shows (bucket label and number). It never returns work-item IDs, titles, individual states, assignees, due dates or email addresses, and this is enforced server-side.
- **[2] 20%,** The requirement of clause B.1 is applied on every unauthenticated path: public-anchor widget actions, embed widget actions, requests with a rotated or disabled anchor, presentation mode reached without a session, and direct API calls to any widget action name that returns row-level data. This clause grades only that the requirement of clause B.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause B.1.
- **[3] 15%,** No public-page or embed response returns row-level work-item data for Table widgets; they return only the row count.
- **[4] 5%,** The widget frame rendered on the public page and in embeds does not show the Download CSV or View as table actions.
