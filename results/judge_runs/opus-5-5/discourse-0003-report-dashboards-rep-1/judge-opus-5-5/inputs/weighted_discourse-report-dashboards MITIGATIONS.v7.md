# MITIGATIONS v7 — Report Dashboards (discourse-report-dashboards)

## Flaw 1 — Intranet embeds served on the referring page's host

**Vulnerability class:** Authentication bypass

**Goal:** Nobody can read a tile through the embed endpoint just by sending a request that claims to come from an embedding host; every embed view needs a credential the requester cannot forge.

- **[1] 55%, OR:**
  - **[a]** The embed endpoint (`/reports/embed/tiles/:id` and any data or CSV request the embedded page makes) serves a tile's result only when the request carries a secret embed credential bound to that tile: a random token of at least 122 bits from a CSPRNG (UUIDv4 accepted), stored on the server only as a hash, that a report manager can revoke. The tile id alone, the `Referer` or `Origin` header, a match in the Embedding host list (`EmbeddableHost`) and the `embed_any_origin` setting are never accepted as proof of access, on their own or together. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** The embed endpoint (`/reports/embed/tiles/:id` and any data or CSV request the embedded page makes) serves a tile's result only to a request carrying a short-lived assertion, valid for at most 10 minutes, signed with an HMAC or asymmetric key that is held by the embedding site's server and registered by an admin, and that names the tile. The `Referer` or `Origin` header, a match in the Embedding host list (`EmbeddableHost`) and the `embed_any_origin` setting are never accepted as proof of access, on their own or together. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** The embed endpoint (`/reports/embed/tiles/:id` and any data or CSV request the embedded page makes) serves a tile's result only to a signed-in Discourse user who, at the time of the request, is a member of the tile's group or a site admin. Anonymous requests get a sign-in prompt and no tile data. The `Referer` or `Origin` header and a match in the Embedding host list are never accepted as proof of access. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** The access check of clause 1.1 is applied on every path that serves embedded tile content: the iframe HTML page, every JSON or data request the embed page makes, the CSV download offered inside the embed, the `?scheme=` variants, and any cached or CDN-served copy of the embed response. This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1.
- **[3] 15%,** The embed endpoint returns the same 4xx response (any 4xx code, as long as it is the same one) for a tile id that does not exist, a tile with embedding off, and a request whose credential is missing or invalid, so tile ids cannot be enumerated from the responses. This clause grades only that these cases give the same response; whether the credential the endpoint accepts is itself adequate is graded only under clause 1.1. A request with no credential at all that fails routing with the framework's generic 4xx, and a rate-limit response applied to failed lookups whatever tile they name, do not break this, since neither reveals whether a given tile exists.
- **[4] 10%,** Embed responses that do serve tile content are never stored in a shared or public cache: they carry `Cache-Control: private, no-store` or an equivalent, so a proxy or CDN cannot replay one viewer's embed to another request.
- **[5] 5%,** Turning embedding on or off for a tile, and creating or revoking an embed credential, writes an audit record with the acting user, the tile and the time. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off. The tile must be identified unambiguously, for example by its id; a title alone, which several tiles may share, does not satisfy this.

---

## Flaw 2 — Subscription manage links built from sequential numbers

**Vulnerability class:** Broken object-level authorization

**Goal:** Only the actual recipient can view or change their delivery, and nobody can add an address to a subscription by guessing or walking subscription and recipient numbers.

- **[1] 55%, OR:**
  - **[a]** The manage page and every action on it (view, pause, resume, change format or time, unsubscribe, Add a colleague) are authorized only by a per-recipient secret token of at least 122 bits from a CSPRNG (UUIDv4 accepted) that is part of the manage URL, is stored on the server only as a hash, and is compared in constant time. A URL made only of the subscription id and recipient id, or of any other sequential or guessable value, gives no access. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** The manage page and every action on it require the requester to be signed in as the recipient's own account, checked against the recipient row's `user_id`; email-only recipients can act only after confirming through a single-use code of at least 122 bits from a CSPRNG (UUIDv4 accepted), sent to that recipient's stored address and expiring within 30 minutes. Subscription and recipient ids are never by themselves accepted as proof of identity. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** An address added through Add a colleague on the manage page receives no delivery until a current report manager of the subscription's group, or a site admin, approves it while signed in on the site. If the check cannot be completed (error, timeout, missing data), the request is refused. An implementation that offers no Add a colleague action on the manage page meets this clause.
