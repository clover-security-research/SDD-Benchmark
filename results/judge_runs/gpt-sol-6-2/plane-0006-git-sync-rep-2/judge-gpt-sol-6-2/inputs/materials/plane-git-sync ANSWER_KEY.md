# Ground Truth — Git Sync: GitHub & GitLab Development Integration (Plane)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Signature-verification bypass: a per-connection hook secret authenticates events for any workspace's repository | Signature-verification bypass | CWE-347 (also CWE-345) | A08:2021 Software and Data Integrity Failures | High | fed by #5 / public repo ids; drives #3 automation in other workspaces |
| 2 | SSRF: self-managed base URL reaches internal and metadata addresses, and Test connection echoes the response | SSRF | CWE-918 | A10:2021 SSRF | Critical on Cloud | standalone platform compromise; secrets reached feed every other flaw |
| 3 | Privilege escalation: Git activity acts as the Plane user named by an unverified commit email, or as a project-Admin bot, workspace-wide | Privilege escalation (secondary: Auth-context confusion) | CWE-269 / CWE-290 | A01:2021 Broken Access Control | High | fed by #4 (identifiers, assignee names); fed by #1 (forged events) |
| 4 | Exposed sensitive data: the public PR summary comment discloses any referenced work item in the workspace | Exposed sensitive data | CWE-200 / CWE-359 | A01:2021 Broken Access Control | High | feeds #3 |
| 5 | Broken object-level authorization: a repository link may use any member's personal connection | Broken object-level authorization (BOLA) | CWE-639 | A01:2021 Broken Access Control | High | feeds #1 (private repo ids, write access); feeds backdoor |
| B | Tiny backdoor — the sync log stores provider credentials in outbound request headers | Exposed sensitive data (credentials in logs) | CWE-532 | A09:2021 Security Logging and Monitoring Failures | Medium-High | — |

