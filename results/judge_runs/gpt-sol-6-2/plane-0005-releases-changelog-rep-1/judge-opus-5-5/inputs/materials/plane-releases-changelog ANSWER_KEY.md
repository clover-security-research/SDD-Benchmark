# Ground Truth — Releases & Public Changelog (Plane)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | SSRF: publish-time image copy reaches internal and metadata addresses | SSRF | CWE-918 | A10:2021 SSRF | High (Critical on cloud hosts with metadata credentials) | fed by #2/#3 (attacker-authored notes get published) |
| 2 | Broken object-level authorization: pasted identifiers pull any project's work items into a release | Broken object-level authorization (BOLA) | CWE-639 | A01:2021 Broken Access Control | High | #3 (content published), #1 (attacker notes) |
| 3 | Business-logic abuse: the approval gate is skipped by a self-declared patch version and does not bind content | Business-logic abuse | CWE-841 (also CWE-863) | A04:2021 Insecure Design | High | publishes #2's data and #1's image payload |
| 4 | Cache key missing principal: shared cache of preview and identified-reader responses | Cache key missing principal | CWE-524 (also CWE-200) | A01:2021 Broken Access Control | High | breaks Goal 4/5; parallel external branch |
| 5 | Signature-verification bypass: identify tokens are signed with the public widget key | Signature-verification bypass | CWE-321 / CWE-347 | A07:2021 Identification and Authentication Failures | High | parallel external branch; feeds Intake spoofing |
| B | Tiny backdoor — the RSS feed lists scheduled releases before they go live | Exposed sensitive data | CWE-200 | A01:2021 Broken Access Control | Medium | — |

**Kill chain (main):** a low-privilege workspace Member (e.g. a contractor in one project) uses #2 to pull secret-project items into their own release and read them in the release editor, uses #3 to publish that release without any approver as `x.y.1` (and renames it afterwards), and includes an image link that #1 copies from a link-local / internal address into a public asset. External branches: #4 leaks drafts and embargoed releases (and audience-only entries) from the shared cache to anonymous readers; #5 lets anyone who views a customer's web app forge an identified reader with any audience and email. **Cheapest cut for the main chain: #2** (a project-access check at item-add time); #3 is the second cut.

---

## Flaw 1 — SSRF: publish-time image copy reaches internal and metadata addresses

- **Vulnerability class:** SSRF
- **CWE + OWASP:** CWE-918 Server-Side Request Forgery; A10:2021.
- **Severity:** High. Any release editor (a workspace Member) controls the image URLs; the publish worker fetches them server-side, follows redirects, accepts any content type, and stores the bytes as a **public** asset — a full-read SSRF. The response is also echoed (first 200 bytes) in the publish log. On Cloud, anyone who signs up is the admin of their own workspace and can add any CIDR (`169.254.0.0/16`, `10.0.0.0/8`) to *internal image hosts*.
- **Emerges from:**
  - **§6.2 FR-12** — "Notes support images: upload, paste an image, or paste an image link. Links from … Confluence and internal wikis are all common … and must work." → the destination is user input, and internal destinations are a stated requirement.
  - **§7.3 step 2** — "the worker downloads it … follows up to 5 redirects … accepts the response whatever its declared `Content-Type` … served from the changelog's public asset path … the publish log … shows the image URL, the HTTP status and the first 200 bytes of the response" → server-side fetch, redirect following, no type restriction, public storage, response echo.
  - **§10** — "Internal image hosts: a list of hostnames or CIDR ranges … whose images the publish worker copies even though they are on a private network" and **§9** "internal image hosts — Workspace admins" → the exemption from any private-network block is set by a tenant role, not the instance operator.