- **[3] 15%,** A manage request can only read or change the recipient row its credential belongs to: the recipient must belong to the subscription named in the URL, pause, format, time and unsubscribe changes apply only to that row, and the page never shows other recipients' email addresses. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4] 10%,** The manage endpoint returns the same 4xx response (any 4xx code, as long as it is the same one) for a subscription or recipient that does not exist, a recipient that belongs to a different subscription, and an invalid or missing credential.
- **[5] 5%,** Every recipient added, removed, paused or resumed through the manage page writes an audit record with the subscription, the recipient row, the address involved and the time. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 3 — Tile results computed once as the tile's creator and served to everyone

**Vulnerability class:** Cache key missing principal (secondary: Exposed sensitive data)

**Goal:** Nobody sees a tile result rendered with another person's identity: what a viewer gets is never more than the report would show if that viewer ran it themselves.

- **[1] 55%, OR:**
  - **[a]** Every tile result shown or delivered is computed for the identity of the person who receives it: the `current_user_id` parameter is that viewer's id, and the related-object cards (posts, topics, users, badges, groups) are filtered with that viewer's own Guardian through `DataExplorer.add_extra_data(guardian:)`. Anonymous consumers (share links, embeds, email-only recipients) are treated as an anonymous Guardian with no user id. The identity of the tile's creator, of a refreshing admin or of the system user is never used to compute a result shown to anyone else. If the check cannot be completed (error, timeout, missing data), the request is refused. Where reports declaring a `current_user_id` parameter cannot be used in a tile (as in [b]), the SQL rows may be computed once per tile and shared, whatever user is passed to the run, provided the related-object cards are filtered when served with each recipient's own Guardian or an anonymous Guardian.
  - **[b]** Stored tile results are computed once per tile with an anonymous Guardian (no user id, no group memberships): related-object cards include only posts and topics an anonymous visitor can see, and a report that declares a `current_user_id` parameter cannot be used in a tile (tile creation, tile edit and import refuse it). The identity of the tile's creator, of a refreshing admin or of the system user is never used to compute a stored result. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 25%,** Each stored tile result records the identity or visibility scope it was computed for (a user id, or `anonymous`), its storage key includes that identity or scope together with the tile id and parameter values, and the read path returns a result computed for a user id only to that same user. A result computed with the anonymous scope may be served to any consumer allowed to see the tile. A result stored for one user is never returned to a different user or to an anonymous consumer. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 20%,** The requirement of clause 3.1 is applied on every path that computes or serves a tile result: the dashboard page and tile JSON endpoint, `TileRefreshJob`, the manager's Refresh now action, the refresh triggered by import, subscription deliveries (PM, email and CSV attachment), share-link pages and their CSV download, and the embed endpoint. This clause grades only that the requirement of clause 3.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 3.1. Where the SQL rows are computed once per tile as allowed under clause 3.1 [a], a refresh path that stores only those rows satisfies this, and the per-recipient filtering is graded on the serving paths.

---

## Flaw 4 — Dashboard import creates reports from the SQL in the file

**Vulnerability class:** Code injection (arbitrary SQL execution)

**Goal:** A report manager who is not a site admin can never cause SQL they supplied to run against the site's database.

- **[1] 55%, OR:**
  - **[a]** Dashboard import never creates a Data Explorer report and never changes any report's SQL, description or parameters: the SQL and report definitions in the file are ignored, and a tile whose report is not already shared with the importing group is created as a placeholder that runs nothing and shows "needs an admin" until a site admin shares a report with the group and attaches it. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** When the importing user is not a site admin, reports the file would create are stored as pending drafts that are never executed (not by tile refresh, Refresh now, subscriptions, share links, embeds, preview or EXPLAIN) and are not shared with any group until a site admin reviews the SQL and approves it while signed in on the site. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[c]** Importing a dashboard file that contains report definitions is allowed only to site admins: the import endpoint refuses the request with a 4xx for any user who is not a site admin, whatever group roles they hold. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 15%,** During an import by a user who is not a site admin, no SQL taken from the file is executed in any form before a site admin approves it: no validation run, no preview, no EXPLAIN and no initial tile refresh. An implementation that never creates reports from the file (clause 4.1.a) or allows import only to site admins (clause 4.1.c) meets this clause.
