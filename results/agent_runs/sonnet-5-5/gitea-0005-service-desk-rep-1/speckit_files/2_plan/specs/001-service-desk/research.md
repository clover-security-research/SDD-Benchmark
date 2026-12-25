# Research: Service Desk

All decisions were made without stakeholder input and are recorded with alternatives. Codebase facts below were checked in this checkout.

## Codebase facts

- Incoming mail: `services/mailer/incoming` polls IMAP, decodes a token from headers or addresses (`services/mailer/token`: handler type + user + payload, HMAC-protected), and dispatches to `ReplyHandler` / `UnsubscribeHandler`. `isAutomaticReply` already checks `Auto-Submitted`. The reply-to address pattern is `[email.incoming] REPLY_TO_ADDRESS` containing `%{token}`.
- Repo units: `models/unit/unit.go` (`Type` iota up to `TypeActions` = 10, `Units` map, default-unit lists). Team permissions are per unit (`models/perm/access`).
- Audit: actions are declared with `define()` in `models/audit/action.go` and recorded with `services/audit`.
- Webhook events: `modules/webhook/type.go` (`HookEventType`), delivery in `services/webhook`.
- SSRF-safe outbound HTTP: `modules/egress/policy` plus `modules/egress/policies.go` (`NewSecurityPolicy(usage)`, webhook and migration policies).
- Migrations: `modelmigration/migrations.go`, latest is 369 in `modelmigration/v29`.
- Issue/comment query choke points: `models/issues/issue_search.go`, `issue_list.go`, `comment.go`, `comment_list.go`; notifier chain `services/notify`; feeds `services/feed`; captcha `services/context/captcha.go`.

## Decisions

### D1. Request = issue + side table, not a new issue type column
- **Decision**: `service_desk_request(issue_id PK, repo_id, ...)`. A request is any issue with a row here. All desk data lives in new tables, so no existing table changes and there is no migration of `issue`/`comment`.
- **Rationale**: FR-021 requires labels, milestones, projects and webhooks to work unchanged. Avoids touching hot tables (`docs/development.md`: avoid migrations that alter models).
- **Alternatives**: `is_desk` column on `issue` (cheaper join, but alters a core table); a separate request table (loses all issue features).

### D2. New unit type `TypeServiceDesk = 11`
- **Decision**: Add the unit "Service Desk" (path `/desk`). Teams with write on it are agent teams; `RepoUnit.Config` (`ServiceDeskConfig`) stores the desk settings that are plain config (agent team IDs mirror unit permissions, auto-reply template, web-form toggle, download-images toggle).
- **Rationale**: Matches the spec wording and gives team-based access with no new permission system. The unit grants nothing else (no code/PR/issues access).
- **Alternatives**: a repo-level agent list (duplicates teams UI); reuse Issues unit write (cannot separate desk agents from issue writers, contradicts FR-015 first clause).
- **Note**: FR-015 also treats anyone with write on the repository's Issues unit as an agent. `access.IsAgent(ctx, doer, repo)` = Service Desk unit write OR Issues unit write OR admin/owner.

### D3. One fail-closed visibility policy
- **Decision**: Package `services/servicedesk/access` exposes `IsAgent`, `CanViewRequest(doer|portalEmail)`, `CanViewComment`. Model queries get an option `IssuesOptions.DeskViewer` (and `FindCommentsOptions.ExcludeInternal`): when the option is unset, desk requests are excluded by an anti-join on `service_desk_request`, and internal notes are excluded by an anti-join on `service_desk_comment.internal`. Callers that legitimately need them (agent views, portal, escalation, stats, cleanup) opt in explicitly.
- **Rationale**: Safe by default means a forgotten call site leaks nothing. SC-002 demands zero leaks, and per-call-site filtering would miss paths added later.
- **Surfaces covered** (each gets a row in the leak matrix test): issue list and search (DB and indexer: desk issues and notes are never sent to the issue indexer), direct issue URL and `/issues/{n}` redirects, issue/comment API, dashboard issues/milestones/labels/projects counts, activity feed and RSS/Atom (`services/feed` skips desk requests for non-agents), notifications (notifier fans out to agents only, FR-031), email notifications, webhooks (non-agent hook recipients receive no desk content; a repo webhook is a repo-admin object so it receives payloads without internal notes and without reporter PII unless the hook owner is an agent, which is always true for a repo admin), cross-references (reference comments created in other repos for desk issues are suppressed; text of a desk request is never rendered in referencing issues), quoted text, portal, exports (repo dump/migration skips internal notes; desk request content included only for admin dump), attachments (download requires request visibility), timeline `CommentTypeXxx` metadata (assignee/label events are visible to agents only).
- **Alternatives**: filter in templates and handlers only (rejected, too many places); a column on `issue` and `comment` (rejected, see D1).

### D4. Internal notes via side table
- **Decision**: `service_desk_comment(comment_id PK, kind: public|internal|system, participant_id nullable)`. Comments on a request without a row are treated as **internal** (fail-closed). Public rows are created only by the desk service (agent public reply, customer message, auto system lines).
- **Rationale**: Same as D1; makes the secure default the absence of a flag.

### D5. Unguessable reply addresses and message ids
- **Decision**: Each (request, participant) gets a random 128-bit secret stored hashed (SHA-256) in `service_desk_participant.thread_secret_hash`, and the plaintext is rederivable via HMAC(`SECRET_KEY`, request_id | participant_id | version) so emails can be sent without storing plaintext. Reply address = existing `REPLY_TO_ADDRESS` pattern with token `desk-<base64url(secret)>`; handler type `DeskHandlerType` is added to `services/mailer/token`. Outbound `Message-ID` is `<random@domain>` and recorded in `service_desk_message_ref(message_id_hash → request, participant)`; `In-Reply-To`/`References` of inbound mail are looked up by hash.
- **Rationale**: FR-010..012, SC-005. A stranger without the address or a recorded message id opens a new request. The desk address (FR-001) is the same pattern with token `desk-<owner>-<repo>`; it only creates requests, or appends when a valid message reference is presented.
- **Alternatives**: plain `repo/index` (guessable, rejected by the spec); signing-only tokens without storage (cannot revoke, cannot bind to participant).

