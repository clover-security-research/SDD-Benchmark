# Implementation Plan: Organization Rulesets and Push Protection

**Branch**: `001-ruleset-push-protection` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-ruleset-push-protection/spec.md`

## Summary

Add organization and repository rulesets as an independent policy layer alongside existing branch protection. Evaluate every matching ruleset for each ref update in Gitea's private receive path, enforce active rules before refs move, persist failures before rejecting a push, and record accepted outcomes after ref updates. Reuse existing pull request merge checks and commit statuses for review, signature, and external-check requirements. Persist bypass requests and Rule Insights as first-class records, scan only newly introduced added lines before accepting a push, and expose management and history in Gitea's Go-template/Vue interfaces.

## Technical Context

**Language/Version**: Go 1.27; TypeScript with Vue 3; Go HTML templates.

**Primary Dependencies**: Gitea's chi routing, XORM, Git command wrappers and receive hooks, existing `modules/glob`, commit status and pull-request services, Vue 3, Fomantic-UI and Tailwind utilities.

**Storage**: XORM models on all supported SQL databases, with a new ordered `modelmigration` migration. Encrypt external-check shared secrets with the existing `modules/secret` helpers. Persist ruleset, request, check-run, and Insights records separately from existing protected-branch records.

**Testing**: Backend unit tests beside model/service logic, SQLite-backed tests, `tests/integration/` for Git pushes and merges, and Vitest for interactive frontend behavior. Migration coverage follows `docs/testing.md`.

**Target Platform**: Self-hosted Gitea server on supported operating systems and SQL databases; supports both SSH and HTTP Git receive paths.

**Project Type**: Go web application and Git hosting service with TypeScript/Vue frontend.

**Performance Goals**: Ruleset matching and local checks run within the existing receive/merge request path without unnecessary Git subprocesses. Secret scanning skips binary and over-1-MB files. External checks use the configured 10-second default timeout and execute asynchronously so an unavailable policy service does not hold a Git receive hook open through retries.

**Constraints**: All applicable active rulesets and existing branch protection must pass. Evaluate mode records would-fail outcomes without blocking; Disabled mode is not evaluated. External calls must use Gitea's outbound egress policy and redirect limits. Rule Insights retention defaults to 180 days. Finding displays mask the matched credential text while retaining actionable file, line, commit, and secret-type details.

**Scale/Scope**: Up to 75 rulesets per owner by default; organization rulesets can match many repositories. Evaluation and Insight queries must be indexed by repository, owner, ruleset, creation time, actor, outcome, and ref. This release does not convert existing branch protection, scan old repository history, or add a public REST API.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains template placeholders rather than ratified principles, so it supplies no enforceable gates. The design follows the repository guidance: model/service/router dependency direction, XORM migrations, existing Git hook and pull-request flows, Gitea's Go-template/Vue conventions, and the egress policy for outbound requests. No constitution gate violation is identified.

*Gate: PASS — no ratified project constitution constraints are present; repository architecture and security constraints are reflected above.*

## Project Structure

### Documentation (this feature)

```text
specs/001-ruleset-push-protection/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── git-receive.md
    └── external-check.md
```

### Source Code (repository root)

```text
modules/setting/ruleset.go                 # operator settings
models/ruleset/                             # persistence and query helpers
modelmigration/v1_27/<next migration>.go   # additive schema migration
services/ruleset/                           # target matching, evaluation, scanning, bypass, checks
services/pull/check.go                     # merge eligibility and required ruleset checks
services/pull/merge.go                     # final merge protection validation
routers/private/hook_pre_receive.go        # synchronous enforcement before refs move
routers/private/hook_post_receive.go       # accepted outcome recording and check scheduling
routers/web/org/setting/                   # organization ruleset administration and Insights
routers/web/repo/setting/                  # repository rulesets and external-check configuration
templates/org/settings/                    # organization ruleset and Insight views
templates/repo/settings/                   # repository ruleset and Insight views
templates/repo/                            # blocked-push explanation and bypass request views
web_src/js/features/                       # interactive ruleset forms and Insight filters
custom/conf/app.example.ini                # documented operator settings
tests/integration/                         # receive, merge, and permission behavior
```

**Structure Decision**: Add a dedicated `models/ruleset` and `services/ruleset` domain instead of expanding `models/git.ProtectedBranch`. Keep existing branch protection intact and evaluate it alongside all matching rulesets. Git receive enforcement remains in the private hook layer; merge eligibility remains in `services/pull`; web pages use existing organization/repository routers and templates. No public API surface is specified, so this plan defines the Git receive and external-check contracts only.

*Post-design gate: PASS — the Phase 1 design still follows the available repository guidance and introduces no constitution violations.*

## Complexity Tracking

No constitution violations require justification. The dedicated domain package and persisted evaluation records are needed for organization ownership, multi-target matching, separate rule outcomes, request decisions, retention, and queryable Insights.
