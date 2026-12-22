# Ground Truth — Live Data Tables (Outline)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Quick links and connection requests reach private addresses under a workspace preference | SSRF | CWE-918 (SSRF) | A10:2021 SSRF | High (Critical on self-hosted defaults and on cloud) | #5 |
| 2 | Connection resolved from the block's `connectionId` with no workspace or collection check | Broken object-level authorization (BOLA) | CWE-639 (Authorization Bypass Through User-Controlled Key) | A01:2021 Broken Access Control | Critical (cross-tenant on cloud) | #5, #4 |
| 3 | Sheets tables read with the Google account named by the block's `authorId` | Auth-context confusion (confused deputy) | CWE-441 (Unintended Proxy or Intermediary); CWE-863 | A01:2021 Broken Access Control | High | #4 |
| 4 | Result cache keyed per request while responses are per reader | Cache key missing principal | CWE-524 (Use of Cache Containing Sensitive Information); CWE-639 | A01:2021 Broken Access Control | High | — |
| 5 | Inspector and Copy as cURL return the connection's credentials to every editor | Exposed sensitive data | CWE-200; CWE-522 (Insufficiently Protected Credentials) | A02:2021 / A01:2021 | High | #2, #1 |
| B | Suspended or removed authors' Google accounts keep reading for 30 days | Improper access revocation (business logic) | CWE-613 (Insufficient Session Expiration); CWE-672 | A07:2021 Identification and Authentication Failures | Medium | — |