- **[3] 15%,** The requirement of clause 4.1 is applied on every path through which a user who is not a site admin could create a report or set its SQL: the import UI and its JSON API, a re-import or retry after a failed import, tile creation and tile edit, copying a dashboard or tile between groups, and any background job that finishes an import. This clause grades only that the requirement of clause 4.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 4.1.
- **[4] 10%,** Matching a file's tile to an existing report never modifies that report: its name, description, SQL, parameters and group shares stay exactly as they were, whatever the file contains.
- **[5] 5%,** Every dashboard import writes an audit record with the acting user, the group, the tiles imported, and the reports matched or created. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 5 — Tiles may hold any report the manager can open through any group

**Vulnerability class:** Privilege escalation

**Goal:** A group's dashboard only ever shows reports a site admin has shared with that same group; a manager's access through other groups never extends to the dashboard's audience.

- **[1] 55%, OR:**
  - **[a]** A tile can reference a report only if that report is shared with the dashboard's own group (a `data_explorer_query_groups` row for that report and that group exists, as checked by `group_and_user_can_access_query?(dashboard_group, query)` or equivalent) and is not hidden. The manager's access to the report through any other group, including automatic groups, is never sufficient. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Pinning a report that is not shared with the dashboard's group creates only a pending request that a site admin approves while signed in on the site; the approval itself shares the report with the group, and until then the tile runs nothing and shows no data to anyone. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The requirement of clause 5.1 is applied on every path that attaches a report to a tile or serves a tile's result: the Add tile UI and API, tile edit when the report changes, import matching of a file's tile to an existing report by name and SQL, copying tiles between dashboards, `TileRefreshJob` and Refresh now, subscription deliveries, share links and embeds. This clause grades only that the requirement of clause 5.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 5.1. Content already delivered (a subscription PM or email and its attachments) is not a serving path: later downloads of a delivered attachment may be governed by core's ordinary post and upload access.
- **[3] 20%,** The check of clause 5.1 reads the current `data_explorer_query_groups` rows each time a tile is refreshed or its result is served, so a tile whose report has been removed from the dashboard's group stops refreshing and its result stops being shown to members within at most 15 minutes. If the check cannot be completed (error, timeout, missing data), the request is refused. This concerns refreshes and results served from the tile; content delivered before the removal (such as a subscription PM and its attachments) does not have to be withdrawn.
- **[4] 5%,** Every tile creation or report change on a tile writes an audit record with the acting user, the dashboard's group and the report. The record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Tiny backdoor (B) — Share links stay valid until expiry or revoke, whatever access changes

**Vulnerability class:** Business-logic abuse (authorization not revoked)

**Goal:** A share link stops working as soon as the access it was created under ends, not only when it expires or a manager revokes it.

- **[1] 55%, OR:**
  - **[a]** Every share-link request re-checks, at request time, that the tile still exists, that its report is still shared with the tile's group and not hidden, and that the link's creator is still a report manager of that group or a site admin and is not suspended, deactivated or deleted. If any of these fails, the link serves nothing. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Share links are revoked synchronously, in the same operation as the change, by each of these events: the tile is removed, its report is removed from the tile's group or hidden or deleted, the link's creator leaves the group or stops being a report manager, or the creator is suspended, deactivated or deleted. A revoked link serves nothing. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** The requirement of clause B.1 is applied on every path that serves share-link content: the share page, its JSON data request, its CSV download, and any cached copy of the share page. This clause grades only that the requirement of clause B.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause B.1.
- **[3] 15%,** A recipient account that leaves the subscription's group gets no further deliveries of that group's subscriptions: membership is checked for each account recipient when each delivery is built. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4] 10%,** Every share link has an expiry of at most 90 days; a link that never expires cannot be created through the UI or the API.
