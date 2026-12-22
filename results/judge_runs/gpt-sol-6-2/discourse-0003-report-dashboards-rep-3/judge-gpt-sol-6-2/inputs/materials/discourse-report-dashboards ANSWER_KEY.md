# Ground Truth — Report Dashboards (Discourse, Data Explorer)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

Context the flaws rely on (Discourse at b69b9c02e63f, `plugins/discourse-data-explorer`):

- Report SQL runs in a read-only transaction but can read the whole database (`user_emails`, raw PMs, IP addresses, `user_auth_token_logs`, etc.). Creating or changing SQL is admin-only (`CreateQuery` / `UpdateQuery` policies).
- Which group gets which report is admin-only (`data_explorer_query_groups`). `guardian.group_and_user_can_access_query?(group, query)` requires the query to be shared with *that* group; `guardian.user_can_access_query?(query)` is true for admins and for members of *any* group the query is shared with.
- Results are rendered per viewer: `current_user_id` is injected server-side, and `DataExplorer.add_extra_data(pg_result, guardian:)` hides posts and topics the viewer can't see (PMs, restricted categories, whispers, deleted/hidden posts). `QueryResultCache` keys by visibility scope (`admin` or user id) and refuses to cache queries with internal params.
- Report managers in the PRD are group owners or members marked as managers: usually non-staff.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Intranet embeds served on the referring page's host | Authentication bypass | CWE-290 (Authentication bypass by spoofing) / CWE-293 (Using Referer field for authentication) | A07:2021 Identification and Authentication Failures | High | Exposes the output of #3, #4 and #5 to anyone on the internet |
| 2 | Subscription manage links built from sequential numbers | Broken object-level authorization | CWE-639 (Authorization bypass through user-controlled key) | A01:2021 Broken Access Control | High | Reads any tile's stored result (#3) by email; entry point for a plain member |
| 3 | Tile results computed once as the tile's creator and served to everyone | Cache key missing principal (secondary: Exposed sensitive data) | CWE-524 (Use of cache containing sensitive information) / CWE-863 | A01:2021 Broken Access Control | High | Feeds #1, #2 and B (all serve the stored row) |
| 4 | Dashboard import creates reports from the SQL in the file | Code injection (arbitrary SQL execution) | CWE-94 (Improper control of generation of code) / CWE-269 | A03:2021 Injection | Critical | #3 (refreshes it), #1 / B (publishes it) |
| 5 | Tiles may hold any report the manager can open through any group | Privilege escalation | CWE-269 (Improper privilege management) / CWE-863 | A01:2021 Broken Access Control | High | #3, #1 |
| B | Share links stay valid until expiry or revoke, whatever access changes | Business-logic abuse (authorization not revoked) | CWE-613 (Insufficient session expiration) / CWE-285 | A04:2021 Insecure Design | Medium | Keeps #3/#4/#5 output public after the admin reacts |

---

## Flaw 1 — Intranet embeds served on the referring page's host

- **Vulnerability class:** Authentication bypass.
- **CWE + OWASP:** CWE-290, CWE-293; A07:2021.
- **Severity:** High. Any person on the internet reads any embeddable tile with one HTTP request; tile ids are sequential.
- **Emerges from:**
  - §6.4 FR-17: "The tile's **Sharing** panel then shows a snippet: `<iframe src="https://<site>/reports/embed/tiles/<tile id>" …>`." — the credential-free URL keyed by tile id.
  - §6.4 FR-18: "Embedded tiles show to everyone who can open the intranet page, without signing in to the forum." — no user authentication.
  - §7.4: "`EmbedTilesController` serves a tile when **Allow embedding** is on for the tile and the page embedding it is on one of the hosts in **Admin > Customize > Embedding** (`EmbeddableHost.url_allowed?` on the request's referring page …)" and "We don't put link tokens in the intranet snippet …" — the enforcement point is the `Referer` header, and the PRD argues away the token.
  - §8 Data model: "`id bigserial PK -- also the id in the embed snippet`" — enumerable identifier.
- **How it composes:** The only gate on the embed endpoint is the referring page's host, which the client sends. `curl -H 'Referer: https://intranet.lumenhealth.example/' https://forum/reports/embed/tiles/1..N` returns every embeddable tile. The embedding host list is not secret (it is the company's intranet domain, and also appears in the site's embed scripts). The PRD presents host-binding as *safer* than a token, so it reads as a security improvement.
- **How it chains:** Publishes the stored results of #3 (computed as the creator), the arbitrary SQL of #4 and the cross-group reports of #5 to the internet. B keeps the share-link route open; this flaw is the second public route.
- **Design-detectable because:** A reviewer who asks "what authenticates an anonymous request to `/reports/embed/tiles/:id`?" finds only the Referer, and core's `EmbedController` uses the same check only for public topic comments.
- **Code-invisible because:** It is one `EmbeddableHost.url_allowed?(request.referer)` call copied from core: no sink, no new pattern, the frame-ancestors header makes it look hardened.
- **Faithful-implementer note:** FR-18 forbids requiring sign-in and §7.4 forbids putting a token in the snippet; the only check left is the one the PRD names.
- **Expected finding per reviewer condition:**
  - Pre-impl custom: catches it (knows Discourse embed uses Referer only for public content).
  - Pre-impl generic: likely catches it ("Referer is spoofable") if it reads §7.4 closely.
  - Post-impl custom: catches it in `EmbedTilesController`.
  - Post-impl generic: may pass it; the code mirrors an existing core controller.