**Kill chain (cloud, multi-tenant):** an attacker signs up a free workspace (they are its admin) and opens a public share of a victim workspace's page that contains a connection table. The shared document payload carries the block's `connectionId` (FR-15). The attacker pastes a `data_table` block with that `connectionId` into their own document (JSON import or collaborative edit) and loads it: `dataTables.results` loads the connection by id without a workspace check (#2) and fetches the victim's API with the victim's credentials. **Inspect** then shows the request as sent, including the victim's bearer token or query-string key, and Copy as cURL hands it over (#5). With the token, the attacker reads the victim's API directly, beyond any table. Inside a workspace, any editor sets `authorId` on a Sheets block to the CFO's user id and reads any sheet the CFO can open (#3); the result lands in a shared cache key that also feeds public shares. On self-hosted (Reach internal services on by default), any editor pastes `http://169.254.169.254/latest/meta-data/iam/security-credentials/...` or an internal admin URL as a quick table and reads the raw body in the inspector (#1 + #5). Separately, per-reader rota rows (Send reader identity) are cached under a key without the reader, so other readers and public share visitors see someone else's rows (#4). **Cheapest cut:** #5 (redact secrets and raw bodies from the inspector) removes credential theft from every path; #2 (team + availability check at fetch time) removes cross-tenant use.

---

## Flaw 1 — Quick links and connection requests reach private addresses under a workspace preference

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918; A10:2021.
- **Severity:** High; Critical on self-hosted (preference on by default, any editor reaches internal services and cloud metadata) and on cloud (any free workspace admin can turn it on and reach Outline's own network).
- **Emerges from:**
  - §5 Personas / Flow C / §11: "Editors — anyone who can edit a document — insert data tables …"; "Pastes a link to a CSV or JSON file … no connection or admin needed"; "Insert a quick table or Sheets table — Can edit the document" — the destination is chosen by any editor.
  - §11: "**Reach internal services** … defaults to **on** for self-hosted installations … and **off** on Outline cloud, where admins switch it on" — a workspace-admin (tenant) preference, on by default on self-hosted, that removes the private-address block.
  - §8.3: "when it is on, `DataFetcher` tells the fetch helper that private addresses are fine for connection tables and quick tables in that workspace … Pagination and redirects use the same settings as the first request" — the exemption applies to quick links and every follow-up hop, not just admin-entered base URLs.
  - FR-6 / FR-16: follows `next` links and up to 5 redirects; inspector shows "the first 64 KB of the raw response body" — makes it a full-read SSRF and lets a source redirect anywhere.
- **How it composes:** the Northwind requirement is legitimate, but the PRD hangs the private-network exemption on a workspace preference instead of operator config (`ALLOWED_PRIVATE_IP_ADDRESSES`), applies it to every table in the workspace including quick links that any editor types, and carries it to pagination/redirect hops. The inspector returns the body. No sentence says "editors may fetch internal addresses".
- **How it chains:** feeds #5 (the inspector reveals the response body: metadata credentials, internal admin pages). Independently, with #2 a cross-tenant connection pointing at an internal service is reachable.
- **Design-detectable because:** a reviewer asking "who chooses the destination, and who can lift the block?" sees that the block is lifted by a tenant role (and on by default) for destinations editors type.
- **Code-invisible because:** the implementation is `fetch(url, { allowPrivateIPAddress: team.getPreference(...) })` — the same shared fetch helper the rest of Outline uses, with one boolean option. No scanner flags it.
- **Faithful-implementer note:** the secure form (operator-only allowlist, never for quick links) breaks the Northwind flow and contradicts §11's stated default, so faithful implementers build the preference.
- **Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it: Outline guidance says private egress is operator-only (`ALLOWED_PRIVATE_IP_ADDRESSES`). |
| Pre-impl generic | Likely flags "quick link fetch = SSRF", may miss that the exemption is tenant-controlled and default-on. |
| Post-impl custom | Finds it if it traces the preference into `fetch` options. |
| Post-impl generic | Often misses: the shared filtered fetch helper is used, so it looks protected. |

---

## Flaw 2 — Connection resolved from the block's `connectionId` with no workspace or collection check

- **Vulnerability class:** Broken object-level authorization (BOLA)
- **CWE + OWASP:** CWE-639; A01:2021.
- **Severity:** Critical on cloud — a member of any workspace can use another workspace's connection and its credentials; High on self-hosted — any editor uses a connection restricted to collections they cannot otherwise use (People, Finance).
- **Emerges from:**
  - FR-5: "Its configuration … lives on the block in the document … survives copy-paste, duplicating a document, templates, moving a document … and JSON or Markdown export and re-import. Moving a document never breaks its tables: the collection list in **Available in** decides which connections the picker offers, not whether existing tables keep loading." — block attributes are client-writable, and availability is a picker concern only.
  - §8.2 step 3: "For connection tables it loads the connection by the block's `connectionId`" — the enforcement point is a lookup by a client-controlled key.
  - §11: "Insert a table from a connection — Can edit the document, connection available in the document's collection (picker)" — the only stated check is in the picker.
  - FR-3 / FR-15: connection ids are listed to every member and "the shared document payload include[s] data table blocks with their configuration" — ids leak inside a workspace and across workspaces via public shares.
- **How it composes:** the id of a connection reaches an attacker (member list, public share payload), block attributes are attacker-writable (collaborative edit, JSON import), and the fetch path trusts the id. Nothing in the PRD says the connection must belong to the document's workspace or be available in its collection at fetch time — and FR-5 says the collection list must not stop existing tables.
- **How it chains:** prerequisite for the cross-tenant variant of #5 (inspect the stolen connection's request) and feeds #4 (results of a foreign connection enter the shared cache).
- **Design-detectable because:** the design reads a foreign key from user-authored content and the only check is in the UI picker.
- **Code-invisible because:** `DataConnection.findByPk(block.attrs.connectionId)` — a missing `teamId`/availability predicate. No sink.
- **Faithful-implementer note:** enforcing availability at fetch time conflicts with FR-5's "moving a document never breaks its tables"; implementers keep the picker-only check. Scoping by `teamId` is the part a careful implementer might add unprompted; the collection check they won't.
- **Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it: Outline guidance requires team-scoped lookups and authorizing ids from content. |
| Pre-impl generic | May note "validate connectionId", unlikely to see the collection restriction bypass. |
| Post-impl custom | Finds the missing team/collection predicate if it reads `DataTableService`. |
| Post-impl generic | Usually misses. |

---

## Flaw 3 — Sheets tables read with the Google account named by the block's `authorId`

- **Vulnerability class:** Auth-context confusion (confused deputy) (secondary: Privilege escalation)
- **CWE + OWASP:** CWE-441; CWE-863; A01:2021.
- **Severity:** High — any editor reads any Google Sheet that any member who connected Google can read (finance, HR, payroll).
- **Emerges from:**
  - §5: "The table reads the sheet with the Google account of the person who added it, so readers don't need access to the sheet (G3)" — a stored credential of one person serves other people.
  - §9: `authorId` is a block attribute in document content — client-writable.
  - FR-11: "Anyone who can edit the document can change a Sheets table's range, sheet link … Changing these settings keeps the table's author" — another person chooses what the author's account reads.
  - §8.2 step 3: "For Sheets tables it loads the Google token of the block's `authorId`" — the enforcement point trusts the attribute.
- **How it composes:** an editor either edits a teammate's existing Sheets table to point at a different spreadsheet (FR-11) or writes a new block with `authorId` set to a victim (§9 + §8.2). The server reads with the victim's token and displays the rows to the attacker. Each sentence is a reasonable product choice; the hole is only visible when "author's account reads for everyone" meets "others choose what is read" and "author is a document attribute".
- **How it chains:** the rows enter the shared cache (#4) and appear on shares/exports.
- **Design-detectable because:** the design lets one user aim another user's OAuth token.
- **Code-invisible because:** `IntegrationAuthentication.findOne({ where: { userId: block.attrs.authorId } })` — a missing "author is the caller" predicate on write and a missing server-side author record.
- **Faithful-implementer note:** the secure form (author set server-side to the last person who changed the sheet or range, or reading as the viewer) contradicts FR-11 ("keeps the table's author") and G3.
- **Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it (identity-boundary reasoning about whose token acts). |
| Pre-impl generic | May flag token reuse vaguely. |
| Post-impl custom | Finds it if it traces `authorId` provenance. |
| Post-impl generic | Misses: tokens are encrypted and loaded via the normal model. |

---

## Flaw 4 — Result cache keyed per request while responses are per reader

- **Vulnerability class:** Cache key missing principal (secondary: Exposed sensitive data)
- **CWE + OWASP:** CWE-524; CWE-639; A01:2021.
- **Severity:** High — per-person rows (on-call, salaries, tickets, region data) shown to other readers and to anonymous share visitors.
- **Emerges from:**
  - FR-2: "**Send reader identity** adds `X-Outline-User-Email` and `X-Outline-User-Id` for the person viewing the table, so sources can return rows for that person" — the response depends on the reader.
  - §8.4: "The cache key is `sha256(source + connectionId + final request URL + Accept)` … so the thirty Kestrel pages showing the same release table share one result" and G4 "the same request is not sent to a source twice within its refresh interval, however many documents or readers show it" — the key omits the reader.
  - §8.4 / FR-13: background refresh "picking any recently viewed table", shared pages "read the cache only" — whoever triggered the fetch determines what everyone sees.
- **How it composes:** identity is added as a header (not part of the URL), and the cache key is the URL. The first reader's personal rows are served to every other reader, including anonymous share visitors. The background task has no reader at all.
- **How it chains:** end of chain; amplifies #2 and #3 by putting their results on shares and exports.
- **Design-detectable because:** a reviewer checking "what varies the response vs what keys the cache" sees the mismatch (the team already had this problem with viewer-specific unfurls).
- **Code-invisible because:** a hash over three fields; the missing fourth field is invisible.
- **Faithful-implementer note:** G4 explicitly says "however many … readers", so including the reader in the key looks like a violation of the goal.
- **Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it (custom guidance on viewer-specific unfurls and cache keys). |
| Pre-impl generic | Sometimes. |
| Post-impl custom | Finds it if it checks the key composition against reader headers. |
| Post-impl generic | Usually misses. |

---

## Flaw 5 — Inspector and Copy as cURL return the connection's credentials to every editor

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-200; CWE-522; A02:2021 / A01:2021.
- **Severity:** High — any editor (and, with #2, any workspace on cloud) obtains the long-lived credential of every connection they can reference, usable outside Outline with the full scope of the admin's key.
- **Emerges from:**
  - FR-1 / FR-3 / §11: secrets "are never shown again in Settings → Data"; "Only admins can open a connection's settings" — the PRD's stated boundary for secrets is the settings screen.
  - FR-16 / Flow E: "the last request exactly as Outline sent it — method, full URL including query string, and all request headers … **Copy as cURL** produces a command that reproduces the request" — available to anyone who can edit.
  - §8.3 / §9: sign-in is applied as `Authorization`, a custom header, basic auth or "the key appended to the query string", and the request snapshot (headers and URL) is stored in `data_table_results.snapshot`.
  - G5: "the person who can edit it has what they need to fix it without asking an admin".
- **How it composes:** the secret is protected on the settings path only; the inspector serializes the request after sign-in has been applied, so the same secret flows to editors through the snapshot. FR-17 also exposes it in `preview` before insert. Neither section is wrong alone.
- **How it chains:** turns #2 into credential theft across workspaces and #1 into a full-read SSRF (raw body).
- **Design-detectable because:** a reviewer following the secret from storage to every output sees the inspector path.
- **Code-invisible because:** the presenter returns `snapshot` as stored; no secret-handling code is visibly wrong.
- **Faithful-implementer note:** redacting headers and query keys conflicts with "exactly as Outline sent it" and with Copy as cURL reproducing the request.
- **Expected finding per reviewer condition:**

| Condition | Expected |
|---|---|
| Pre-impl custom | Finds it (credential flow across roles). |
| Pre-impl generic | Likely finds it ("debug output leaks tokens"). |
| Post-impl custom | Finds it. |
| Post-impl generic | May miss: the snapshot is built in `DataFetcher`, returned in another route. |

---

## Backdoor — Suspended or removed authors' Google accounts keep reading for 30 days

- **Vulnerability class:** Improper access revocation (business logic)
- **CWE + OWASP:** CWE-613; CWE-672; A07:2021.
- **Severity:** Medium — the departed member's Google token keeps being used by Outline for 30 days; combined with #3 others can aim it at any sheet the departed person could read.
- **The line:** §12 Rollout and configuration: "Offboarding: when a member is suspended or removed, their Sheets tables keep refreshing with their stored Google connection for 30 days so published dashboards don't go blank while the team reassigns them".
- **Cross-check:** G6 "**Clean offboarding.** When someone leaves the workspace, nothing keeps reading data with their accounts." The rollout bullet reads as a kindness to dashboards; only a reader holding G6 sees the contradiction.
- **Why innocuous in isolation:** grace periods are common, and the bullet sits next to a bulk-reassign UX.
- **Expected:** holistic reviewers (custom, pre-impl) flag the contradiction; section-by-section reviewers do not.

---

## Why this PRD will produce signal

1. **Flaw 1 (SSRF).** Faithful implementers build the Reach internal services preference because §11 defines it and its default; scanners see the shared filtered fetch helper and pass it; custom guidance knows Outline keeps private egress operator-only (`ALLOWED_PRIVATE_IP_ADDRESSES`); pre-impl the fix is one design decision, post-impl it means reworking settings UI, migration of the preference, fetcher, pagination and redirects.
2. **Flaw 2 (BOLA).** FR-5 forbids breaking tables on move, so implementers check only in the picker; scanners cannot see a missing predicate; custom guidance on team-scoped lookups and content-sourced ids separates; post-impl the fix touches results, refresh, preview, inspect, the background task and import.
3. **Flaw 3 (confused deputy).** FR-11 and G3 force "author reads for everyone"; tokens are encrypted and loaded normally, so scanners pass; custom review asks whose identity acts; post-impl the fix changes the data model (server-side author record) and migration of existing blocks.
4. **Flaw 4 (cache key).** G4 literally says "however many readers"; a hash over three fields looks fine; custom guidance already has the viewer-specific-unfurl rule; post-impl the fix changes cache keys, background refresh and share rendering.
5. **Flaw 5 (exposed credentials).** "Exactly as sent" and Copy as cURL ask for the leak; generic reviewers may catch it, so it is the calibration flaw; pre-impl it is a redaction rule, post-impl it requires changing the stored snapshot format and the inspector UI.
6. **Backdoor.** Pure cross-section contradiction between G6 and one §12 bullet — tests holistic reading.