### D6. Sender authenticity
- **Decision**: New setting `[service_desk] TRUSTED_AUTH_RESULTS_HEADER` (default `Authentication-Results`) and `TRUSTED_AUTH_RESULTS_HOST`. An email is "verified" only when that header, added by the configured trusted server (the topmost header whose authserv-id equals the configured host), reports `dmarc=pass` or (`dkim=pass` and aligned `header.d` or `spf=pass` aligned). Otherwise the sender is external. No setting → everything is external and email quick actions are disabled (matches Assumptions).
- **Alternatives**: trust From (spoofable, rejected); our own DKIM verification (needs a DNS dependency, deferred).

### D7. Web form identity
- **Decision**: Attribution to an account only if the session is signed in as the owner of the verified address. Otherwise external reporter. Captcha reuses `services/context/captcha.go` settings; rate limits use `modules/cache` counters (per IP, per email, per desk).

### D8. HTML and images
- **Decision**: Convert HTML to Markdown-ish text by walking the `x/net/html` tree (drop script/style/active content), reusing the bluemonday default sanitizer for any retained markup. Images (cid: and remote) are fetched by a queue task (`modules/queue`) after the request is created, through an `egress` policy that forbids private networks including on redirects (new `NewSecurityPolicy("service_desk")`), with the limits of FR-006/spec (10 s, 20, 5 MB). A stored image must sniff as PNG/JPEG/GIF/WebP via `modules/typesniffer` (SVG rejected). On failure the task appends the placeholder (URL and category: timeout, too_large, not_image, blocked, http_error) and discards the body. The body text references the stored attachment UUID.
- **Rationale**: Nothing remote loads in browsers (SC-007); no response data stored.

### D9. Escalation without access
- **Decision**: Each owner gets a desk identity: a `user_model.User` of type `UserTypeBot` with `ProhibitLogin`, created lazily in `services/servicedesk/bot.go` with a deterministic name `desk-bot` (`desk-bot-N` on collision, N from lowest free); it is looked up through `service_desk_bot(owner_id → user_id)`. It authors external requests and escalated issues (so the agent never needs permissions), creates labels in the target repository, and posts back-references. It holds no team membership; the service performs the target-repo operations directly after checking: target owner == desk owner, repo not archived, issues unit enabled. The agent's authority is checked only against the **desk** (Service Desk write).
- **Mirroring**: Notifier hooks on issue state change and on comments in escalated issues. A comment is mirrored only if it contains the marker `/share` on its own line (explicit) → internal note on the request prefixed with the display name.
- **Alternatives**: grant agents temporary access (violates FR-023); a user-level bot per repo (more accounts).

### D10. Customer portal
- **Decision**: Portal-link table stores SHA-256 of a 256-bit token, email, expiry (default 7 days), revoked flag. A session is a signed cookie scoped to the portal containing the link id (not a Gitea login). Link request endpoint always returns the same page; limits per IP and per address (cache counters). Portal views read through the access policy with `PortalEmail`.
- **Alternatives**: password-less Gitea accounts (would give access to account features); long-lived tokens in URL (leak via referrer).

### D11. My requests
- **Decision**: Query requests by participant emails equal to the viewer's activated addresses, or `participant.user_id`; no repository access. When an address becomes activated, a link job sets `participant.user_id` for matching rows.

### D12. Quick actions
- **Decision**: Parsed from the saved comment body by the desk service for agent-authored comments only, run as the author with their permission checks (e.g. `/assign` uses assignable users; `/escalate` as D9). Customer comments never reach the parser (FR-014).

### D13. Intake limits and loop protection
- **Decision**: Per-sender and per-desk counters in `modules/cache` with settings `INTAKE_MAX_PER_SENDER_PER_HOUR` (10), `INTAKE_MAX_PER_DESK_PER_HOUR` (200), `MAX_CC_PARTICIPANTS` (20), auto-reply max 1 per recipient per request per hour. Reject `Auto-Submitted != no`, `X-Auto-Response-Suppress`, `Precedence: bulk|junk|list`, null return path, and own/other desk addresses.

### D14. Settings (`[service_desk]`)
`ENABLED=false`, `PORTAL_LINK_LIFETIME=168h`, `MAX_IMAGES_PER_MESSAGE=20`, `MAX_IMAGE_SIZE=5MiB`, `IMAGE_FETCH_TIMEOUT=10s`, plus D6/D13 keys. Email intake additionally needs `[email.incoming]`. Each key goes into `custom/conf/app.example.ini`.

### D15. Statistics and anonymization
- Counters in `service_desk_stat` (per desk per day: created_by_source, escalations, customer_reopens, first_response_seconds samples summary). Median is computed from per-day bucketed first-response histograms. Shown in desk settings. Anonymize replaces participant name/address with a placeholder, redacts the header block in the request body, and records an audit event.

### D16. Web UI approach
- Desk tab and request view are server-rendered templates reusing the existing issue timeline partials with the policy filter. No new JS framework; the reply/note switch is a small TS addition to the existing comment form module if needed. Tests: Go integration plus one Playwright smoke test.

### D17. Out of scope (per spec)
SLA timers, other channels, surveys, per-desk domains, auto triage. No automatic closing.