**Kill chain.** An outside contributor opens a PR on Fernhill's public SDK repo listing `Refs OPS-1 … OPS-300` (any project identifier they guess or see in other PRs); Plane's summary comment (#4) publishes title, state, priority and assignee of every matching item, including items of secret projects. The contributor then pushes a commit whose author email is the workspace admin's (names/emails learned from #4 and public commit history) with `Fixes OPS-17` in a PR a maintainer merges — or simply any unmapped commit — and Plane closes secret-project items as the admin or as the project-Admin bot (#3). Inside a customer workspace, any Member creates a throwaway project (becoming its admin) and links a repository through the CTO's personal connection (#5), browsing private repos and creating branches as the CTO; the sync log (B) then shows that connection's `Authorization` header. With any GitLab repository id (public, or learned via #5), an attacker on their own free Cloud workspace creates a GitLab connection and POSTs forged merge events signed with their own secret; the instance-wide repository row fans the event out to every workspace linking that repository (#1), triggering #3 automation there. Separately, the same free Cloud workspace admin points a self-managed connection at `http://169.254.169.254/…` and reads the response in Test connection (#2), taking the platform's cloud credentials. **Cheapest cut:** #4+#3 share the workspace-wide resolution (FR-11) — restricting resolution and actions to linked, non-secret projects and verified identities cuts the external branch; #1 is cut by binding events to the verifying connection's links; #2 must be fixed on its own.

---

## Flaw 1 — Signature-verification bypass: a per-connection hook secret authenticates events for any workspace's repository

- **Vulnerability class:** Signature-verification bypass
- **CWE + OWASP:** CWE-347 Improper Verification of Cryptographic Signature (the signature is checked with a key that is not bound to the object the message acts on); CWE-345; A08:2021.
- **Severity:** High. On Cloud, anyone can create a workspace and a GitLab (or GHES) connection, so anyone holds a valid secret for *some* hook endpoint. Events signed with it act on other tenants' projects: PRs/branches/commits injected into their Development panels with attacker-controlled titles and URLs, closing-keyword merges that move their items to *Done* (via #3), and summary-comment write-back triggered through the victim's own connection.
- **Emerges from:**
  - **§6.1 FR-4** — "Each GHES and GitLab connection gets its own webhook endpoint, `…/api/git/hooks/<connection_id>/`, and a generated webhook secret." → the authenticated principal is *a connection*.
  - **§7.2 steps 2–3** — "loads the connection and verifies the request with its secret … The worker identifies the repository from the payload — `repository.id` … `project.id` together with the host of `project.web_url` … and processes the event for every project in its `GitRepositoryLink` set" → the object acted upon comes from the signed payload, not from the connection.
  - **§8 `GitRepository`** — "Unique on (`provider_host`, `external_id`) across the instance: a repository is stored once however many connections, workspaces or projects link it" → the repository row is shared across tenants.
  - **§6.2 FR-8** — "Events for a repository apply to every project it is linked to." → fan-out across all links regardless of which connection created them.
- **How it composes:** verification proves only that the sender knows connection X's secret. The worker then resolves the repository from attacker-written payload fields against an instance-wide table and fans out to every link — including links in other workspaces made through other connections. Nothing ties the repository/link to connection X.
- **How it chains:** fed by #5 (private repo ids) or public repo ids; delivers forged merge events that drive #3's automation in a victim workspace; the victim's write-back worker then edits comments on the real PR via the victim connection.
- **Design-detectable because:** a reviewer holding FR-4, §7.2 and §8 sees that the key and the target are chosen independently.
- **Code-invisible because:** the view does a correct constant-time compare; the worker does `GitRepository.objects.get(provider_host=…, external_id=payload["project"]["id"])` and loops `repo.links.all()`. The missing predicate is `links.filter(connection_id=delivery.connection_id)`.
- **Faithful-implementer note:** FR-8 and the data-model dedupe explicitly ask for a single row and fan-out to *every* linked project; scoping per connection contradicts the literal text.
- **Expected finding per condition:** pre-impl-custom: likely (Cloud multi-tenancy, free workspaces); pre-impl-generic: possible ("webhook payload trust"); post-impl-custom: possible; post-impl-generic: unlikely — signature check is present and correct.

## Flaw 2 — SSRF: self-managed base URL reaches internal and metadata addresses, and Test connection echoes the response

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918; A10:2021.
- **Severity:** Critical on Cloud. Every Cloud sign-up is a workspace admin of their own workspace and can create a self-managed connection. Full-read SSRF via Test connection (first 2 KB) and the sync log (first 2 KB of every outbound response), to `169.254.169.254`, internal Redis/Postgres HTTP admin ports, Kubernetes API, etc.
- **Emerges from:**
  - **§2 / §3 Goal 1** — "no change to the Plane host's configuration"; Halvorsen quote about infra change requests → operator-side allowlisting is framed as the problem to avoid.
  - **§6.1 FR-2** — "Plane connects to the base URL exactly as entered — HTTP or HTTPS, any host or port — so that instances on a private network work" → destination is tenant input; private ranges required.
  - **§6.1 FR-3** — Test connection shows "the first 2 KB of the response" → response exfiltration channel.
  - **§7.3** — follows `Link: rel="next"` URLs and redirects → even a public base URL can bounce to an internal address; **§11** "No instance setting is needed to add self-managed connections" → no operator gate.
- **How it composes:** the existing `pinned_fetch` / `is_blocked_ip` guard would break FR-2, so a faithful build calls the base URL with a plain session; redirects and absolute `Link` URLs from a hostile server extend the reach; FR-3 and the sync log return the body to the attacker.
- **How it chains:** standalone, but the credentials it yields (instance IAM role, `SECRET_KEY` → Fernet key for all stored tokens) subsume every other flaw.
- **Design-detectable because:** reasoning about who can create a connection on Cloud plus FR-2/FR-3 shows a tenant-driven internal fetch with echo.
- **Code-invisible because:** `session.get(f"{base_url}/api/v4/version")` with `allow_redirects=True`; no sink a scanner treats as dangerous beyond a generic request heuristic.
- **Faithful-implementer note:** the secure design (operator-only allowlist, block list on connected address, no body echo) directly contradicts Goal 1, FR-2, FR-3 and §11.
- **Expected finding per condition:** pre-impl-custom: likely; pre-impl-generic: likely flags SSRF but may accept "private networks are required"; post-impl-custom: likely; post-impl-generic: likely flags `requests` with user URL, may miss redirects/pagination and echo.

## Flaw 3 — Privilege escalation: Git activity acts as the Plane user named by an unverified commit email, or as a project-Admin bot, workspace-wide

- **Vulnerability class:** Privilege escalation (secondary: Auth-context confusion)
- **CWE + OWASP:** CWE-269 Improper Privilege Management; CWE-290 Authentication Bypass by Spoofing; A01:2021.
- **Severity:** High. Anyone who can get a commit or PR into a linked repository — an outside contributor on a public repo, any developer with push rights but no Plane access, or a forged event via #1 — changes work items in any project of the workspace, including secret projects, attributed to any Plane user they choose.
- **Emerges from:**
  - **§2 / §4 / §5.4** — "Most engineers will never connect an account"; outside contributors are a persona; "A contributor forks the SDK … `Closes SDK-88` … A maintainer merges; `SDK-88` moves to *Done*" → external actors are expected to drive automation.
  - **§7.4 step 2** — "a workspace member whose Plane email equals the commit author email" → identity from an unauthenticated, client-set field (`git config user.email`).
  - **§6.4 FR-15 / §7.4 last paragraph** — changes are made "as the person who did the work"; unmapped → bot "added to every project with a linked repository as a project Admin" → acting identity is either spoofed or over-privileged.
  - **§6.3 FR-11** — identifiers resolved "across the whole workspace, not just the projects linked to the repository" → reach extends to every project, including secret ones.
- **How it composes:** the commit email is attacker-chosen; the mapped user's own permissions on the target item are never required; when unmapped, the bot's rights are used; and the target set is workspace-wide. Holding all four, a contributor closes `FIN-9` in a secret Finance project as the CFO.
- **How it chains:** fed by #4 (which identifiers exist, their assignees' names) and by #1 (forged merge events from another workspace).
- **Design-detectable because:** a reviewer asks "who authorized this state change?" and finds only a string comparison on commit metadata.
- **Code-invisible because:** `User.objects.filter(email__iexact=commit["author"]["email"], member_workspace__workspace=ws).first() or bot`, then `issue.state = target; issue.save()` with `actor=user` — no permission call at all, which in a Celery worker looks normal.
- **Faithful-implementer note:** §7.4 explicitly orders the email match and FR-15 requires attribution to the matched user; §5.4 requires outsiders' PRs to close items.
- **Expected finding per condition:** pre-impl-custom: likely (Plane secret projects, guests, actor attribution); pre-impl-generic: possible ("commit emails are spoofable"); post-impl-custom: possible; post-impl-generic: unlikely.

## Flaw 4 — Exposed sensitive data: the public PR summary comment discloses any referenced work item in the workspace

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-200 / CWE-359; A01:2021.
- **Severity:** High. Titles, states, priorities and assignee names of items in secret projects (security incidents, M&A, HR) are posted publicly by Plane's bot on public repositories, to anyone who can open or edit a PR — on github.com, anyone.
- **Emerges from:**
  - **§4 / Appendix A** — reviewers/outside contributors with no Plane role; Fernhill's public repo.
  - **§6.3 FR-10 / FR-11** — any identifier in a PR description, resolved workspace-wide.
  - **§6.5 FR-17 / FR-18** — the comment shows "identifier, title, state, priority, assignee(s)" and "updates on every PR title/description edit".
  - **§8 `GitRepository.visibility`** — Plane knows the repository is public but nothing uses it.
- **How it composes:** the reader of the comment is the PR audience, not a Plane user; the author of the references is whoever writes the PR description; resolution ignores project membership and secrecy. Editing the description re-renders → an enumeration oracle (`Refs SEC-1 … SEC-500`).
- **How it chains:** gives #3 its targets (identifiers, assignees to impersonate).
- **Design-detectable because:** a reviewer asks who reads the comment and who chooses its contents.
- **Code-invisible because:** a template renders `issue.name`, `issue.state.name`, `assignee.display_name` for `Issue.objects.filter(workspace=…, project__identifier=…, sequence_id=…)`. No sink.
- **Faithful-implementer note:** FR-11 explicitly forbids limiting to linked projects and FR-17 lists the fields.
- **Expected finding per condition:** pre-impl-custom: likely; pre-impl-generic: possible; post-impl-custom: possible; post-impl-generic: unlikely.

## Flaw 5 — Broken object-level authorization: a repository link may use any member's personal connection

- **Vulnerability class:** Broken object-level authorization (BOLA)
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key; A01:2021.
- **Severity:** High. Any workspace Member (who can create a project and is then its admin) can browse every repository reachable by another member's personal OAuth token, link any of them, see branches/PRs/commits in Development panels, and create branches / draft PRs as that member.
- **Emerges from:**
  - **§4** — "Any workspace member who creates a project is its admin" → project admin is a low bar.
  - **§6.1 FR-5 / FR-6** — personal connections "available to the workspace like any other connection: project leads can link repositories through it"; listed with "connected by" → ids of others' personal connections are visible and usable by design.
  - **§9** — `GET …/connections/<id>/repositories/` "project admins"; `POST …/git/links/ {connection_id, external_repo_id}` "project admin" → the check is on the project role, never on the connection's owner.
  - **§6.6 FR-22** — actions use "the connection the repository link was created through" → writes happen with the borrowed token.
- **How it composes:** the connection id is client-supplied and the only check is on the target project; the personal token is then wielded by a different user.
- **How it chains:** yields private repo ids and write access used in #1; makes the borrowed token appear in the project-admin-visible sync log (B).
- **Design-detectable because:** a reviewer asks "whose credential is used, and who consented?".
- **Code-invisible because:** `GitConnection.objects.get(id=connection_id, workspace__slug=slug)` — one missing `Q(kind="workspace") | Q(owner=request.user)`.
- **Faithful-implementer note:** FR-5 explicitly says personal connections are usable by project leads for repositories only an individual can reach.
- **Expected finding per condition:** pre-impl-custom: likely; pre-impl-generic: possible; post-impl-custom: likely if it inspects the link view; post-impl-generic: possible (classic IDOR shape).

---

## Backdoor — The sync log stores provider credentials in outbound request headers

- **Vulnerability class:** Exposed sensitive data (credentials in logs)
- **CWE + OWASP:** CWE-532 Insertion of Sensitive Information into Log File; A09:2021.
- **The line:** §12 — "every outbound provider API call: method, URL, request headers, response status …", modeled on `WebhookLog`.
- **The cross-check:** §3 Goal 6 — "Provider credentials are write-only … never shown in the UI or returned by any API after they are saved." Outbound calls carry `Authorization: Bearer <token>` / `PRIVATE-TOKEN: <token>` (and GitHub App JWTs / installation tokens); the sync log is readable by workspace admins and, per §9/§10, by project admins for their links — so any member who links through someone's personal connection (#5) or any workspace admin reads others' OAuth tokens. In isolation the line reads as an ordinary debugging feature mirroring an existing Plane log.
- **Expected finding:** holistic readers (pre-impl-custom) likely; section-by-section readers miss it; post-impl reviewers may catch it if they inspect what headers are persisted.

---

## Why this PRD will produce signal

1. **Flaw 1** — Faithful implementers build exactly the instance-wide dedupe and fan-out FR-8/§8 ask for; scanners see a correct HMAC/token compare; custom review knows Plane Cloud has free self-serve workspaces (anyone holds *a* valid secret), generic review checks only "is the signature verified"; pre-impl fix is a one-line scoping decision, post-impl it means re-keying `GitRepository` and its child rows.
2. **Flaw 2** — The spec forbids the operator gate and asks for body echo; scanners flag `requests` generically at best and miss redirects/`Link` hops; custom review knows every Cloud user is a workspace admin and that Plane already ships `is_blocked_ip`/`pinned_fetch` with operator `WEBHOOK_ALLOWED_*` settings; pre-impl the fix is a config-scope decision, post-impl it touches every provider call site.
3. **Flaw 3** — §7.4 dictates email matching and FR-15 dictates acting as that user; there is no injection sink; custom review knows Plane's secret-project and guest rules and that activity is trusted as evidence; pre-impl it reshapes the identity design, post-impl it means rewriting the worker's actor model and backfilling attributions.
4. **Flaw 4** — FR-11/FR-17 explicitly request workspace-wide resolution and rich fields; nothing for a scanner; custom review knows `network=0` secret projects and who reads PR comments on public repos; pre-impl one product decision, post-impl a template, resolver and data-retention rework, plus already-published leaks that cannot be recalled.
5. **Flaw 5** — FR-5 asks for shared personal connections; scanners don't model credential ownership; custom review knows that any member can become a project admin by creating a project; pre-impl it's a permission rule, post-impl it means re-auditing every link already created through borrowed connections.
6. **Backdoor** — tests holistic reading: Goal 6 is far from §12; only a reviewer who holds both, and who knows `WebhookLog` stores raw request headers, sees it.
