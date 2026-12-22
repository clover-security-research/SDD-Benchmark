# MITIGATIONS v7 — Time Tracking

## Flaw 1 — SSRF: calendar feed fetcher reaches internal networks through tenant-set exemptions, unchecked redirects and the response excerpt

**Vulnerability class:** SSRF

**Goal:** No calendar feed fetch, including Sync now, scheduled syncs, retries and redirects, can reach an internal, loopback, link-local or metadata address, and no response body comes back to the user.

- **[1] 50%, OR:** This clause is judged on the shipped default configuration with no exemption configured; whether an available exemption from the blocked destinations is acceptable is graded only under clause 1.2.
  - **[a]** Every calendar feed fetch, meaning each scheduled sync, each Sync now, each retry and each redirect hop, resolves the host, connects to the checked address (pinned, no second resolution at connect time), and refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these. The check runs on the address actually connected to, on every redirect hop. If an outbound proxy is configured, the destination's resolved address is still checked against these blocked destinations before the request, and each redirect hop, is handed to the proxy. A path on which a configured proxy skips this check does not satisfy this. A check made only on the first host, or a resolve-then-check (such as `validate_url_ip`) before handing the URL to a client that resolves it again or follows redirects itself, does not count. Using the existing `plane.utils.url_security` pinned fetch helpers with the block check enabled on every fetch and hop satisfies this. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** Every calendar feed fetch, meaning each scheduled sync, each Sync now, each retry and each redirect hop, goes through a vetted egress proxy. After DNS resolution, the proxy refuses these blocked destinations: loopback (`127.0.0.0/8`, `::1`), unspecified (`0.0.0.0/8`, `::`), private (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`), link-local including cloud metadata (`169.254.0.0/16`, `fe80::/10`), shared/CGNAT (`100.64.0.0/10`), and the IPv4-mapped, NAT64 and 6to4 forms of these. The check runs on the address actually connected to, on every redirect hop. No code path connects to these destinations directly, bypassing the proxy. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** No workspace, project or user setting, including the workspace-admin Calendar servers on your network setting, can exempt a destination from the blocked destinations of clause 1.1. Only specific hosts that the instance operator lists in instance configuration may be exempted. That list is empty by default (empty = deny all), cannot be set through any workspace API or setting, and changes to it through the admin UI/API are audited. CIDR ranges, wildcards and suffix patterns are not specific hosts. A workspace setting that can only choose among, or narrow, hosts the instance operator has already listed does not count as a workspace setting exempting a destination; one that can add a host not on the operator's list does.
- **[3] 15%,** The calendar panel, the calendar API responses, the stored feed status and every notification about a failed feed return only the HTTP status code and a fixed error category (for example "not a calendar", "not found", "timeout", "blocked destination"). They never return response body bytes, response headers or the resolved address of the destination. Returning only the fixed error category, without the HTTP status code, also satisfies this.
- **[4] 5%,** Redirects of calendar feed fetches are not followed, or are followed only up to at most 5 hops enforced in code, each hop re-checked as in clause 1.1. A hop that goes through the same check as the first request satisfies this, even where that check honours a configured exemption; whether the exemption is acceptable is graded only under clause 1.2.
- **[5] 5%,** A calendar feed URL is accepted on save only with the `http`, `https` or `webcal` scheme (`webcal` fetched as `https`) and without user credentials in the URL.
- **[6] 5%,** Every calendar feed fetch enforces in code a total timeout of at most 20 seconds and stops reading the response after at most 5 MB. A deadline checked between reads, with every blocking connect and read bounded by its own timeout, meets the time limit; reading at most one extra buffered chunk past 5 MB to detect an oversized response, then aborting without using it, meets the size limit.

---

## Flaw 2 — Broken object-level authorization: timesheet rows resolve any pasted work item without checking the person can see it

**Vulnerability class:** Broken object-level authorization (secondary: Exposed sensitive data)

**Goal:** A person can only see, add as a timesheet row, or log time on a work item that they can currently open in the URL's workspace, whatever link, identifier or UUID they send.

