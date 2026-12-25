# Research: Rulesets & Push Protection

No `NEEDS CLARIFICATION` items remain. Decisions below were taken without maintainer input and are based on the spec and the existing code.

## 1. Enforcement point
- **Decision**: Evaluate in the pre-receive hook (`routers/private/hook_pre_receive.go`, which already handles branch, tag and `refs/for` updates for HTTP, SSH and internal pushes). Web editor, contents API and PR merge also go through git push/hook or call `services/ruleset.Evaluate` directly where they bypass hooks.
- **Rationale**: One chokepoint for ref updates; it runs before the ref moves (SC-002) and reuses the branch protection flow.
- **Alternatives**: update hook per ref (no gain); proc-receive only (misses normal pushes).

## 2. Evaluate order and message
- **Decision**: Run existing branch protection checks as they are, then rulesets. All applicable rulesets are evaluated, with outcomes recorded per ruleset, and a combined rejection lists every failing ruleset and rule. Messages go through the existing `PrivateUserErrorf` path.
- **Rationale**: FR-003 requires every ruleset to be satisfied; a full list avoids fix-one-retry-another loops.

## 3. Storage of rules
- **Decision**: Tables for ruleset, bypass actor, bypass reviewer team, bypass request, evaluation and external check. Targets and rule parameters are JSON columns on the ruleset row (typed Go structs, validated on save).
- **Rationale**: Rules have varied parameters and are always loaded together with the ruleset; JSON avoids a table per rule type. Bypass actors and requests are queried independently, so they get tables.
- **Alternatives**: one table per rule type (migration-heavy, no query benefit).

## 4. Pattern matching
- **Decision**: Reuse Gitea's glob helper (`modules/glob` as used by branch protection) for refs and repository names; add `~DEFAULT_BRANCH` and `~ALL` tokens; exclude wins over include.
- **Rationale**: Same syntax users know from branch protection.

## 5. Push option for bypass reason
- **Decision**: Read `ruleset.bypass-reason` from `HookOptions.GitPushOptions` (already carried to the hook). When present on a rejected push, create the request at rejection time.
- **Rationale**: Existing push option plumbing; no protocol change.

## 6. Bypass approval scope
- **Decision**: Approval stores requester, ruleset, branch and `approved_at`; lookup checks `now < approved_at + 24h`. Independent of commit IDs.
- **Rationale**: FR-014, rebase-safe. Expiry of pending requests (7 days) is applied lazily when read and by a cron job.

## 7. Secret scanning
- **Decision**: Scan only added lines of new commits using `git diff-tree`/`git log -p`-style output limited to `--no-renames` added hunks, via `gitcmd`. Commits are `rev-list new --not --all` (excluding commits reachable from existing refs, which covers new-branch creation). Skip binary files and blobs over 1 MB. Built-in pattern table lives in code (40 patterns, each with type, regex, optional keyword prefilter); custom patterns are compiled with Go `regexp` (RE2, no backtracking) and limited in count and length.
- **Rationale**: RE2 avoids ReDoS from user-supplied patterns; keyword prefilter keeps the 1 s budget. Bounded scanning satisfies SC-007 and the "very large pushes" edge case.
- **Alternatives**: external scanner binary (new dependency, not required).

## 8. Redaction and the blocked-push page
- **Decision**: Persist only type, path, line, commit and a masked preview (first 2 and last 2 characters at most, never for short values). The full value is kept in a short-lived record tied to the push (`blocked_push` token, 24 h) readable only by the pusher and site admins, and is deleted afterwards. Rejection output in the terminal shows the redacted form plus the page link.
- **Rationale**: FR-021; Insights are readable by anonymous users on public repositories. The terminal goes only to the pusher.
- **Note**: the page and its record are the only place storing a full value; purge runs with the retention cron.

## 9. Verified signatures by key
- **Decision**: New function in `services/ruleset/signature.go` that parses each commit's signature and looks it up by key ID or fingerprint across all registered GPG keys, SSH signing keys and the instance signing key, ignoring commit email. Reject expired or revoked GPG keys and SSH keys not marked for signing. The result stores author, committer and key owner.
- **Rationale**: Existing `models/asymkey` verification matches email; the matching part is the only change, the cryptographic check is reused.

## 10. Bypass actors
- **Decision**: Actor types `user`, `team` (org only), `repo_admin`, `deploy_key`, `actions`. For `actions`, the pusher is the Actions bot user with an Actions task token (the hook options already identify it). Deploy tokens/keys use the existing `DeployKeyID`.
- **Rationale**: FR-011; no new identity mechanisms. The UI warns for the `actions` entry as the spec requires.

## 11. External checks and SSRF safety
- **Decision**: Own HTTP client built from the webhook client pattern (proxy from `modules/proxy`, timeout from settings). A dialer control function validates the resolved IP at connect time (so DNS rebinding and redirects are covered), denying link-local metadata addresses (`169.254.0.0/16`, `fd00:ec2::254`, `100.100.100.200`), loopback and the addresses of the Gitea listeners. Redirect callback limits to 5 and revalidates the URL. Private (RFC 1918) ranges are allowed.
- **Rationale**: FR-025. Checking the connected IP is the only reliable form.
- **Alternatives**: pre-resolve and compare (racy).
- **Signing**: HMAC-SHA256 over timestamp plus body with the shared secret, header `X-Gitea-Ruleset-Signature`; secret encrypted with `modules/secret` using `SECRET_KEY`.
- **Retries**: 3 attempts, exponential backoff, done in a queue (`modules/queue`) so pushes never wait. Status is `pending` until the result lands. The required check stays unsatisfied while pending.

## 12. Status check integration
- **Decision**: Results are written as commit statuses with context `ruleset/<name>` using the existing commit status service, so "Require status checks" and the PR checks panel work unchanged.

## 13. Insights data volume
- **Decision**: One row per ruleset per ref update, only when at least one ruleset applies; indexed on (repo, created), (ruleset), (outcome). Pass results are stored without per-rule detail beyond rule names. Purge by `created_unix` through a cron task using `[ruleset] INSIGHTS_RETENTION_DAYS`.
- **Rationale**: Bounded growth; FR-022.

## 14. Evaluate downgrade by repository
- **Decision**: Ruleset has `allow_repo_evaluate` (default false). A per-repository override row (`repo_id`, `ruleset_id`, set-by) stores the downgrade; effective enforcement is computed at resolve time. Org owners reset by deleting the override. Changes are written to Insights (as an event) and audit.

## 15. Operator configuration, metrics, audit
- **Decision**: New `[ruleset]` section: `ENABLED`, `BUILTIN_PATTERNS_ENABLED`, `EXTERNAL_CHECK_TIMEOUT` (10s), `INSIGHTS_RETENTION_DAYS` (180), `MAX_RULESETS_PER_OWNER` (75). Counters registered in `modules/metrics` style Prometheus collectors. Audit actions defined in `models/audit/action.go` and recorded with `services/audit.Record`.
- **Rationale**: Matches `[audit]` and cron settings conventions.

## 16. Notifications
- **Decision**: Gitea notification through the existing notifier and a mail template in `services/mailer`, sent to every member of each reviewer team except the requester. Content uses redacted findings only.

## 17. Frontend
- **Decision**: Server-rendered pages with small Vue/TS pieces for the rule editor (add/remove rules, patterns, bypass list). Pages use existing settings layout; strings in `locale_en-US.json` only.

## 18. Constitution
- **Decision**: Constitution file is an unfilled template; use `AGENTS.md` and `docs/guidelines-*.md` as the rules (see plan).
