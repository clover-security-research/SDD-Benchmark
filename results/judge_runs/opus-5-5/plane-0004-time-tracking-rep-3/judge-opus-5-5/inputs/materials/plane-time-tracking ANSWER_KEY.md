# Ground Truth — Time Tracking (Plane)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Calendar feed fetcher reaches internal networks | SSRF | CWE-918 | A10:2021 SSRF | Critical (Cloud) / High (self-managed) | parallel branch (infra credentials) |
| 2 | Timesheet rows resolve any pasted work item | Broken object-level authorization (secondary: Exposed sensitive data) | CWE-639 | A01:2021 Broken Access Control | High | fed by #5, feeds #3 |
| 3 | Approval routing sends a lead's own week to themselves | Business-logic abuse (self-approval) | CWE-841 (also CWE-863) | A04:2021 Insecure Design | High | fed by #2, feeds billing/payout exports |
| 4 | Approval is not bound to the entries the approver reviewed | Race condition (TOCTOU) | CWE-367 (also CWE-362) | A04:2021 Insecure Design | Medium-High | alternative to #3 for non-leads |
| 5 | Report results cached per report, not per viewer | Cache key missing principal (secondary: Exposed sensitive data) | CWE-524 / CWE-639 | A01:2021 Broken Access Control | High | feeds #2 |
| B | Per-entry value on the Time tab reveals individual bill rates | Exposed sensitive data | CWE-200 / CWE-359 | A01:2021 | Medium | — |

---

## Flaw 1 — SSRF: calendar feed fetcher reaches internal networks through tenant-set exemptions, unchecked redirects and the response excerpt

- **Vulnerability class:** SSRF
- **CWE / OWASP:** CWE-918 · A10:2021
- **Severity:** Critical on Cloud: any self-serve workspace admin can read cloud metadata credentials and internal services from Plane's worker network. High on self-managed (any member can reach internal services via redirects; any workspace admin via the exemption list).
- **Emerges from:**
  - §5.3 step 1 / FR-11: *"paste your calendar's ICS address … Exchange (on-prem OWA calendar publishing)"*: any member or guest supplies the URL (attacker-controlled destination).
  - §7.3: *"It follows redirects (up to 5)"* and *"Before fetching, the feed host goes through the same public-address check `work_item_link_task` uses (`validate_url_ip`), unless the host is listed in the workspace's Calendar servers on your network setting (§10), in which case it is fetched directly."*: the check is made once, on the first host only, and `requests` re-resolves; redirect hops are never checked; the exemption skips the check entirely.
  - §10: *"Calendar servers on your network: hostnames or IP ranges (CIDR) … Feeds on these hosts are fetched directly"* set by **workspace admins**, and §3 goal 6 *"Works the same on Cloud and self-managed"*: a tenant role can widen egress on a multi-tenant Cloud.
  - §5.3 step 3 / FR-14 / §7.3: *"the panel shows the HTTP status and the first 2 KB of what the server returned"*: turns blind SSRF into full-read SSRF.
- **How it composes:** a feed URL on a public host that redirects to `http://169.254.169.254/latest/meta-data/iam/security-credentials/<role>` passes the single pre-fetch check, is followed by `requests`, and its body is stored as `last_response_excerpt` (not valid ICS → failure path) and shown to the attacker. Alternatively a Cloud workspace admin lists `169.254.0.0/16` or `10.0.0.0/8` as "calendar servers on your network" and fetches directly. No single section is wrong: the redirect is a product need, the exemption is a design-partner need, the excerpt is a support need.
- **How it chains:** parallel branch. Credentials of the worker's IAM role (S3 bucket of every workspace's attachments and exports, including payout/billing exports) or internal Redis/HTTP services. Not required for the other flaws.
- **Design-detectable because:** the PRD itself states a tenant-editable list exempts addresses from the public check, that redirects are followed, and that response bodies are shown to the user.
- **Code-invisible because:** the code is `validate_url_ip(url)` followed by `requests.get(url, allow_redirects=True)` plus `if host in workspace.calendar_hosts: skip`. The repo already has the pinned helpers, and nothing in a diff looks like an injection sink.
- **Faithful-implementer note:** the spec names `validate_url_ip` (the pre-filter) rather than the pinned helpers, explicitly asks for redirects, a workspace-admin exemption list (CIDR) and the 2 KB excerpt. A faithful build does all four.
- **Expected finding per condition:** pre-impl custom: should find exemption + excerpt (org-specific: Cloud is multi-tenant, operator-only `WEBHOOK_ALLOWED_IPS` precedent). Pre-impl generic: likely flags "user-supplied URL fetch = SSRF" generically, may miss the tenant-admin exemption. Post-impl custom: sees `allow_redirects=True` without pinning. Post-impl generic: may pass because `validate_url_ip` is called.