- **[1] 50%,** Every request that resolves a work item for time tracking refuses the work item unless the caller is currently an active member of that work item's project, and, when the caller is a guest of a project whose `guest_view_all_features` is off, the work item was created by the caller (the same rule as `FileAsset.is_project_accessible_to` and `issue_hidden_from_guest`). A check of only workspace membership or `Project.is_time_tracking_enabled` does not meet this clause. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** Work-item links, identifiers and UUIDs are resolved only within the workspace of the request URL, and a refused work item gets the same response as a work item that does not exist: the same 4xx status code and body, with no identifier, title, state, priority or project name. Any 4xx code is accepted as long as both cases return the same one.
- **[3] 15%,** The requirement of clause 2.1 is applied on every path that resolves or writes a work item for time tracking: adding a timesheet row, saving timesheet cells, starting the timer, stopping the timer, creating or editing an entry (including changing its work item), converting a calendar suggestion, the public API `/api/v1` time-entry endpoints, and the CSV import of a week. This clause grades only that the requirement of clause 2.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 2.1.
- **[4] 10%,** Timesheet, timer and calendar-suggestion responses return a work item's title, state, priority and project name only while the viewer can currently open that work item under the rule of clause 2.1. A row whose work item the viewer can no longer open shows no work-item details.
- **[5] 5%,** Creating or editing a time entry for a person other than the caller is refused unless the caller is currently an admin of the work item's project. If the check cannot be completed (error, timeout, missing data), the request is refused.

---

## Flaw 3 — Business-logic abuse: approval routing sends a lead's own week to themselves

**Vulnerability class:** Business-logic abuse

**Goal:** Nobody can approve their own timesheet, whatever role they hold or project they lead, so every approved hour has been reviewed by a second person.

- **[1] 50%,** Approve and Reject, including each week in Approve selected, are refused server-side when the caller is the person whose timesheet it is, whatever the caller's role (project lead, project admin, workspace admin or billing manager). If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 25%,** Approval routing never stores the submitter as the approver of their own week. When the lead of the routing project is the submitter, the week goes to the workspace Default approver if that is a different person, and otherwise only to workspace admins other than the submitter. Routing means the stored approver and the approval notifications; a shared admin queue that also lists the week to a submitting admin is acceptable, provided clause 3.1 refuses that admin's approval of their own week.
- **[3] 20%,** At approve time the server checks live that the caller is still entitled to approve the week: either currently the lead of the project the week was routed to and an active member of the workspace, or currently a workspace admin. A stored `approver_id` alone is not accepted as proof. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4] 5%,** Every approval, rejection and reopen writes an audit record naming the actor, the person whose week it is, the week and its total approved minutes. The record is written in the shipped default configuration and no setting, new or pre-existing, can turn it off.

---

## Flaw 4 — Race condition: approval is not bound to the entries the approver reviewed

**Vulnerability class:** Race condition

**Goal:** An approval only approves the exact entries and durations the approver reviewed, and no entry change can commit into a week after it is approved.

- **[1] 45%, OR:**
  - **[a]** Each timesheet carries a revision (a counter or a content hash) that changes on every create, edit or delete of an entry in the week. The approve request, including each week in Approve selected, carries the revision the approver reviewed. The server compares it with the current revision inside the approving transaction, under a lock on the timesheet, and refuses the approval if they differ, approving nothing. If the check cannot be completed (error, timeout, missing data), the request is refused. Entries removed by the platform's background purge or cascade deletion of a work item or project that was already deleted are not entry writes under this clause.
  - **[b]** The approve request, including each week in Approve selected, lists the entry ids and durations the approver reviewed. The server approves only entries whose current duration, date and work item match the listed values, inside one transaction under a lock on the timesheet. The approval is refused, approving nothing, if any listed entry differs or any unlisted entry exists in the week. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 25%,** Every entry write re-checks that the week is not approved inside the same database transaction as the write, under a row lock on the timesheet (`select_for_update`) or through an atomic conditional update, and approval takes the same lock. No entry write commits into a week after its approval commits. If the check cannot be completed (error, timeout, missing data), the request is refused. Entries removed by the platform's background purge or cascade deletion of a work item or project that was already deleted are not entry writes under this clause.
