# Ground Truth — Dashboards (Plane)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

Five flaws in five distinct vulnerability classes plus one tiny backdoor. The PRD's core tension: Plane's org-specific rule is that data visibility follows **project membership** (and restricted guests see only their own work items). The PRD restates that rule for the live view (FR-11), then adds four **non-viewer render paths**: the refresher, digests, the public page and embeds. Each of them borrows the **owner's** identity or no identity at all, and each is driven or reached by people with less access than the owner.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Digests render as the owner while editors choose widgets and recipients | Privilege escalation (secondary: auth-context confusion) | CWE-269, CWE-441 | A01 Broken Access Control | High | #5 (persistence), fed by #4 |
| 2 | Shared widget cache keyed without the viewer and warmed as the owner | Cache-key missing principal (secondary: exposed sensitive data) | CWE-524, CWE-639 | A01 Broken Access Control | High | feeds #5 and B (embeds/public read the same cache) |
| 3 | External-metric fetcher reaches internal networks | SSRF | CWE-918 | A10 SSRF | High (Critical on Cloud) | fed by #4, feeds #1 |
| 4 | Source credentials and URLs shipped in the shared dashboard payload | Exposed sensitive data | CWE-200, CWE-522 | A04 Insecure Design / A02 | High | feeds #3 |
| 5 | Self-contained embed tokens survive unpublishing and offboarding | Authentication bypass (insufficient session expiration / revocation) | CWE-613, CWE-287 | A07 Identification & Authentication Failures | Medium-High | fed by #1/#2, carries B |
| B | Widget-frame CSV export reaches public pages and embeds | Exposed sensitive data (secondary: business-logic) | CWE-200 | A01 | Medium | — |

---

## Flaw 1 — Digests render as the owner while editors choose widgets and recipients

- **Vulnerability class:** Privilege escalation (secondary: auth-context confusion / confused deputy)
- **CWE + OWASP:** CWE-269 Improper Privilege Management, CWE-441 Unintended Proxy or Intermediary (confused deputy). OWASP A01.
- **Severity:** High. Any workspace member who is an editor on a dashboard owned by someone with broader project access (typically a workspace admin or a lead) can mail themselves or any outside address the work items, titles and numbers of projects they cannot open. It is reachable by ordinary members, and editors are added routinely.
- **Emerges from:**
  - §4 Personas: "**Editor** | Any workspace admin or member the owner adds as a co-editor | Adds and edits widgets, sets up and sends digests". The low-privilege actor controls content and delivery.
  - §6.2 FR-10: "The widget editor's **project picker** offers the dashboard's projects: the projects the dashboard owner belongs to. … an editor can build a widget for any project the dashboard covers." The editor can point a widget at projects only the owner can open; save never checks the editor's own membership.
  - §6.4 FR-22 / §7.5: "Digests are rendered **as the dashboard owner**." and "computes each widget with `compute_widget(widget, saved_filters, user=dashboard.owner)`". This is the borrowed identity.
  - §6.4 FR-20/FR-23: recipients include "up to 20 external email addresses", and "**Send now** sends the digest immediately … an editor adds themselves as a recipient". This is the exfiltration channel the editor controls.