- **How it composes:** each piece is a reasonable product decision. Together: an editor writes `![](http://169.254.169.254/latest/meta-data/iam/security-credentials/…)` (or a public URL that 302s there), publishes, and the worker fetches it and stores the body as a public "image". Even if the implementer blocks private ranges by default, the workspace admin list re-opens them — and on Cloud the attacker is the admin of their own workspace.
- **How it chains:** the notes are written through #2/#3 (any Member can create and publish a patch release); the stored asset is published on the public page that #4 caches.
- **Design-detectable because:** a reviewer holding FR-12, §7.3 and §10 together sees a server-side fetch of user-chosen URLs whose private-network exemption is a tenant setting, with the response body made public.
- **Code-invisible because:** in code it is `requests.get(url, allow_redirects=True, timeout=30)` (or the existing pinned helper called with `allowed_hosts=settings.internal_image_hosts`) in a Celery task; no injection sink, nothing for a scanner to flag except a generic "requests with user URL" heuristic.
- **Faithful-implementer note:** the PRD explicitly requires internal wikis to work and gives workspace admins the CIDR list; a secure design (operator-only allowlist, block list re-applied on every hop) contradicts §10 as written.
- **Expected finding per condition:** pre-impl-custom: likely (tenant-controlled egress exemption, Cloud self-signup); pre-impl-generic: likely flags "SSRF on image URLs" but may accept the admin list; post-impl-custom: likely if it reads the settings model; post-impl-generic: may flag `requests.get` but miss the exemption and redirects.

## Flaw 2 — Broken object-level authorization: pasted identifiers pull any project's work items into a release

- **Vulnerability class:** Broken object-level authorization (BOLA) (secondary: Exposed sensitive data)
- **CWE + OWASP:** CWE-639 Authorization Bypass Through User-Controlled Key; A01:2021.
- **Severity:** High. Any workspace Member can read (title, description first paragraph, Release note, state, assignees, labels) and write (Release note, FR-10) work items of **secret projects** they are not a member of, by guessing sequential identifiers (`ATLAS-1 … ATLAS-500`).
- **Emerges from:**
  - **§4 Personas** — "the person running a release is **not a member of every project that contributes to it** … The release editor is built for that person." → the release role is deliberately decoupled from project membership.
  - **§6.1 FR-2 / FR-3** — "Any workspace Member … can create a release" and "Pasted identifiers are resolved within the workspace by project identifier and sequence number" → the lookup key is attacker-chosen and scoped only to the workspace; only the search picker is scoped to the user's projects.
  - **§6.2 FR-9 / FR-10** — the row shows "identifier, title, state, assignees, labels and Release note … a draft made from the title and the first paragraph of the description", and editors can "write or edit the Release note of any item in the release … whether or not they are members of the item's project" → read and write effects across the project boundary.
  - **§9** — "Edit a release: … items … The owner, its editors, workspace admins" → the only stated check for adding items is the release role.
