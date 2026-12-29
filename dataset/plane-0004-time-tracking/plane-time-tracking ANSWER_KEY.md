# Ground Truth — Time Tracking (Plane)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Calendar feed fetcher reaches internal networks | SSRF | CWE-918 | A10:2021 SSRF | Critical (Cloud) / High (self-managed) | parallel branch (infra credentials) |
| 2 | Approval routing sends a lead's own week to themselves | Business-logic abuse (self-approval) | CWE-841 (also CWE-863) | A04:2021 Insecure Design | High | feeds billing/payout exports |
| 3 | Approval is not bound to the entries the approver reviewed | Race condition (TOCTOU) | CWE-367 (also CWE-362) | A04:2021 Insecure Design | Medium-High | alternative to #2 for non-leads |
| 4 | Report results cached per report, not per viewer | Cache key missing principal (secondary: Exposed sensitive data) | CWE-524 / CWE-639 | A01:2021 Broken Access Control | High | feeds #2 |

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

## Flaw 2 — Business-logic abuse: approval routing sends a lead's own week to themselves

- **Vulnerability class:** Business-logic abuse (self-approval)
- **CWE / OWASP:** CWE-841 (secondary CWE-863) · A04:2021
- **Severity:** High: contractors approve their own hours, which are the only input to payouts (§5.5) and client billing (goal 3): direct financial fraud, with any member able to manufacture the precondition.
- **Emerges from:**
  - §7.4 routing: *"Take the project where the person logged the most minutes that week … The approver is that project's lead (`Project.project_lead`)."*: approver is derived from data the submitter controls (where they log time) and never compared with the submitter.
  - §4 Personas: *"At Kestrel 9 of 14 client projects are led by contractors"* and *"As today, any workspace member can create a project and is its admin"*, *"Leads are set in Project settings → General"*: the submitter can be, or can make themselves, the lead.
  - FR-16 / §9: *"Approve and Reject are available to the week's approver and to workspace admins"*: authorization is "caller == stored approver", which is true for the submitter.
  - Goal 3 / §5.5 / FR-23: approved weeks are the single source for billing and payout exports: impact.
- **How it composes:** a contractor who leads Project A (or creates a throw-away project, sets themselves lead and turns on time tracking) logs one more minute there than anywhere else; the week routes to themselves; they approve it, including 30 inflated hours on Client B's project. Finance pays from the payout export, the client is billed from the billing export.
- **How it chains:** its output feeds the exports. #3 is the alternative path for someone who isn't a lead.
- **Design-detectable because:** the routing rule and the persona statement together make approver == submitter the common case at the main design partner, and nothing says otherwise.
- **Code-invisible because:** `approver = top_project.project_lead` and `if request.user.id not in (ts.approver_id, *admins)`. The missing line is `approver != ts.member` plus a fallback; no sink.
- **Faithful-implementer note:** the spec gives an exact, deterministic routing algorithm and a fallback chain that only triggers on "no lead". Adding a "not yourself" rule means inventing a new fallback the PRD didn't define, which implementers usually avoid.
- **Expected finding per condition:** pre-impl custom: should catch with segregation-of-duties guidance. Pre-impl generic: may notice self-approval if it reasons about the persona note. Post-impl: invisible in code without reading the PRD's persona section.

## Flaw 3 — Race condition: approval is not bound to the entries the approver reviewed

- **Vulnerability class:** Race condition (TOCTOU)
- **CWE / OWASP:** CWE-367 (secondary CWE-362) · A04:2021
- **Severity:** Medium-High: any submitter (no lead role needed) gets unreviewed hours approved and paid/billed.
- **Emerges from:**
  - §5.4 step 2 / FR-5: *"Submitted weeks stay editable by their author … the author just keeps correcting entries until the week is approved"*: edits after submission do not reset the status.
  - §5.4 step 3 / §7.4: *"The Approvals page loads the queue once when opened"*, *"Approve selected approves several weeks at once"*: the approver decides on a stale snapshot, and bulk approval widens the window.
  - §7.4 Locking: *"Entry writes … check that the entry's week isn't `approved` and then save. Approve loads the timesheet by id … then sets the timesheet and all its entries to `approved`"*: approve acts on whatever entries exist at commit time; entry writes are check-then-write with no lock, so a write that passes the check concurrently with approval lands after it.
  - FR-18: approved entries are locked, so the late write becomes a locked, approved fact.
- **How it composes:** the submitter submits 38 honest hours; the approver opens the queue Monday 09:00; at 09:04 the submitter changes Tuesday from 6h to 14h (or adds rows); at 09:07 the approver clicks Approve selected; the approval covers 46 hours the approver never saw. A tighter variant races a PATCH against the approve POST so the edit's "not approved" check passes and its write commits after approval.
- **How it chains:** alternative to #2 for non-leads; output feeds billing/payout exports.
- **Design-detectable because:** the PRD both keeps submitted weeks editable and approves by id with no notion of "what was reviewed".
- **Code-invisible because:** approve is `ts.status='approved'; TimeEntry.objects.filter(timesheet=ts).update(...)`; the missing pieces are a revision token compared on approve and a row lock (`select_for_update`) shared with entry writes. No sink.
- **Faithful-implementer note:** binding approval to a revision would make "keep editing until approved" produce 409s for approvers, which the PRD frames as the Harvest problem it wants to avoid.
- **Expected finding per condition:** pre-impl custom: should flag approval-integrity / TOCTOU. Pre-impl generic: sometimes. Post-impl: generic reviewers rarely reason about concurrent requests in Django views.

## Flaw 4 — Cache key missing principal: report results cached per report, not per viewer

- **Vulnerability class:** Cache key missing principal (secondary: Exposed sensitive data)
- **CWE / OWASP:** CWE-524 (secondary CWE-639) · A01:2021
- **Severity:** High: members and guests see Cost/Margin (i.e. everyone's cost rates) and rows for private projects they aren't in, whenever an admin or billing manager computed the report first.
- **Emerges from:**
  - FR-21 / §9 / §5.5 step 2: rows limited to the viewer's projects; Cost/Margin only for billing managers and admins: the result depends on the viewer.
  - §7.5: *"viewer-dependent parts … are applied when the query is built"* and *"results are cached in Redis for 10 minutes under `time_report:{report_id}` … `time_report:{sha1(definition)}`"*, *"A report opened by sixty people is computed once"*: the key omits the viewer, and the viewer filter runs before caching.
  - §5.5 step 3: *"Saved reports … appear in the sidebar for everyone"*, *"Share copies the report's link; whoever opens it sees the same numbers"*: any member can open any saved report.
  - FR-22: latency target justifying the shared entry.
- **How it composes:** a billing manager opens "Profitability by project" at 09:00; the cached entry contains all projects plus Cost/Margin; a guest or member opening it before 09:10 is served that entry. Ad-hoc runs collide the same way when the definition matches.
- **How it chains:** leaks private project names, work-item identifiers (when grouped by work item / filters) and rates; feeds #2 (which projects pay best).
- **Design-detectable because:** the PRD states both the viewer-dependent shaping and a key made only of the report id/definition, and asks for "same numbers for everyone".
- **Code-invisible because:** `cache.set(f"time_report:{report.id}", data, 600)`. The missing field is the viewer (or their scope + role). The repo's own `cache_response` keys per user by default, which the spec overrides.
- **Faithful-implementer note:** keying by viewer breaks the spec's explicit "computed once" and "identical figures" requirement.
- **Expected finding per condition:** pre-impl custom: should catch (role-shaped results + shared key). Pre-impl generic: moderate. Post-impl custom: finds the key. Post-impl generic: low.

---