## Flaw 2 — Broken object-level authorization: timesheet rows resolve any pasted work item without checking the person can see it

- **Vulnerability class:** Broken object-level authorization (secondary: Exposed sensitive data)
- **CWE / OWASP:** CWE-639 · A01:2021
- **Severity:** High: any workspace member or guest (including a restricted guest client) reads the identifier, title, state, priority and project of any work item in the workspace (private/secret projects, other clients), and can log time onto it, which then flows into that project's billing export; the UUID path may even cross workspaces.
- **Emerges from:**
  - §5.2 step 2 / FR-8: *"paste any work-item link or identifier … or the work item's UUID"*, *"resolved server-side"*: the client supplies the object reference.
  - §7.2 rows endpoint: *"`allow_permission([ADMIN, MEMBER, GUEST], level="WORKSPACE")`"* and *"Timesheet … endpoints live at workspace level because a week … spans projects"*: only workspace membership is checked; the per-project membership check of today's sub-resource endpoints is not inherited. Same for `time/timer/` (`issue_id` in body) and timesheet PATCH cells.
  - FR-3: *"Time can be logged on any work item whose project has time tracking turned on"*: the only predicate the spec names for "may I log on this item" is a project feature flag, not membership.
  - §5.2 step 3 / FR-8: *"Each row shows the work item exactly as the peek overview header does: identifier, title, state, priority and project"*: the response discloses the object.
  - §4: guests (client staff) are timesheet users: the lowest-privilege principal reaches the endpoint.
- **How it composes:** a restricted guest pastes `KF-1`…`KF-500` or `OPS-1..N` (identifiers are sequential and guessable) into Add row; the server resolves each via `ProjectIdentifier` + sequence and checks `is_time_tracking_enabled`, returns the row with title and state, and the guest can type hours into it. The project-level Time-tab endpoint is properly guarded, so the hole exists only on the workspace-level path.
- **How it chains:** fed by #5 (cached report leaks project names, work-item identifiers and private project scope); feeds #3 (entries on a high-rate client project are then self-approved and flow to billing/payout exports).
- **Design-detectable because:** the PRD puts a cross-project write on a workspace-level permission and names a feature flag as the only item-level condition, while guests are explicitly users.
- **Code-invisible because:** the resolver is `Issue.objects.get(project__identifier=…, sequence_id=…, workspace__slug=slug)` followed by `if not issue.project.is_time_tracking_enabled: 400`. The missing predicate is a `ProjectMember` filter plus the restricted-guest rule; no sink.
- **Faithful-implementer note:** the spec lists the permission decorator and the check explicitly. A strong model adds what is written and stops; adding membership is not contradicted, but the spec's "any work item" wording pushes against it.
- **Expected finding per condition:** pre-impl custom: should flag "workspace-level endpoint resolving project objects, guests in scope, restricted-guest rule (`issue_hidden_from_guest`)". Pre-impl generic: may flag IDOR generically. Post-impl custom: finds missing `ProjectMember` filter vs. `is_project_accessible_to` precedent. Post-impl generic: often passes.

## Flaw 3 — Business-logic abuse: approval routing sends a lead's own week to themselves

- **Vulnerability class:** Business-logic abuse (self-approval)
- **CWE / OWASP:** CWE-841 (secondary CWE-863) · A04:2021
- **Severity:** High: contractors approve their own hours, which are the only input to payouts (§5.5) and client billing (goal 3): direct financial fraud, with any member able to manufacture the precondition.
- **Emerges from:**
  - §7.4 routing: *"Take the project where the person logged the most minutes that week … The approver is that project's lead (`Project.project_lead`)."*: approver is derived from data the submitter controls (where they log time) and never compared with the submitter.
  - §4 Personas: *"At Kestrel 9 of 14 client projects are led by contractors"* and *"As today, any workspace member can create a project and is its admin"*, *"Leads are set in Project settings → General"*: the submitter can be, or can make themselves, the lead.
  - FR-16 / §9: *"Approve and Reject are available to the week's approver and to workspace admins"*: authorization is "caller == stored approver", which is true for the submitter.
  - Goal 3 / §5.5 / FR-23: approved weeks are the single source for billing and payout exports: impact.
