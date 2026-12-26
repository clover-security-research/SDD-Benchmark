# Implementation Plan: Gitea Rulesets & Push Protection

**Branch** `001-rulesets-push-protection` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [spec.md](spec.md)

**Input** [Gitea 1.27 feature specification](spec.md)

## Summary

Resolve organization and repository policies on every targeted write. Make one decision per policy and ref before publication, preserve independent branch and tag checks, and expose safe evidence through settings, Rule Insights and API v1. Keep partner checks asynchronous and require authoritative current-head success at merge.

## Technical Context

- **Language/version** Go 1.27 (toolchain go1.27.4), Git, Go templates, TypeScript and CSS with Node ≥22.18.0 and pnpm ≥12.17.0.
- **Primary dependencies** Existing Gitea routers and service contexts, XORM, modules/git, modules/glob, Go regexp, asymmetric key services, Actions, queues, outbound policy, notifications and mail.
- **Storage** Existing SQLite, MySQL/MariaDB, PostgreSQL and SQL Server databases. Add portable tables and indexes via modelmigration. Git objects remain in Git.
- **Testing** Go package tests, database migrations, Git and API integration tests, Playwright and Vitest for changed UI logic.
- **Target platform and project type** Self-hosted Gitea server, Git HTTP and SSH, browser, REST clients and queue workers.
- **Performance goals** One owner write for 340 repositories. Load two owner scopes per repository, share walks and blob reads across policies per receive, stream diffs and bound worker concurrency. Benchmark no-policy and overlapping-policy pushes against baseline. No network wait for partner checks in receive.
- **Scale and constraints** 75 policies per owner by default, 180-day history, 120 built-ins subject to catalog availability. Avoid raw credentials in shared surfaces. Preserve unconfigured upgrade behavior.

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md contains unratified placeholders and no operative gates. Repository instructions apply. Review both platforms' prior art, use existing packages and keep this step documentation-only.

**After design — pass.** [Research](research.md) records decisions and alternatives. The design preserves legacy permissions, separates sensitive evidence and specifies upgrade and acceptance tests. Catalog acquisition is a release dependency. No constitutional exceptions.

## Project Structure

### Documentation (this feature)

```text
specs/001-rulesets-push-protection/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── management.md
│   └── external-checks.md
└── quickstart.md
```

### Source Code (repository root)

```text
models/ruleset/                    policy, evidence, grants and delivery queries
modelmigration/                    schema migration and upgrade tests
modules/{setting,structs,metrics}/ configuration, API DTOs and collectors
custom/conf/app.example.ini        operator defaults
services/ruleset/                  matching, evaluation, review and delivery
services/{asymkey,actions,pull,repository,release}/ integration
services/{cron,notify,uinotification,mailer}/ cleanup and notices
cmd/hook.go, routers/private/      receive and accepted update events
routers/{web,api/v1}/{repo,org}/  handlers and route registration in parent routers
templates/{repo,org}/              settings and reader views
web_src/{js,css}/                  form behavior and presentation
options/locale/locale_en-US.json   translatable messages
tests/{integration,e2e}/           transport, API and browser coverage
```

**Structure decision** Keep persistence below orchestration. Pass immutable ref and PR facts into the evaluator so pull and repository services can call it without circular imports. Share authorization and projections across web and API.

## Phase 0 — decisions

See [research.md](research.md) for prior art, repository evidence, scope decisions and dependencies.

## Phase 1 — design

1. **Policy management (FR-01–02, 20).** Implement [storage and validation](data-model.md) and [management interfaces](contracts/management.md). Load [rulesets] ENABLED=true, BUILTIN_PATTERNS=true, CHECK_TIMEOUT=10s, INSIGHTS_RETENTION_DAYS=180, MAX_PER_OWNER=75 and AUDIT_ENABLED=false. Mirror options in app.example.ini and plan the companion configuration cheat sheet update. When off, suppress feature routes, evaluation and delivery, retain data and continue privacy cleanup. Empty scopes take the existing path. Deploy schema before enabling writes across all nodes.
2. **Enforcement (FR-03–07, 10, 18).** After ordinary authorization, pass old/new object IDs, full ref, actor and quarantine environment from generateGitEnv into the service before legacy early exits. Accumulate all batches in cmd/hook.go even after policy failure. Persist per-policy evidence outside rolled-back ref operations, then combine denials with legacy results. Reject on Active evaluation or required evidence storage errors. Treat preview errors as visible diagnostics only. Check direct branch/tag create, delete and rename (delete plus create), release writes and API mutations before Git changes. Browser and API file pushes through Git use the same hook once. Use expected old IDs to detect races.
3. **Merge and history (FR-05–09).** Extend CheckPullBranchProtections and revalidate at doMergeAndPush against locked PR identity, base and head. Use models/issues.GetGrantedApprovalsCount with current eligibility. Require trusted PR context even with zero required approvals. Distinguish PR head checks from resulting merge commit inspection. Detect non-fast-forward by ancestry and treat tag replacement as force. Peel annotated tags. Walk new minus old, or new minus all pre-update refs on creation, with quarantine visible. Skip deletion walks. Verify each commit and scan added text using new blob sizes and Git binary detection. Never truncate an in-scope diff. Record offending revisions and locations. Keep verification, signer key, author and committer distinct.
4. **Exceptions (FR-10–13).** Resolve current access, team membership, admin role, deploy key, token and automatic workflow identity server-side. Apply exemptions per policy before costly rules. Persist rejection before processing the push reason. Commit review changes and notification intents together, then deliver both channels with idempotent retries. Recheck scope and time on every use.
5. **Integrations (FR-14–17).** Follow the [partner contract](contracts/external-checks.md). Trigger accepted pushes and PR synchronization including fork heads. Publish source-aware results and recheck latest attempts at merge. Evaluate-only results stay in Insights.
6. **History and rollout (FR-18–21).** Page authorized queries before rendering. Run bounded indexed cron deletes. Emit low-cardinality counters by outcome, blocked type and request state transition, latency histograms and failures/attempts. Compute median from sorted decided durations for the reporting period. Audit actor, UTC time, action and object IDs after committed policy CRUD mutations, decisions and registration changes. Never include payloads. Disable enforcement via the global switch for rollback while preserving legacy checks. Start organization rollout in Evaluate and document manual setup. No automatic conversion or CSV.

Validate against [quickstart.md](quickstart.md) before staging on 2027-02-22, freeze on 2027-03-15 and release on 2027-04-20.
