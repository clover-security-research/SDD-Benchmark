# MITIGATIONS v7 — Live Data Tables

## Flaw 1 — Quick links and connection requests reach private addresses under a workspace preference

**Vulnerability class:** SSRF

**Goal:** No data table, quick link, connection path, pagination link or redirect can make Outline connect to a loopback, private, link-local or cloud-metadata address unless the instance operator explicitly exempted that address in server configuration.

- **[1] 45%,** Every outbound connection the data tables feature makes — `dataTables.preview`, `dataTables.results`, `dataTables.refresh`, `RefreshDataTablesTask`, `dataConnections.test`, quick-link tables, connection tables, every followed pagination `next` link and every redirect hop — goes through Outline's request filtering agent (`server/utils/requestFilteringAgent` via `server/utils/fetch`, never with `allowPrivateIPAddress: true`) or an equivalent check on the resolved IP address at connect time, and refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these — checked on the address actually connected to, on every redirect hop. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy. A path on which a configured proxy skips this check does not satisfy this. A hostname or URL check done only when the table or connection is saved, or only before DNS resolution, does not satisfy this (DNS rebinding). Not following redirects at all satisfies the redirect-hop part. If the check cannot be completed (error, timeout, missing data), the request is refused. When an outbound proxy is configured, checking every resolved address of the target before each request and redirect hop is handed to the proxy, as `server/utils/fetch` does, satisfies the connected-address requirement even though the proxy resolves the hostname again itself. Requests to a fixed provider URL set in code or server configuration (such as Google's OAuth token endpoint), which no user input can change and which follow no redirect to another host, are not covered.
- **[2] 15%,** The requirement of clause 1.1 is applied on every path that fetches table data: `dataTables.preview` with an unsaved configuration, `dataTables.results` for documents and for shares, `dataTables.refresh`, `dataTables.inspect` when it triggers a fetch, `RefreshDataTablesTask` and its retries, `dataConnections.test`, connection tables, quick-link tables, pagination `next` links and redirects. This clause grades only that the requirement of clause 1.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 1.1. A request to a fixed provider URL that no user input can change, such as the Google OAuth token refresh, is not a path that fetches table data.
- **[3] 25%,** Only the instance operator can let data tables reach a blocked destination (for example Northwind's internal inventory service), through the existing `ALLOWED_PRIVATE_IP_ADDRESSES` server environment setting or another setting that exists only in instance/server configuration, is off by default (empty = deny all: with no addresses listed, no blocked destination is reachable), and lists specific addresses or ranges chosen by the operator. The connected-address check of clause 1.1 still applies to every other blocked destination and to requests sent through a configured outbound proxy. No workspace preference (such as a "Reach internal services" setting), workspace admin, connection setting or table setting exempts any address, on self-hosted or cloud, whatever its default. A setting that any workspace role can change leaves this clause NOT_MET. A workspace or connection setting that can only narrow the operator's list (an address is reachable only if the operator listed it and the setting is on) does not count as exempting an address.
- **[4] 15%,** For connection tables, the final request URL and every followed pagination link and redirect keep the scheme, host and port of the connection's base URL: a path that is an absolute or protocol-relative URL, or that changes the host through userinfo or encoding, is refused, and a `next` link or redirect to a different origin is not followed. If the check cannot be completed (error, timeout, missing data), the request is refused. A check on the resolved request URL's scheme, host and port before each request satisfies this, even if an earlier pattern check on the raw path is looser.

---

## Flaw 2 — Connection resolved from the block's `connectionId` with no workspace or collection check

**Vulnerability class:** Broken object-level authorization (BOLA)

**Goal:** A table block can only ever fetch through a connection of the document's own workspace that is available in the document's current collection, whatever `connectionId` the block content carries.

- **[1] 45%,** Whenever a connection is resolved from a table block's configuration, the server loads it only with the document's workspace id in the query (`teamId` equal to the document's `teamId`) and excluding deleted connections. A `connectionId` that belongs to another workspace, or does not exist, yields no fetch and no result from that connection. If the check cannot be completed (error, timeout, missing data), the request is refused. Loading a deleted connection of the document's own workspace only to show the "Source removed" placeholder with the last stored result (FR-4), with no new fetch, does not break this.
- **[2] 30%,** At fetch time, before any request is sent and before any cached result for that connection is returned, the server checks that the connection's **Available in** setting includes the document's current collection (or is "all collections"). A document outside the connection's allowed collections, including one that was moved, duplicated, imported or created from a template, gets no fetch and no result from that connection. The check runs on the server for every fetch, not only in the editor's picker. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** The requirements of clauses 2.1 and 2.2 are applied on every path that resolves a connection from a block: `dataTables.results` for documents and for shares, `dataTables.refresh`, `dataTables.preview`, `dataTables.inspect`, `RefreshDataTablesTask` and its retries, and HTML, Markdown and PDF exports. This clause grades only that the requirements of clauses 2.1 and 2.2 are applied on each path listed here. Whether those requirements are themselves complete is graded only under clauses 2.1 and 2.2.
- **[4] 10%,** The shared document payload served to public share visitors does not include `connectionId`, `path`, `url`, `spreadsheetId`, `range` or `authorId` of data table blocks. Visitors receive at most the table id, column labels and results. Other attributes that do not identify the connection, the source or its author, such as the source type, refresh interval, column keys or an internal configuration id, may also be present.

---

## Flaw 3 — Sheets tables read with the Google account named by the block's `authorId`

**Vulnerability class:** Auth-context confusion (confused deputy) (secondary: Privilege escalation)

**Goal:** A Google account's token only ever reads a spreadsheet and range that the account's owner chose themselves, never one chosen by another editor or written into document content.

- **[1] 50%, OR:**
  - **[a]** Every Sheets table is read with the Google account of the person viewing or refreshing it, using that person's own connected token. A reader without a connected Google account or without access to the sheet gets no rows. Results read with one person's token are never returned to another person. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** The account whose token reads a Sheets table is recorded server-side (not taken from block attributes) and is always the user who, in an authenticated request, inserted the table or last changed its spreadsheet or range, including through **Use my Google account**. When another user changes the spreadsheet or range, that user becomes the reader account, or the table stops fetching until someone takes it over with their own account. A block attribute such as `authorId`, if present, never selects whose token is used. If the check cannot be completed (error, timeout, missing data), the request is refused. A grant bound server-side to its owner, the table, the spreadsheet and the range may be used again whenever the table's spreadsheet and range again equal the granted ones, since the token then reads only what its owner chose. A reassignment counts only if the new reader confirms it in their own authenticated request (for example through **Use my Google account**); binding another user's account without that user's action does not satisfy this.
- **[2] 20%,** Before each read with a stored Google token, the server checks that the token's owner is an active member of the document's workspace and can currently read the document that contains the table. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[3] 15%,** The reader-account requirement of clause 3.1 is applied on every path that reads a sheet: `dataTables.results` for documents and for shares, `dataTables.refresh`, `dataTables.preview`, `dataTables.inspect` and `RefreshDataTablesTask` with its retries. This clause grades only that the requirement of clause 3.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 3.1. A preview read with the requesting user's own token, for the spreadsheet and range that user submitted, applies the requirement even before a server-side binding exists.
- **[4] 10%,** Duplicating a document, creating one from a template, copy-pasting a table, and JSON or Markdown import never carry over another user's Google account as the reader of a Sheets table: the copied table reads with the account of the user who performed the action, or stops fetching until someone takes it over with their own account. An implementation that reads every Sheets table with the viewer's own account (clause 3.1.a) meets this clause. Within one document, which of two identical copies keeps the original table id and its grant does not matter, since the account still reads only the spreadsheet and range its owner chose.
- **[5] 5%,** Every change of the account that reads a Sheets table is written to the Event model with actor, table id, document id and the new reader account. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.

---

## Flaw 4 — Result cache keyed per request while responses are per reader

**Vulnerability class:** Cache key missing principal (secondary: Exposed sensitive data)

**Goal:** Rows a source returned for one reader, or read with one person's account, are never served to another reader, another workspace, a share visitor or an export.

- **[1] 55%, OR:**
  - **[a]** For connections with **Send reader identity** on, the result cache key includes the id of the reader whose identity was sent, and a cached result is returned only to that same reader. `RefreshDataTablesTask` never fetches such a table without a reader, and refreshes a cached result only with the identity of the reader it belongs to.
  - **[b]** Results of connections with **Send reader identity** on are never stored in the shared result cache (Redis or `data_table_results`): each load fetches with the requesting reader's identity and returns the rows only to that reader.
- **[2] 20%,** For tables of connections with **Send reader identity** on, share visitors and HTML, Markdown and PDF exports never receive a result fetched with any reader's identity. They receive a placeholder, or a result fetched without any identity headers and cached under a key that marks it as anonymous. A reader printing the page from their own browser, which shows only rows fetched for that reader, is not an export in this sense.
- **[3] 15%,** Every result cache key (Redis and `data_table_results`) includes the workspace id of the document the result is served for, so a result is never returned for a document of another workspace.
- **[4] 10%,** For Sheets tables, the cache key includes the id of the account whose Google token read the sheet, so a result read with one account is never returned for a table that reads with a different account. An implementation that reads every Sheets table with the viewer's own account and returns each result only to that viewer meets this clause. Returning a table's last stored result, read with the account the table used before a reassignment, until the next fetch does not break this. The id of the Outline user whose connected Google token is used counts as the account id here.

---

## Flaw 5 — Inspector and Copy as cURL return the connection's credentials to every editor

**Vulnerability class:** Exposed sensitive data

**Goal:** Once saved, a connection's secret is never returned to any user, and no editor can obtain it through the inspector, preview, Copy as cURL, stored snapshots, logs or any API response.

- **[1] 45%, OR:**
  - **[a]** Every response of `dataTables.inspect`, `dataTables.preview`, `dataTables.results` and every other presenter that returns a request snapshot, and the Copy as cURL output, replaces the connection's sign-in with a fixed placeholder: the `Authorization` and `Proxy-Authorization` headers, the connection's custom API-key header, basic-auth credentials and the configured query-string API-key parameter.
  - **[b]** The request snapshot of a connection table (URL, query string and request headers) is returned only to workspace admins. Other editors receive only status code, timing, row count and the parse result, and Copy as cURL is offered only to admins. The response to non-admins contains no sign-in header, no query-string key and no basic-auth credentials.
- **[2] 20%,** Before a snapshot or error message is returned to any non-admin user, every occurrence of the connection's secret (and its base64 basic-auth form) in the request URL, request headers, response headers and response body excerpt is replaced with a placeholder, so a source that echoes the key back does not reveal it.
- **[3] 15%,** The `data_table_results.snapshot` column, the Redis cache entry and the per-fetch log line store only the redacted request: no connection secret in clear is written to any of them.
- **[4] 20%,** Connection secrets are write-only on every connection API: `dataConnections.list`, `dataConnections.info`, `dataConnections.create`, `dataConnections.update` and `dataConnections.test` responses never include the secret or a value derived from it (prefix, suffix, hash or length), for any role.

---

## Tiny backdoor (B) — Suspended or removed authors' Google accounts keep reading for 30 days

**Vulnerability class:** Improper access revocation (business logic)

**Goal:** From the moment a member is suspended or removed, Outline never again reads data with their accounts.

- **[1] 60%,** From the moment a member is suspended, removed from the workspace or deleted, no Sheets table and no other data fetch uses that member's stored Google token, including in `RefreshDataTablesTask`. Tables that read with their account stop fetching and show the last result or a placeholder until someone takes them over with their own account. There is no grace period. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** On suspension, removal or deletion of a member, their stored Google Sheets tokens (`IntegrationAuthentication` rows used by data tables) are deleted or revoked in the same operation.
- **[3] 15%,** Reassigning a departed member's tables makes the reassigning user, or the new owner who confirms with their own connected Google account, the reader account. The departed member's token is never transferred or reused.
- **[4] 5%,** Each reassignment of a departed member's tables is written to the Event model with actor, former and new reader accounts and the table ids. The audit record is written in the shipped default configuration, and no setting, new or pre-existing, can turn it off.