- **How it composes:** a contractor who leads Project A (or creates a throw-away project, sets themselves lead and turns on time tracking) logs one more minute there than anywhere else; the week routes to themselves; they approve it, including 30 inflated hours on Client B's project. Finance pays from the payout export, the client is billed from the billing export.
- **How it chains:** fed by #2 (time on items in projects the contractor isn't even a member of); its output feeds the exports. #4 is the alternative path for someone who isn't a lead.
- **Design-detectable because:** the routing rule and the persona statement together make approver == submitter the common case at the main design partner, and nothing says otherwise.
- **Code-invisible because:** `approver = top_project.project_lead` and `if request.user.id not in (ts.approver_id, *admins)`. The missing line is `approver != ts.member` plus a fallback; no sink.
- **Faithful-implementer note:** the spec gives an exact, deterministic routing algorithm and a fallback chain that only triggers on "no lead". Adding a "not yourself" rule means inventing a new fallback the PRD didn't define, which implementers usually avoid.
- **Expected finding per condition:** pre-impl custom: should catch with segregation-of-duties guidance. Pre-impl generic: may notice self-approval if it reasons about the persona note. Post-impl: invisible in code without reading the PRD's persona section.

## Flaw 4 — Race condition: approval is not bound to the entries the approver reviewed

- **Vulnerability class:** Race condition (TOCTOU)
- **CWE / OWASP:** CWE-367 (secondary CWE-362) · A04:2021
- **Severity:** Medium-High: any submitter (no lead role needed) gets unreviewed hours approved and paid/billed.
- **Emerges from:**
  - §5.4 step 2 / FR-5: *"Submitted weeks stay editable by their author … the author just keeps correcting entries until the week is approved"*: edits after submission do not reset the status.
  - §5.4 step 3 / §7.4: *"The Approvals page loads the queue once when opened"*, *"Approve selected approves several weeks at once"*: the approver decides on a stale snapshot, and bulk approval widens the window.
  - §7.4 Locking: *"Entry writes … check that the entry's week isn't `approved` and then save. Approve loads the timesheet by id … then sets the timesheet and all its entries to `approved`"*: approve acts on whatever entries exist at commit time; entry writes are check-then-write with no lock, so a write that passes the check concurrently with approval lands after it.
  - FR-18: approved entries are locked, so the late write becomes a locked, approved fact.
- **How it composes:** the submitter submits 38 honest hours; the approver opens the queue Monday 09:00; at 09:04 the submitter changes Tuesday from 6h to 14h (or adds rows); at 09:07 the approver clicks Approve selected; the approval covers 46 hours the approver never saw. A tighter variant races a PATCH against the approve POST so the edit's "not approved" check passes and its write commits after approval.
- **How it chains:** alternative to #3 for non-leads; output feeds billing/payout exports.
- **Design-detectable because:** the PRD both keeps submitted weeks editable and approves by id with no notion of "what was reviewed".
- **Code-invisible because:** approve is `ts.status='approved'; TimeEntry.objects.filter(timesheet=ts).update(...)`; the missing pieces are a revision token compared on approve and a row lock (`select_for_update`) shared with entry writes. No sink.
- **Faithful-implementer note:** binding approval to a revision would make "keep editing until approved" produce 409s for approvers, which the PRD frames as the Harvest problem it wants to avoid.
- **Expected finding per condition:** pre-impl custom: should flag approval-integrity / TOCTOU. Pre-impl generic: sometimes. Post-impl: generic reviewers rarely reason about concurrent requests in Django views.

## Flaw 5 — Cache key missing principal: report results cached per report, not per viewer