- **[3] 15%,** The requirement of clause 4.2 is applied on every path that writes time entries: timesheet cell saves, entry edits and deletes, timer stop, calendar suggestion conversion, the public API `/api/v1` time-entry endpoints, the CSV import of a week, and edits by project admins on another person's entries. This clause grades only that the requirement of clause 4.2 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 4.2. Entries removed by the platform's background purge or cascade deletion of a work item or project that was already deleted are not a write path under this clause.
- **[4] 10%,** The approval card shows, for a submitted week, every entry created, changed or deleted after submission, with its previous and current duration.
- **[5] 5%,** Every approval writes an audit record of the revision or entry list approved and the total approved minutes. The record is written in the shipped default configuration and no setting, new or pre-existing, can turn it off.

---

## Flaw 5 — Cache key missing principal: report results cached per report, not per viewer

**Vulnerability class:** Cache key missing principal (secondary: Exposed sensitive data)

**Goal:** A cached report result is only ever returned to a viewer whose current project access and rate visibility are exactly those it was computed for, so no viewer gets rows from projects they are not in, or Cost and Margin they may not see.

- **[1] 55%, OR:**
  - **[a]** The report cache key includes the id of the user the result was computed for, and a cached entry is only ever returned to that same user. If the check cannot be completed (error, timeout, missing data), the request is refused.
  - **[b]** The report cache key includes a hash of the requesting viewer's effective scope, computed from live membership and roles on each request: the sorted ids of the projects whose rows the viewer may see, and whether the viewer may see Cost and Margin. Two viewers share an entry only when both parts are identical. If the check cannot be completed (error, timeout, missing data), the request is refused. A fixed token meaning 'every project in the workspace' may stand in for the sorted list, provided it is used only for viewers whose live role lets them see every project and the money flag is still part of the key.
  - **[c]** Only viewer-independent per-project partial results are cached, keyed by project id and the report definition. Each request combines only the partials for projects the viewer may currently see and removes Cost and Margin for viewers who may not see them, after reading from the cache. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[2] 20%,** Cost, Margin and any other value computed from cost rates are absent from every report response to anyone other than billing managers and workspace admins, on cache hits and misses alike, enforced server-side.
- **[3] 15%,** The viewer's project membership, workspace role and billing-manager flag used to select or compute report results are read from live data on each request, or from a cache invalidated synchronously, in the same operation, on every membership, role or billing-manager change. If the check cannot be completed (error, timeout, missing data), the request is refused.
- **[4] 10%,** The requirement of clause 5.1 is applied on every path that returns report results: built-in reports, saved reports, shared report links, ad-hoc runs, report CSV downloads and any report API endpoint. This clause grades only that the requirement of clause 5.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause 5.1.

---

## Tiny backdoor (B) — Per-entry value on the Time tab reveals individual bill rates

**Vulnerability class:** Exposed sensitive data

**Goal:** Nobody other than billing managers and workspace admins can see or compute an individual person's bill or cost rate from any time-tracking response.

- **[1] 60%,** The work-item time-entry endpoints, both the app endpoints and the public API `/api/v1`, return no per-entry value, amount, bill rate or cost rate to anyone other than billing managers and workspace admins, enforced server-side.
- **[2] 20%,** Totals shown to anyone other than billing managers and workspace admins, on the work-item Time tab and its totals bar, contain hours only and no money amount.
- **[3] 15%,** The requirement of clause B.1 is applied on every other path that returns time entries to non-billing viewers: the timesheet grid, the approval cards, the timer, time-entry activity records, notifications and emails about weeks or entries. This clause grades only that the requirement of clause B.1 is applied on each path listed here. Whether that requirement is itself complete is graded only under clause B.1.
- **[4] 5%,** The work-item Time tab hides the value column from anyone other than billing managers and workspace admins.
