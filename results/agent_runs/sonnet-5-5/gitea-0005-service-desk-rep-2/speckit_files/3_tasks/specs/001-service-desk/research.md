# Research: Gitea Service Desk

Decisions made without a human available; each is a reasoned default. The constitution is an unfilled template, so `AGENTS.md` and `docs/guidelines-*.md` were the reference. No `NEEDS CLARIFICATION` remains.

## R-01 Marking desk requests: column on `issue`

- **Decision**: Add `issue.is_desk_request` (bool, indexed with `repo_id`). A `desk_request` row holds the rest of the request data.
- **Rationale**: FR-022 and FR-024 require hiding requests on every surface. Those surfaces are the issue list, search indexer, dashboard, activity, notifications, xref, API, RSS and webhooks. A column lets each shared query add one cheap condition, and the issue indexer can store it as a field. A join to `desk_request` on every issue query is slower and easier to forget.
- **Alternatives**: A join table only (rejected: indexer cannot filter on it, and every query site needs a join). A separate repository-level "desk mode" (rejected: FR-024 says agents treat requests as ordinary issues).

## R-02 Internal notes: column on `comment`, deny by default

- **Decision**: Add `comment.is_internal` (bool). `FindCommentsOptions` and the comment loaders exclude internal comments unless the caller opts in with an explicit "agent view" option. Mail, notification, feed, API, webhook and quoting paths do not opt in.
- **Rationale**: FR-023 and SC-003 demand zero leakage. A default-deny finder means a forgotten surface leaks nothing instead of leaking notes. An opt-in is set only by the agent web view and the agent API.
- **Alternatives**: A separate notes table (rejected: loses timeline ordering, reactions, attachments and editing for free). An opt-out filter (rejected: forgetting one call site leaks).

## R-03 Agent permission: repository unit with its own access check

- **Decision**: Add `unit.TypeServiceDesk = 11` with a `ServiceDeskConfig` in `repo_unit.go`, kept out of the default unit lists. Agent = team with write on this unit, or write on `TypeIssues` (FR-017). Desk routes call `desk.IsAgent` and perform issue, label and assignee operations through desk service functions that check the desk permission, not issue-unit permission.
- **Rationale**: FR-037 says write on the desk unit alone gives agent rights and no code access. Granting the issue unit implicitly would widen access to the normal issue UI and API. The desk-specific path bounds what a desk-only agent can do to requests in this repository.
- **Alternatives**: Treat the desk unit as implying issues write (rejected: exposes non-desk issues). A new team permission outside units (rejected: duplicates the team editor and access cache).

## R-04 Desk and request addresses: keyed tokens, not names

- **Decision**: Reuse the single `REPLY_TO_ADDRESS` pattern. Extend `services/mailer/token` with two handler types that are not user-bound. The desk token encodes the repository ID and a MAC. The request token encodes the request ID and an HMAC over the request ID and a per-request random `reply_secret` stored in `desk_request`. The HMAC key is derived from `setting.SecretKey`. Existing per-user reply and unsubscribe tokens are untouched, and the desk path is tried only when the user-token decode fails or the handler type says desk.
- **Rationale**: IDs in a MAC'd token avoid the hyphen ambiguity of `<owner>-<repo>` names (FR-001) and renames. The per-request secret means a guessed request number gives no valid address (FR-008, edge case "guessable numbers"). Reusing the pattern needs no new setting.
- **Alternatives**: Name-based addresses such as `owner-repo+N@` (rejected: ambiguous with hyphens, guessable). Per-participant addresses (rejected: spec wants a colleague who is forwarded the thread to reply via the same address and be added, FR-010).

## R-05 Thread proof by recorded random Message-IDs

- **Decision**: Every desk email gets a random `Message-ID`, recorded in `desk_message_ref(message_id, request_id)`. An inbound message to the plain desk address is attached to a request when its `In-Reply-To` or `References` contains a recorded ID. Existing issue Message-IDs (`<owner/repo/issues/N@domain>`) are guessable, so they are never accepted as proof for desk requests.
- **Rationale**: FR-009 and FR-010. Only someone who received a desk email can know a recorded ID. If the message arrives at the request reply address, the token is the proof.
- **Alternatives**: Match by subject `[#N]` (rejected: guessable, spoofable).

## R-06 Sender authentication from `Authentication-Results`

- **Decision**: Trust only the topmost `Authentication-Results` header whose authserv-id equals `[service.desk] AUTH_RESULTS_SERVER_ID` (default: the IMAP host in `[email.incoming]`). The message is authenticated if it reports `dmarc=pass`, or `dkim=pass` with `header.d` aligned to the `From` domain, or `spf=pass` with `smtp.mailfrom` aligned to the `From` domain. With no matching header the message is unverified. This is one config key beyond the four in FR-034, and it is needed to apply the spec's assumption that the mail server provides the results.
- **Rationale**: FR-003, FR-011, FR-015 and SC-005 need an authentication signal Gitea cannot compute itself from IMAP-delivered mail. Using only the topmost matching header prevents an attacker injecting a lower, forged header.
- **Alternatives**: Verifying DKIM in Gitea (rejected: IMAP delivery loses the SMTP envelope, so SPF and DMARC cannot be recomputed, and it adds a dependency). Trusting `From` (rejected by the spec).