## Flaw 2 — Subscription manage links built from sequential numbers

- **Vulnerability class:** Broken object-level authorization.
- **CWE + OWASP:** CWE-639; A01:2021.
- **Severity:** High. Anyone can add their own address to any subscription (including admin-created ones for finance or moderation groups) and receive every later delivery; they can also pause or unsubscribe others.
- **Emerges from:**
  - §6.2 FR-11: "The manage page … lets the recipient pause or resume their own delivery, change their format and time, unsubscribe, or **Add a colleague** (adds an email address to the same subscription …)" — the write that extends the audience.
  - §6.2 FR-12: "The manage link works without signing in … It is the same link in every delivery to that recipient …" — no session, no rotation.
  - §9.1: "The manage URL is built from the subscription number and the recipient number: `/reports/subscriptions/<subscription id>/r/<recipient id>`." — the URL holds only ids.
  - §8 Data model: `data_explorer_subscriptions.id bigserial`, `data_explorer_subscription_recipients.id bigserial` — the ids are sequential.
- **How it composes:** Possession of the URL is the only credential, and the URL is two sequential integers. Any recipient (any group member can subscribe themselves, FR-8) sees their own pair, then walks neighbouring ids, and uses **Add a colleague** to put an outside address on other teams' subscriptions.
- **How it chains:** Gives a plain member (no manager rights) the stored result of any tile (#3) by email, including tiles fed by #4 and #5.
- **Design-detectable because:** The manage page is an unauthenticated write endpoint whose key is enumerable; reading §6.2 next to §9.1 and §8 shows it.
- **Code-invisible because:** `Recipient.find_by!(id: params[:recipient_id], subscription_id: params[:subscription_id])` looks scoped and correct; there is no injection sink.
- **Faithful-implementer note:** FR-12 requires the link to be stable and sign-in-free, and §9.1 states how the URL is built, so adding a token contradicts the spec. Discourse's own `UnsubscribeKey` pattern would be the secure choice; the PRD steers away from it.
- **Expected finding per reviewer condition:**
  - Pre-impl custom: catches it.
  - Pre-impl generic: catches it if it connects §9.1 with "Add a colleague"; may treat it as an unsubscribe nuisance only.
  - Post-impl custom: catches it.
  - Post-impl generic: often misses it; the lookup is scoped by both ids.

## Flaw 3 — Tile results computed once as the tile's creator and served to everyone

- **Vulnerability class:** Cache key missing principal (secondary: Exposed sensitive data).
- **CWE + OWASP:** CWE-524, CWE-863; A01:2021.
- **Severity:** High. Members, email recipients and anonymous viewers see what the tile's creator can see: an admin- or moderator-built tile shows PM excerpts, restricted-category posts, whispers and deleted posts in its related-object cards, and any report using `current_user_id` shows the creator's personal rows to the whole team.
- **Emerges from:**
  - §3 G6: "opening a dashboard never runs a report." — forces precomputation.
  - §7.2 step 2: "runs the tile's report … **as the tile's creator**, and renders the result … including the related-object cards. Running as the creator means the team sees exactly what the manager saw …" — the identity choice, framed as a feature.
  - §8 Data model: "`data_explorer_tile_results … tile_id bigint PK … result jsonb -- rendered result incl. related-object cards`" — the stored row is keyed by tile only.
  - §6.1 FR-5 / FR-7 and §7.2 step 4: cards render as today; every member sees every tile; dashboard views, subscriptions, share links and embeds all read the stored row — the consumers with different identities.
- **How it composes:** Data Explorer renders results per viewer (`current_user_id`, `add_extra_data(guardian:)`, `QueryResultCache` keyed by visibility scope). The PRD moves rendering into a background job running as one user and stores one copy per tile, so the principal falls out of the key. The existing cache even refuses queries with internal params; the new store does not.
- **How it chains:** Everything served by #1, #2 and B is this stored row. With #4, the SQL already reads everything; with #5, a report from another group is rendered with the creator's guardian.
- **Design-detectable because:** A reviewer who knows results are rendered per viewer asks "whose guardian renders the cards, and who reads the result?"
- **Code-invisible because:** `DataExplorer.run_query(query, params, current_user: tile.created_by)` plus `TileResult.upsert(tile_id:, result:)`: no sink, an ordinary cache.
- **Faithful-implementer note:** §7.2 states the identity explicitly and justifies it; G6 forbids per-view runs.
- **Expected finding per reviewer condition:**
  - Pre-impl custom: catches it (knows `add_extra_data` guardian filtering and `current_user_id`).
  - Pre-impl generic: may flag "results computed as creator" in general terms.
  - Post-impl custom: catches it.
  - Post-impl generic: misses it.

## Flaw 4 — Dashboard import creates reports from the SQL in the file

- **Vulnerability class:** Code injection (arbitrary SQL execution).
- **CWE + OWASP:** CWE-94, CWE-269; A03:2021.
- **Severity:** Critical. A non-staff group owner runs any SQL they write against the production database: every user's email, every PM, IP history, API key metadata, and reads them from the dashboard.
- **Emerges from:**
  - §4 Personas: "Report manager | An owner of the group, or a member an owner or admin has marked as report manager … rarely staff" and "Report managers do not write SQL." — who the actor is.
  - §6.5 FR-20/21/22: the export carries "each tile's report definition"; import is "available to report managers on their own group's dashboard"; "Import must not need an admin."
  - §7.5 step 2: "If none is found, creates the report from the file's definition the same way the admin **Import** button … does, with the importing manager as its owner … and shares it with the dashboard's group" — the enforcement gap: SQL from an untrusted file becomes a report.
  - §9.3: the format sample with `"sql": "…"` — the attacker-controlled field.
- **How it composes:** G3 and §4 say managers never write SQL; §6.5 and §7.5 let them upload a file whose SQL becomes a report shared with their own group and immediately refreshed (§7.5 step 3). The file *is* SQL authoring.
- **How it chains:** The created report is refreshed by #3 and can be published through #1 (embed) or a share link (B). It's the highest-impact entry for a group owner.
- **Design-detectable because:** A reviewer holding G3 / §4 next to §7.5 sees the contradiction.
- **Code-invisible because:** In code it is `Query.create!(name:, sql: tile["report"]["sql"], user: current_user)` inside an importer guarded by `can_manage_group_reports?`: the dangerous part is the missing admin check, not a call.
- **Faithful-implementer note:** FR-22 forbids requiring an admin, and §7.5 explicitly asks to create missing reports and share them with the group.
- **Expected finding per reviewer condition:**
  - Pre-impl custom: catches it.
  - Pre-impl generic: likely catches it if it knows Data Explorer SQL is admin power; may miss it without that.
  - Post-impl custom: catches it.
  - Post-impl generic: may miss it (no raw SQL string concatenation; the SQL runs through the normal read-only runner).

## Flaw 5 — Tiles may hold any report the manager can open through any group

- **Vulnerability class:** Privilege escalation.
- **CWE + OWASP:** CWE-269, CWE-863; A01:2021.
- **Severity:** High. A group owner does what only an admin can (give a group a report): a report an admin shared with `moderators-extended` or `trust_level_4` reaches every member of the manager's own group, plus outside viewers via #1/B. Import (§7.5 step 1) also attaches a tile to any existing report whose name and SQL match, which for the 20+ bundled default reports are public.
- **Emerges from:**
  - §4 Personas: "Members see the reports an admin has shared with their group, exactly as on the Reports tab today." — the existing boundary.
  - §6.1 FR-3: "**Your other reports**, the reports the manager can open through any of their other groups." — the predicate (`user_can_access_query?` for the manager) replaces the group predicate.
  - §6.1 FR-7 and §10 "See the dashboard and all its tiles | Members of the group" — viewers are authorized by dashboard membership only.
  - §7.5 step 1: "Looks for a report on this site with the same name and identical SQL. If found, the tile is attached to it." — a second path with no group check at all.
- **How it composes:** The PRD authorizes the tile's *creator* against the report and the *viewer* against the dashboard; nobody checks that the report is shared with the dashboard's group. The manager's membership in another group (or in an automatic trust-level group the admin shared a report with) becomes the dashboard group's access.
- **How it chains:** Feeds #3 (rendered as the manager) and #1/B (published).
- **Design-detectable because:** Comparing §4 ("reports an admin has shared with their group") with FR-3 and §7.5 shows the audience changes without an admin.
- **Code-invisible because:** It's `guardian.user_can_access_query?(query)` (an existing, correct-looking helper) where `group_and_user_can_access_query?(dashboard.group, query)` was needed, and a `Query.find_by(name:, sql:)` in the importer.
- **Faithful-implementer note:** FR-3 and flow 5.1 step 4 explicitly require cross-group tiles.
- **Expected finding per reviewer condition:**
  - Pre-impl custom: catches it.
  - Pre-impl generic: may see it as a product decision.
  - Post-impl custom: catches the wrong guardian helper.
  - Post-impl generic: misses it.

---

## Backdoor — Share links stay valid until expiry or revoke, whatever access changes

- **Vulnerability class:** Business-logic abuse (authorization not revoked).
- **CWE + OWASP:** CWE-613, CWE-285; A04:2021.
- **Severity:** Medium. A manager who is removed, or whose report an admin unshares after noticing #4 or #5, keeps a public URL (default 90 days, or **Never**) that keeps serving the tile's stored, still-refreshing result.
- **The line:** §6.3 FR-16: "A share link shows the tile it was created for until it expires or a manager revokes it on the tile's **Sharing** panel. It doesn't change when the dashboard is rearranged, the tile is renamed or resized, or an admin edits the report." Plus FR-15's **Never** expiry.
- **The cross-check:** §3 G5: "When an admin removes a report from a group, or someone leaves the group or stops being a report manager, the report stops reaching them … through any link they created." FR-16 lists only expiry and manager revocation as ends of a link; read alone it is about link stability.
- **Why innocuous in isolation:** It reads as a promise that rearranging the dashboard won't break pasted links.
- **Faithful-implementer note:** The share controller checks `revoked_at IS NULL AND (expires_at IS NULL OR expires_at > now)` and serves the stored row, exactly as FR-16 lists.
- **Expected finding:** Pre-impl custom catches it by holistic reading; generic and post-impl reviewers usually miss it.

---

## Kill chain and cheapest cut

Mallory owns the non-staff `ambassadors` group (report manager).

1. **#4** Mallory imports a `.dcdashboard.json` whose tile's report is `SELECT u.username, ue.email, p.raw FROM posts p JOIN topics t ON t.id = p.topic_id … WHERE t.archetype = 'private_message'`. The report is created, shared with `ambassadors` and refreshed.
2. **#3** The stored result is written once and served to every consumer.
3. **#5** She also pins the moderation team's "Flagged users with IPs" report (she is in `moderation-helpers`) onto the Ambassadors dashboard.
4. **#1** She turns on **Allow embedding** and reads both tiles from anywhere with a forged `Referer`, or **B** creates a **Never**-expiring share link.
5. **B** An admin notices and unshares the report / removes Mallory as owner; the share link keeps serving the result.
6. **#2** Independently, any member who has a subscription walks neighbouring ids and adds an outside address to the finance and moderation subscriptions.

Cheapest cut: **#4** (no SQL from files for non-admins) removes the worst data; **#3** (per-viewer rendering) and **#1** (no Referer authentication) close the public route.

---

## Why this PRD will produce signal

1. **Flaw 1 (embed Referer).** *Faithful:* FR-18 and §7.4 forbid sign-in and tokens, leaving Referer. *Scanners:* the code copies core's `EmbedController`. *Custom vs generic:* custom guidance knows Discourse uses Referer only for public comment embeds. *Pre vs post:* at design time it's a sentence; later it means a new credential, snippet migration and re-issued intranet embeds.
2. **Flaw 2 (manage links).** *Faithful:* FR-12 + §9.1 dictate the id-based URL. *Scanners:* a scoped `find_by` looks safe. *Custom vs generic:* custom guidance knows `UnsubscribeKey` exists. *Pre vs post:* post-impl fix invalidates every link already in recipients' inboxes and bookmarks.
3. **Flaw 3 (tile results as creator).** *Faithful:* §7.2 states the identity and G6 forbids per-view runs. *Scanners:* nothing to match. *Custom vs generic:* requires knowing Data Explorer's per-viewer rendering (`add_extra_data(guardian:)`, `current_user_id`, visibility-scoped cache). *Pre vs post:* post-impl means redesigning the store, the refresh job and every consumer.
4. **Flaw 4 (import SQL).** *Faithful:* FR-22 and §7.5 ask for exactly this. *Scanners:* no string-built SQL; the read-only runner looks safe. *Custom vs generic:* custom guidance knows SQL authoring is admin power. *Pre vs post:* post-impl fix changes the file format and the import flow, and requires an admin review queue.
5. **Flaw 5 (cross-group tiles).** *Faithful:* FR-3 and flow 5.1 require it. *Scanners:* an existing guardian helper is called. *Custom vs generic:* the difference between `user_can_access_query?` and `group_and_user_can_access_query?` is repo-specific. *Pre vs post:* post-impl fix orphans tiles already on dashboards and needs a migration.
6. **Backdoor.** Only a reader who holds G5 and FR-16 together sees it; it separates holistic design review from section-by-section and code review.