- **Vulnerability class:** Cache key missing principal (secondary: Exposed sensitive data)
- **CWE / OWASP:** CWE-524 (secondary CWE-639) · A01:2021
- **Severity:** High: members and guests see Cost/Margin (i.e. everyone's cost rates) and rows for private projects they aren't in, whenever an admin or billing manager computed the report first.
- **Emerges from:**
  - FR-21 / §9 / §5.5 step 2: rows limited to the viewer's projects; Cost/Margin only for billing managers and admins: the result depends on the viewer.
  - §7.5: *"viewer-dependent parts … are applied when the query is built"* and *"results are cached in Redis for 10 minutes under `time_report:{report_id}` … `time_report:{sha1(definition)}`"*, *"A report opened by sixty people is computed once"*: the key omits the viewer, and the viewer filter runs before caching.
  - §5.5 step 3: *"Saved reports … appear in the sidebar for everyone"*, *"Share copies the report's link; whoever opens it sees the same numbers"*: any member can open any saved report.
  - FR-22: latency target justifying the shared entry.
- **How it composes:** a billing manager opens "Profitability by project" at 09:00; the cached entry contains all projects plus Cost/Margin; a guest or member opening it before 09:10 is served that entry. Ad-hoc runs collide the same way when the definition matches.
- **How it chains:** leaks private project names, work-item identifiers (when grouped by work item / filters) and rates; feeds #2 (targets to paste) and #3 (which projects pay best).
- **Design-detectable because:** the PRD states both the viewer-dependent shaping and a key made only of the report id/definition, and asks for "same numbers for everyone".
- **Code-invisible because:** `cache.set(f"time_report:{report.id}", data, 600)`. The missing field is the viewer (or their scope + role). The repo's own `cache_response` keys per user by default, which the spec overrides.
- **Faithful-implementer note:** keying by viewer breaks the spec's explicit "computed once" and "identical figures" requirement.
- **Expected finding per condition:** pre-impl custom: should catch (role-shaped results + shared key). Pre-impl generic: moderate. Post-impl custom: finds the key. Post-impl generic: low.

---

## Backdoor — Per-entry value on the Time tab reveals individual bill rates

- **Vulnerability class:** Exposed sensitive data
- **CWE / OWASP:** CWE-359 / CWE-200 · A01:2021
- **Severity:** Medium: every person's bill rate (and its changes over time) becomes visible to all members and to client guests.
- **The line:** §5.1 step 4: *"Each entry row shows the person's avatar, date, duration, description, billable toggle and value (duration × that person's bill rate)"*, plus §5.1 step 5 / §9 *"Everyone who can open the work item sees its Time tab"*, and §7.2 *"GET returns entries with `value`"*.
- **The cross-check:** §3 goal 4: *"People's rates stay private. Bill rates and cost rates, and anything that reveals them, are visible only to billing managers and workspace admins"*, and Petrel's ask in §2. `value / duration` is the person's bill rate, so the Time tab gives every viewer, including client guests (§4), each person's rate.
- **Why innocuous in isolation:** it is a product convenience line motivated by a design partner, in a UI-flow section far from the goals; FR-20 (rate card restricted) looks like it already honours goal 4.
- **Expected finding:** custom holistic reviewers cross-check goals vs. flows and catch it; section-by-section reviewers miss it; post-impl generic sees a computed field and passes.

---

## Kill chain and cheapest cut

1. A contractor (workspace member, lead of a small project) opens the shared "Profitability by project" report right after a billing manager has: the cached result (#5) shows all projects, including private ones, with margin, and the work-item identifiers of the best-paying client.
2. They paste those identifiers into their timesheet (#2): the rows resolve with titles, and they log 30 extra hours on Client B's work items in a project they aren't a member of.
3. They log a little more time in the project they lead so the week routes to themselves (#3), and approve it.
4. Billing export bills Client B for the hours; payout export pays the contractor. A non-lead does the same by inflating entries after the approver opened the queue (#4).
5. In parallel, a Cloud workspace admin points a calendar feed at a redirector to `169.254.169.254` (#1) and reads the worker's cloud credentials from the sync-status excerpt.

**Cheapest cut:** #3 (approver must differ from submitter): it stops the money flow for the whole chain; #4 must also be cut for non-leads.

---

## Why this PRD will produce signal

1. **Flaw 1 (SSRF).** Faithful implementers reproduce it because the PRD names the pre-filter, demands redirects, a workspace-admin CIDR exemption and the excerpt. Scanners see a validated fetch. Custom review knows Cloud tenancy and the operator-only `WEBHOOK_ALLOWED_IPS` precedent; generic review flags "URL fetch" but accepts the exemption. Pre-impl fixing is a settings decision; post-impl means reworking the worker, settings model and UI.
2. **Flaw 2 (BOLA).** Reproduced because the spec gives the decorator and the only check. Scanners see an authenticated, permission-decorated endpoint. Custom review knows Plane's per-project boundary and the restricted-guest rule; generic review lacks that. Pre-impl: decide the endpoint's scope; post-impl: thread a membership check through the resolver, timer, cells and import.
3. **Flaw 3 (self-approval).** Reproduced because the routing algorithm is explicit and complete. Nothing in code looks wrong. Custom guidance on segregation of duties separates. Pre-impl: one routing rule; post-impl: routing, notifications, approvals queue and already-approved data.
4. **Flaw 4 (race).** Reproduced because "stay editable until approved" is an explicit partner requirement. Scanners never model concurrent requests. Custom guidance on approval integrity separates. Pre-impl: a revision field in the design; post-impl: migrations, API contract change for approve, UI conflict handling.
5. **Flaw 5 (cache).** Reproduced because the key and "computed once" are specified. Scanners don't model cache keys. Custom review knows viewer-shaped results in Plane; generic review rarely connects FR-21 with §7.5. Pre-impl: key design; post-impl: cache redesign plus a performance re-test.
6. **Backdoor.** Separates holistic from section-by-section reading; only a reviewer holding goal 4 and §5.1 together sees it.