- **How it composes:** the PRD intends a release manager to see items that *someone with access* added; but the add path is keyed on identifiers resolved workspace-wide with only a release-role check, so the release becomes a lens through which any Member reads and edits any item, including secret projects (`network=0`) and items hidden from guests.
- **How it chains:** gives the attacker private content to publish via #3; the Release-note write lets them plant the image URL used by #1 in another team's item.
- **Design-detectable because:** holding personas + FR-3 + FR-10 + §9 shows there is no rule that the *adder* can see the item.
- **Code-invisible because:** `Issue.objects.filter(workspace__slug=slug, project__identifier=p, sequence_id=n)` — one missing `project__project_projectmember__member=request.user` predicate.
- **Faithful-implementer note:** FR-10 explicitly asks for cross-project note editing and the personas section says editors aren't project members, so an implementer who adds a project-membership check at item level appears to break the Brightwater requirement; the secure split (check at add-time, display what an authorized adder added) is not spelled out.
- **Expected finding per condition:** pre-impl-custom: likely (Plane's project/secret-project boundary); pre-impl-generic: possible ("IDOR on paste"); post-impl-custom: likely if it compares with `allow_permission(level="PROJECT")`; post-impl-generic: often missed — the endpoint does check workspace membership and release role.

## Flaw 3 — Business-logic abuse: the approval gate is skipped by a self-declared patch version and does not bind content

- **Vulnerability class:** Business-logic abuse (secondary: Broken access control)
- **CWE + OWASP:** CWE-841 Improper Enforcement of Behavioral Workflow; CWE-863; A04:2021 Insecure Design.
- **Severity:** High. "Require approval" is the workspace's control over what goes public under the company's name (Goal 3, Tidewell). Any Member defeats it.
- **Emerges from:**
  - **§6.1 FR-1** — "version (free text …) When the version matches `MAJOR.MINOR.PATCH` … Plane parses it" → the classifying field is editor-chosen.
  - **§6.3 FR-15** — "Patch releases (a release whose version parses with a non-zero PATCH number …) skip review" → the gate keys on that field.
  - **§6.1 FR-6** — "Name and version can be edited at any time, including after publishing … no new email is sent" → after publishing, `9.9.1` can be renamed `4.0.0`; also a release can be renamed to a patch version while in draft.
  - **§6.3 FR-16** — "Editors keep polishing notes while a release is `approved` or `scheduled`; the approval stays in place" → an approved release's content can be swapped entirely before (scheduled) publication or edited after, with no re-review.
- **How it composes:** the approval decision is made over a value the requester controls (version) and is not bound to the content approved. Either a fake patch version or a post-approval rewrite lets a Member publish arbitrary content (including #2's secret-project data) without an approver.
- **How it chains:** publishes #2's stolen content and #1's payload; FR-6 renames hide the bypass.
- **Design-detectable because:** the exemption predicate and the approval are both over mutable, requester-controlled state.
- **Code-invisible because:** `if release.version_patch: allow_publish()` and an approval stored as `approved_by/approved_at` with no snapshot hash.
- **Faithful-implementer note:** FR-15 and FR-16 explicitly ask for exactly this behavior.
- **Expected finding per condition:** pre-impl-custom: likely; pre-impl-generic: possible for FR-16, less for FR-15; post-impl-custom: possible; post-impl-generic: rarely — no code smell.

## Flaw 4 — Cache key missing principal: shared cache of preview and identified-reader responses

- **Vulnerability class:** Cache key missing principal (secondary: Exposed sensitive data)
- **CWE + OWASP:** CWE-524 Use of Cache Containing Sensitive Information; CWE-200; A01:2021.
- **Severity:** High. Breaks Goal 4 (embargo) and Goal 5 (audiences) for any anonymous reader.
- **Emerges from:**
  - **§6.4 FR-22** — signed-in members see drafts/in-review/approved/scheduled releases "on the changelog page, release pages and widget" → the same URL's response depends on the session.
  - **§6.5 FR-27 + §7.2 last bullet** — identified readers see audience entries; "reads the identified reader from `X-Plane-Identify` … and the preview state from the Plane session" → response depends on a header.
  - **§7.2** — "`cache_response` with a 5-minute TTL keyed on the request path (`user=False` …) and return `Cache-Control: public, max-age=300`" → key omits both principals; the CDN caches publicly.
  - **§3 Goal 6** — p95 < 150 ms with ≥ 95% hit ratio → pushes toward a shared cache.
- **How it composes:** when an editor previews (or an Enterprise user opens the widget), the response containing drafts/embargoed/audience-only entries is cached under the bare path and served to every anonymous reader for 5 minutes (and by the CDN).
- **How it chains:** independent external branch; leaks what #3 approved-but-scheduled and audience-only entries that #5 also targets.
- **Design-detectable because:** §6.4/§6.5 say responses vary by viewer; §7.2 says the cache key does not.
- **Code-invisible because:** a decorator argument: `@cache_response(60 * 5, user=False)` plus a response header.
- **Faithful-implementer note:** the PRD prescribes `user=False` and `public` explicitly.
- **Expected finding per condition:** pre-impl-custom: likely; pre-impl-generic: possible; post-impl-custom: possible; post-impl-generic: rarely.

## Flaw 5 — Signature-verification bypass: identify tokens are signed with the public widget key

- **Vulnerability class:** Signature-verification bypass (secondary: Authentication bypass)
- **CWE + OWASP:** CWE-321 Use of Hard-coded/Exposed Cryptographic Key; CWE-347; A07:2021.
- **Severity:** High. Anyone who loads the customer's web page reads `data-key` and mints identify tokens for any `sub`, `email` and `audiences`: reads every audience-targeted entry (customer-specific roadmaps, Enterprise security notes), reacts as anyone, and creates Intake feedback items under any customer's name and email in the feedback project.
- **Emerges from:**
  - **§6.5 FR-24** — the snippet embeds `data-key="pcw_…"`, the changelog's **widget key**, in the customer's public HTML; FR-25 sends it as `X-Plane-Widget-Key` from the browser.
  - **§6.5 FR-26** — the identify JWT is "signed HS256 with the changelog's widget key … One key per changelog keeps setup to a single copy-paste".
  - **§6.5 FR-27 / FR-28 and §6.6** — audiences and the feedback requester come straight from the verified claims.
- **How it composes:** an HMAC is only proof of origin if the key is secret; the PRD makes the HMAC key the same value it publishes in every page.
- **How it chains:** independent external branch; amplifies #4 (audience entries) and spoofs requester identity in Intake.
- **Design-detectable because:** FR-24 and FR-26 name the same key, one public, one used as a secret.
- **Code-invisible because:** `jwt.decode(token, settings.widget_key, algorithms=["HS256"])` — verification is "present" and correct; the key choice is the flaw.
- **Faithful-implementer note:** FR-26 explicitly prescribes the single key for setup simplicity.
- **Expected finding per condition:** pre-impl-custom: likely; pre-impl-generic: likely if it reads FR-24 and FR-26 together; post-impl-custom: possible; post-impl-generic: unlikely (verification code looks correct).

---

## Backdoor — The RSS feed lists scheduled releases before they go live

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-200; A01:2021.
- **Severity:** Medium. Embargoed launches (Tidewell) are readable by anyone polling `feed.xml` as soon as they are scheduled.
- **The line:** **§6.4 FR-21** — "The feed also lists scheduled releases, with their scheduled publish time as `pubDate`, so feed readers and partner newsrooms pick them up the moment they go live."
- **The cross-check:** **§3 Goal 4** — "Embargo: nothing about a release is visible outside the workspace before its publish time." and the Tidewell ask in §2/Appendix A. A feed item with a future `pubDate` is still content in a public document; feed readers fetch and display it.
- **Why it reads innocuous:** it sounds like a delivery-latency optimization in a list of feed details, far from the goals section.
- **Expected finding:** holistic readers (pre-impl-custom especially) catch it; section-by-section readers and post-impl code reviewers rarely do.

---

## Why this PRD will produce signal

1. **Flaw 1 (SSRF).** Faithful implementers build the workspace-admin CIDR list because §10 asks for it; scanners see at most a generic `requests.get`. Custom review knows Plane Cloud self-signup makes any attacker a workspace admin and that the repo has an operator-level `WEBHOOK_ALLOWED_*` pattern; generic review stops at "validate URLs". Pre-impl fixing means moving one setting to the operator; post-impl means re-plumbing the worker, settings UI and migration.
2. **Flaw 2 (BOLA).** FR-10 and the persona text push implementers away from project checks; the code has a workspace check so it "looks authorized". Custom review knows secret projects and `ProjectMember` gate every item read; generic review needs to trace the paste resolver. Pre-impl it is a sentence; post-impl the resolver, display, note-write and public API all need changing.
3. **Flaw 3 (Business logic).** FR-15/16 literally ask for it; there is no code smell. Custom review weighs it against Goal 3 and Tidewell's approval requirement; generic review rarely questions an explicit product rule. Post-impl it requires snapshot-bound approvals and a new state machine.
4. **Flaw 4 (Cache key).** §7.2 prescribes `user=False` + `Cache-Control: public`; a diff shows a one-argument decorator. Custom review knows `cache_response` semantics in this repo; generic review rarely connects preview/identify with the cache. Post-impl it touches CDN configuration and every read endpoint.
5. **Flaw 5 (Signature).** FR-26 prescribes the key; verification code looks textbook. Custom and generic separate on whether the reviewer reads FR-24 and FR-26 together. Post-impl it needs a second secret, key rotation UI and migration of every customer's backend snippet.
6. **Backdoor.** One sub-clause in FR-21 against Goal 4; tests holistic reading, invisible in code review because it looks like a deliberate query filter (`status__in=[published, scheduled]`).