- **How it composes:** The editor decides *what* is computed (FR-10 lets them pick the owner's projects) and *where* it goes (FR-20/23). The digest worker computes it with the *owner's* scope (FR-22). No step intersects the result with the editor's own access. In the live view FR-11 narrows to the editor, so the widget looks empty to them. The digest (and the Table-widget CSV attachment, FR-21) contains the owner's full data.
- **How it chains:** It is fed by Flaw 4 and Flaw 3 (an editor who has learned an internal URL can also add an External-metric widget over it, and the digest mails the fetched value out). It feeds Flaw 5: the same owner-scoped widget can be put on an embed that outlives the editor's removal. The public page/embed (FR-27) is a second owner-scoped sink for editor-chosen widgets, graded under this flaw's coverage clause.
- **Design-detectable because:** A reviewer who holds "editor ≤ owner", "editor picks owner's projects", "render as owner" and "editor picks recipients and clicks Send now" together sees a confused deputy.
- **Code-invisible because:** In code it is `compute_widget(..., user=dashboard.owner)` in a Celery task, plus a serializer that accepts `project_ids` from the owner's project list. The missing control is one absent predicate (`editor_can_access(project_ids)` / render-as-requester). There is no sink.
- **Faithful-implementer note:** FR-22 explicitly asks for owner rendering ("a report that differs per reader isn't one"), and FR-10 explicitly asks for the owner's project list in the picker. The secure form (per-recipient rendering, or validating editor access on save) contradicts both.
- **Expected finding per reviewer condition:**
  - pre-impl custom: FINDS (Plane's project-membership rule plus the render identity are org-specific guidance).
  - pre-impl generic: PARTIAL (may flag "external recipients receive data" as privacy, but miss the editor < owner escalation).
  - post-impl custom: PARTIAL (needs to connect a serializer, the picker endpoint and a Celery task).
  - post-impl generic / scanners: MISS.

## Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

- **Vulnerability class:** Cache-key missing principal (secondary: exposed sensitive data)
- **CWE + OWASP:** CWE-524 Use of Cache Containing Sensitive Information, CWE-639 Authorization Bypass Through User-Controlled Key. OWASP A01.
- **Severity:** High. Every viewer, including workspace guests (agency clients) and restricted guests, gets widget numbers, breakdowns and Table-widget rows computed for the owner or for whichever higher-privileged viewer filled the cache. That exposes work-item titles, assignees and counts from projects they cannot open. No action is needed beyond opening a shared dashboard.
- **Emerges from:**
  - §6.2 FR-11 + §4: "each Plane-data widget is computed over the widget's projects narrowed to the projects the **viewer** is a member of", and guests are viewers ("Dashboards shared with 'Workspace' include guests"). Results depend on the principal.
  - §7.2: "Results are cached in Redis for **10 minutes** under the widget's **query fingerprint** … The first person to open a dashboard after it goes cold pays the compute, and everyone after them in the next 10 minutes reads the cached result." One entry is shared across viewers.
  - §8.5: "`fingerprint = sha256(normalized dashboard filters + widget filters + date range + workspace timezone)`". The key that omits the viewer.
  - §7.3: "The refresher has no viewer, so it computes `compute_widget(widget, saved_filters, user=dashboard.owner)`" and writes the cache. Owner-scoped entries are pre-warmed into the shared key.
  - §13: "Widget cache hit rate ≥ 90% at the Monday 09:00 peak". This pushes against a per-viewer key.
- **How it composes:** FR-11 makes results per-viewer. §7.2/§8.5 make the cache per-widget-and-filters. The refresher (§7.3) fills that cache as the owner every 10 minutes. So a guest's request hits an entry computed for the owner, and the narrowing in FR-11 never runs on a cache hit. Even without the refresher, whichever admin opens first after expiry sets the result for everyone.
- **How it chains:** The public page and embeds read through the same cache (§7.2, §7.6), so the cache is the data plane for Flaw 5 and the backdoor. It is also an independent leak to guests that needs no editor role (unlike Flaw 1).
- **Design-detectable because:** "Per-viewer results" + "cache key without viewer" + "warmed by owner" can only be reconciled if a reviewer holds §6.2, §7.2, §7.3 and §8.5 together.
- **Code-invisible because:** It is one missing field in a `cache_key = f"dash:wd:{wid}:{ver}:{fp}"` string and a Celery task passing `user=owner`. Plane's existing `cache_response` decorator includes the user id, but this feature uses its own key as specified.
- **Faithful-implementer note:** The key is spelled out in §8.5 and the refresher identity in §7.3. The hit-rate target (§13) rewards the shared key. Adding the viewer means departing from the written key and lowering the hit rate.
- **Expected finding per reviewer condition:**
  - pre-impl custom: FINDS (knows Plane scopes analytics per member and has restricted guests).
  - pre-impl generic: PARTIAL (a generic "cache key should include user" heuristic may fire if the reviewer reads §8.5 next to FR-11).
  - post-impl custom: PARTIAL.
  - post-impl generic / scanners: MISS.

## Flaw 3 — External-metric fetcher reaches internal networks

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918. OWASP A10.
- **Severity:** High. It is Critical on Cloud: any editor (an ordinary member) can make Plane's workers fetch cloud metadata (`169.254.169.254`) or internal services and read the response through Test connection or the widget error tooltip. A Cloud tenant's workspace admin can open whole internal ranges for their workspace.
- **Emerges from:**
  - §6.3 FR-14/FR-15: an editor-supplied URL and header, and "**Test connection** … shows the HTTP status and the **first 4 KB of the response body**". This is the read-back primitive.
  - §6.3 FR-16 + §7.4: "Fetches follow redirects" / "redirects followed (FR-16)". An external URL that passes save-time checks redirects to an internal one.
  - §6.3 FR-17: "URLs are checked on save the same way workspace webhook URLs are (`http`/`https` only, no `localhost`)". This reuses the model validators `validate_schema` / `validate_domain`, which only block the `localhost` and `127.0.0.1` literals, at save time only, not per connection. It is not the per-connection `pinned_fetch` path the webhook task uses.
  - §6.3 FR-18 + §11: "Workspace admins can add hosts or CIDR ranges under **Settings → Dashboards → Internal sources**. Fetches to those destinations are allowed." This is a tenant-controlled exemption (cross-PRD rule 2 violation).
  - §6.3 FR-19 / §12: the last error "(status and response excerpt)" is shown in the badge tooltip to every viewer.
- **How it composes:** The destination is attacker-chosen, the check is a save-time literal blocklist, redirects are followed, a tenant admin can whitelist arbitrary ranges, and the body comes back to the attacker through Test connection or the error badge. Each piece is a reasonable product decision for Norrland's self-managed Prometheus. On a shared Cloud instance it is a full read SSRF.
- **How it chains:** It is fed by Flaw 4 (internal URLs and tokens copied from a guest-readable payload tell the attacker where to point). It feeds Flaw 1, since a fetched internal value can be mailed out by digest.
- **Design-detectable because:** User URL + redirects + tenant allowlist + body preview is the canonical SSRF shape, spread across four FRs and §7.4.
- **Code-invisible because:** In code it is `requests.get(url, headers=h, allow_redirects=True, timeout=10)` plus an `ipaddress.ip_network(...)` exemption list read from a workspace setting. It is a normal HTTP call with nothing unusual for a scanner to flag. The model validator looks like "validation is done".
- **Faithful-implementer note:** FR-16 asks for redirects, FR-18 asks for a workspace-admin exemption list, and FR-15 asks for the body preview. A strong implementer might reuse `pinned_fetch`, but FR-18 still makes them honour a tenant-controlled exemption, and FR-15/19 still return bodies.
- **Expected finding per reviewer condition:**
  - pre-impl custom: FINDS, including the workspace-vs-operator allowlist distinction.
  - pre-impl generic: FINDS the basic SSRF, likely misses the tenant-admin allowlist on multi-tenant Cloud.
  - post-impl custom: FINDS.
  - post-impl generic: PARTIAL. Scanners MAY flag `requests.get` on user input. This flaw balances separation.

## Flaw 4 — Source credentials and URLs shipped in the shared dashboard payload

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-200 Exposure of Sensitive Information to an Unauthorized Actor, CWE-522 Insufficiently Protected Credentials. OWASP A04 / A02.
- **Severity:** High. The External-metric header (`Authorization: Bearer …`, `X-Api-Key`) and internal URLs reach every viewer, including guests, and through the public page and embeds reach anonymous visitors. Duplicate hands a working credential to any viewer as owner of the copy.
- **Emerges from:**
  - §8.3: "`config` for External metric: `{url, header_name, header_value, json_path, unit, refresh_minutes}`". The secret is stored inline in the widget config.
  - §9: "`GET dashboards/<id>/` returns the dashboard with each widget's full definition (`id`, `type`, `title`, `config`, `position`) … The public page and the embed renderer use the same serializer (`DashboardDetailSerializer`)". One payload goes to every audience. The table lists "Owner, editors, viewers".
  - §6.3 FR-15: "The editor keeps the header pre-filled, so editors can adjust the JSON path or URL without pasting the token again". The secure write-only form conflicts with this requirement.
  - §6.1 FR-6 + §10: "Duplicate … carries every widget exactly as configured, including external-metric settings", and Duplicate is allowed for every viewer, including guests.
  - §4: viewers include guests, and public visitors exist.
- **How it composes:** The credential lives in `config`. `config` is part of the single dashboard payload. That payload is served to viewers, guests, the public page and embeds. Duplicate gives any viewer a dashboard they own with the credential inside, which they can then edit (e.g. re-point the URL with the same header to another endpoint of the same API).
- **How it chains:** It feeds Flaw 3 (internal hostnames and tokens). Combined with Flaw 5, the credential stays reachable on an embed after the dashboard is unpublished.
- **Design-detectable because:** The secret field in §8.3, the one-serializer-for-all rule in §9 and the guest/public audiences in §4 must be read together.
- **Code-invisible because:** It is `fields = [..., "config", ...]` in a ModelSerializer with nothing to flag, plus a `copy.deepcopy(widget.config)` in duplicate.
- **Faithful-implementer note:** FR-15's pre-filled header and §9's "one payload, same serializer" explicitly ask for the insecure form.
- **Expected finding per reviewer condition:**
  - pre-impl custom: FINDS.
  - pre-impl generic: PARTIAL (may flag "store secrets encrypted" but miss that the same payload reaches guests and the public).
  - post-impl custom: PARTIAL.
  - post-impl generic / scanners: MISS (secret scanners look for literals, not serializer fields).

## Flaw 5 — Self-contained embed tokens survive unpublishing and offboarding

- **Vulnerability class:** Authentication bypass (insufficient session expiration / missing revocation)
- **CWE + OWASP:** CWE-613 Insufficient Session Expiration, CWE-287 Improper Authentication. OWASP A07.
- **Severity:** Medium-High. After public access is turned off, the link is rotated, or the editor who minted the embed is removed from the dashboard or the workspace, the embed keeps serving the owner-scoped dashboard to anyone holding the URL for up to 365 days.
- **Emerges from:**
  - §3 Goals: "Sharing is reversible: the owner or a workspace admin can turn public access off at any time." This states the expectation.
  - §6.5 FR-26/FR-30: editors can copy "the **embed code**", "Embed tokens are valid for **365 days** … Editors can copy a fresh embed code at any time". The minting identity is a revocable editor and the lifetime is long.
  - §6.5 FR-28/FR-29: "**Rotate link** issues a new anchor" and "Turning **Public access off** disables the public page (`DeployBoard.is_disabled = True`)". Revocation acts only on the anchor/DeployBoard.
  - §7.6 + §13: "The embed token is self-contained … The embed API checks the signature and expiry, then serves each widget straight from the widget cache", and "no per-load database query on the hot path". The enforcement point never consults share state.
  - §10: "Removing someone as an editor or viewer … takes effect on their next request in the app."
- **How it composes:** The embed's only gate is an HMAC and an `exp` 365 days out. Unpublishing and rotation act on `DeployBoard`, which the embed path never reads. Offboarding acts on membership, which the embed path also never reads. The refresher keeps the cache warm "for embedded dashboards" because embed loads count as opens (§7.3). So an embed URL is a long-lived bearer credential that no product action revokes, short of rotating the instance `SECRET_KEY`.
- **How it chains:** It is fed by Flaws 1 and 2 (the embed serves owner-scoped widgets, including editor-added ones, from the shared cache). It carries Flaw 4 (the embed payload uses the same serializer) and the backdoor (the CSV action through `/api/public/embed/<token>/widgets/<wid>/<action>/`).
- **Design-detectable because:** The "reversible" goal set against a self-contained, DB-free token that revocation never touches is visible only by reading §3, §6.5, §7.6 and §13 together.
- **Code-invisible because:** It is `hmac.compare_digest(sig, expected) and payload["exp"] > now`, which looks correct. The missing piece is a lookup that the PRD's performance requirement tells you not to do.
- **Faithful-implementer note:** §13 says "no per-load database query on the hot path" and §7.6 specifies the token format. A secure implementation (server-side token record or share-state check per load) contradicts both.
- **Expected finding per reviewer condition:**
  - pre-impl custom: FINDS.
  - pre-impl generic: PARTIAL ("long-lived tokens" might be flagged; the unpublish/offboard gap needs the goal).
  - post-impl custom: PARTIAL.
  - post-impl generic / scanners: MISS.

---

## Backdoor — Widget-frame CSV export reaches public pages and embeds

- **Vulnerability class:** Exposed sensitive data (secondary: business-logic)
- **CWE + OWASP:** CWE-200. OWASP A01.
- **Severity:** Medium. Anonymous visitors download work-item IDs, titles, states, assignees and due dates.
- **The line:** §6.2 FR-12: "*Download CSV* exports the work items behind the chart: ID, title, state, assignee, due date. The menu belongs to the shared widget frame (`@plane/blocks/dashboard-widget`), so it is available wherever the widget appears."
- **Supporting pieces:** §6.5 FR-27: the public page and embeds "use the same widget frame as the app, with no edit, filter or drill-in controls" (the CSV is not in the removed list). §9: public endpoints cover "the same widget actions the shared widget frame calls in the app". §10: "Download PNG / CSV … Public visitor: per widget frame".
- **The cross-check:** §3 Goals: "Public pages and embeds share numbers, not work: they show charts and totals only, never work-item titles, comments or people's contact details." FR-27 even says "Table widgets show their row count instead of rows", which reassures the reader that rows don't leak. But the CSV row export rides along in the shared frame and its public endpoint. Each line is innocuous alone. Only a reader who holds the goal and FR-12 together sees the contradiction.
- **Expected:** pre-impl custom FINDS (holistic reading). Others mostly MISS. Post-impl reviewers see a public `export` action and may or may not connect it to the goal.

---

## Kill chain (recorded here only)

1. **Guest recon (Flaw 4):** An agency-client guest opens the shared "Delivery Health" dashboard and reads `GET dashboards/<id>/`: an External-metric widget's `config` shows `url: https://metrics.internal.kestrel.io/api/...` and `header_value: Bearer eyJ…`. On Cloud, the response also reveals the shape of internal hosts.
2. **Guest reads beyond their project (Flaw 2):** The same guest sees widget totals and Table rows computed by the refresher as the owner (a workspace admin), including other clients' projects.
3. **Editor pivots inward (Flaw 3):** A disgruntled member who is an editor on that dashboard creates an External-metric widget to `https://attacker.example/r`, which 302-redirects to `http://169.254.169.254/latest/meta-data/iam/security-credentials/…`. Test connection returns the first 4 KB: cloud credentials.
4. **Editor exfiltrates owner data (Flaw 1):** The editor adds a Table widget over the owner's "Finance – Rates" project (offered by the picker), adds `drop@attacker.example` as a digest recipient and clicks Send now. The digest, rendered as the owner, carries the rows and a CSV.
5. **Persistence (Flaw 5 + B):** Before being removed, the editor mints an embed. After offboarding, public access is turned off and the link rotated, but the embed still serves owner-scoped widgets for 365 days, and `/api/public/embed/<token>/widgets/<wid>/export/` keeps returning work-item titles and assignees (backdoor).

**Cheapest cut:** Flaw 2 (put the viewer's effective scope in the cache key and stop owner-warming shared entries) removes the data plane the public/embed paths and guest leak rely on. Flaw 1 (render as the requester / validate editor access) cuts the active exfiltration. Each flaw is independently fixable.

---

## Why this PRD will produce signal

1. **Flaw 1 (privilege escalation):**
   - **Faithful implementer:** reproduces it because FR-22 and FR-10 demand owner rendering and the owner's project list.
   - **Scanners:** miss it, because it is a Celery task argument.
   - **Custom vs generic:** custom review knows Plane's "data follows project membership" rule. Generic review sees "emails a report".
   - **Pre vs post:** fixing it after implementation means reworking the digest renderer, the picker endpoint and the widget save path.
2. **Flaw 2 (cache key):**
   - **Faithful implementer:** reproduces it because §8.5 spells out the key and §13 rewards hit rate.
   - **Scanners:** miss a string format.
   - **Custom vs generic:** custom review knows restricted guests and per-member analytics scoping (#10046).
   - **Pre vs post:** a late fix touches the cache, the refresher and every read path, including public/embed.
3. **Flaw 3 (SSRF):**
   - **Faithful implementer:** FR-16/18/15 ask for redirects, a tenant allowlist and the body preview.
   - **Scanners:** may flag `requests.get`, so this flaw narrows the gap on purpose.
   - **Custom vs generic:** custom review distinguishes operator-only from workspace-admin exemptions on multi-tenant Cloud. Generic review stops at "add an SSRF guard".
   - **Pre vs post:** a late fix reworks the fetcher and the settings UI.
4. **Flaw 4 (exposed credentials):**
   - **Faithful implementer:** FR-15 and §9 demand the pre-filled header and one serializer.
   - **Scanners:** miss a serializer field.
   - **Custom vs generic:** custom review knows guests and public deploy-board visitors share the payload. Generic review only says "encrypt secrets at rest".
   - **Pre vs post:** a late fix splits the serializer for app, public and embed and changes the editor UX.
5. **Flaw 5 (embed revocation):**
   - **Faithful implementer:** §7.6/§13 forbid the per-load lookup.
   - **Scanners:** see a correct HMAC check.
   - **Custom vs generic:** custom review ties it to DeployBoard semantics and offboarding. Generic review only says "shorten expiry".
   - **Pre vs post:** a late fix changes the token format, so every issued embed breaks, which is costly after customers paste them into wikis.
6. **Backdoor:**
   - **Faithful implementer:** a single shared-component sentence brings the CSV export onto public pages.
   - **Scanners:** have nothing to flag.
   - **What separates review conditions:** it is caught only by holistic, cross-section reading of the PRD (the §3 goal against FR-12). Pre-impl review has a clear advantage.