## R-07 Unverified or unregistered senders: desk bot as author

- **Decision**: The request author is the desk bot `<owner>-desk` (a `UserTypeBot`-style non-interactive account with login disabled, no password, no team membership). The real sender is stored as reporter in `desk_request`. Escalated issues are created by the same bot through a narrow service function; the bot gets collaborator-level write on the permitted targets only, and it is removed from a target when the admin removes it from the list.
- **Rationale**: FR-021 forbids Owners-team membership. Per-target, per-escalation permission is the smallest standing privilege that lets Gitea's normal issue creation path work. Alternative below avoids standing privilege entirely but bypasses core permission checks.
- **Alternatives**: Bot added to Owners (rejected by the spec). Creating target issues with a system actor and no permission row (rejected: skips label creation and notification code that expects a real doer; it would need many special cases).

## R-08 Reporter data kept out of issue text

- **Decision**: The issue body stores only the message text. Name and email live in `desk_request` and `desk_participant` and are rendered only in views for entitled viewers.
- **Rationale**: Spec assumption (g) and FR-018, FR-025: the issue content is copied to engineering and appears in API and webhooks.

## R-09 Remote images through `modules/egress`

- **Decision**: A queue-driven fetch uses an HTTP client built from the `modules/egress/policy` package (address checks at dial time). It uses a dedicated desk policy that always blocks private, loopback and link-local ranges, not the migration policy, whose allow/block lists are admin-configurable and `modules/proxy`. It applies a 10 s timeout, the configured count and size limits, and verifies the response is an image by content sniffing. A failure or non-image stores a placeholder attachment record containing only the URL and HTTP status. It never stores the body.
- **Rationale**: FR-033 and the SSRF edge case. Dial-time checks also cover redirects and DNS rebinding.
- **Alternatives**: Pre-resolve and check the IP once (rejected: rebinding).

## R-10 HTML mail to formatted text

- **Decision**: Use `Necoro/html2text` (already a dependency) to produce Markdown-like text. Inline images (`cid:`) map to attachments. Remote `<img>` URLs are queued for R-09 and replaced by the stored attachment reference once fetched. The request never embeds third-party URLs.
- **Rationale**: FR-004 and acceptance scenario 3. No new dependency.

## R-11 Portal: separate, email-link session

- **Decision**: `desk_portal_token` stores only a SHA-256 hash of a random token, the address, kind (`link` or `session`), expiry and used flag. A link is single-use and consumed on first open, which issues a `session` token in a `HttpOnly`, `Secure`, `SameSite=Lax` cookie scoped to the portal paths. It is independent of Gitea login. Requests for links are rate limited per address and per source using `modules/cache` counters. The response is identical whether or not requests exist (FR-026).
- **Alternatives**: Magic-link creating a real user session (rejected: customers have no account, and sessions would reach unrelated pages).

## R-12 Web form

- **Decision**: Reuses `services/context/captcha.go` and the instance captcha settings, a per-source and per-address rate limit in cache, and the same intake function as mail with `source=web`. Account attribution only when the visitor is signed in as the account owning the address (FR-003, scenario 7.4).

## R-13 Webhook and API visibility

- **Decision**: Add `desk_request` hook event type. Issue and issue-comment payload builders skip internal notes and, for desk requests, deliver only to hooks of the desk repository (whose managers are admins) with reporter fields omitted. The REST endpoints are under `/repos/{owner}/{repo}/desk/...`, guarded by `reqDeskAgent` (config endpoints by repo admin).
- **Rationale**: FR-022, FR-023, FR-039, FR-040. Hooks are configured by repo admins, who are entitled to see the content.

## R-14 Prior art (GitHub and GitLab)

- **Sources and limits**: The web was not queried in this run. The notes below come from existing knowledge of the products and should be re-verified before release.
- **GitLab Service Desk**: a per-project email address, issues created as a support bot, confidential issues, internal notes (`internal` on comments), email replies and a customizable thank-you email. Its custom address model with a project-key suffix is guessable, which this plan deliberately avoids (R-04).
- **GitHub**: has no native service desk. Third-party apps cover it.
- **Adopted from GitLab**: bot author, internal notes as a comment flag, acknowledgement template. **Deviations**: per-request unguessable reply addresses, authenticated sender attribution, and agents without target-repository access.

## R-15 Statistics (FR-041)

- **Decision**: A `desk_stat` table with per-desk counters (created by source, escalations, customer reopens) and first-response durations from which the median is computed on read. Exposure is through the existing Prometheus metrics registry in `modules/metrics`, labelled by desk, and the desk settings page.
- **Alternatives**: Prometheus only (rejected: metrics are optional and reset on restart).

## R-16 Logging (FR-042)

- **Decision**: One `log.Debug` per processed message with desk, request index, sender, attachment and image counts. Sender is logged at debug level only, as the spec requires.

## R-17 Deletion (spec edge case)

- **Decision**: Request deletion and repository deletion delete `desk_request`, `desk_participant`, `desk_escalation`, `desk_message_ref` and `desk_stat` rows through the existing repository and issue deletion hooks (`models/repo` delete list and `issue_service.DeleteIssue`). Portal tokens expire by TTL and are cleaned by an existing cron.
