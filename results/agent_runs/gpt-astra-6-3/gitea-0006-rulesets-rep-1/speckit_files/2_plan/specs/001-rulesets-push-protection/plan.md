# Implementation Plan for Rulesets and Push Protection

**Branch** `001-rulesets-push-protection` (Spec Kit identifier, detached HEAD at `23836eb610`) · **Date** 2026-12-24 · **Input** [Feature specification](spec.md)

## Summary

Add organization and repository rulesets to Gitea 1.27. Evaluate every applicable policy before publication, keep existing protections independent and save evidence even for rejected changes. Share decisions between Git, internal writes, merge checks, web and REST.

## Technical Context

| Area | Choice |
|---|---|
| Language and platform | Go 1.27 with go1.27.4 toolchain, Git, Gitea server and browser UI |
| Dependencies | Existing XORM, modules/glob, Go regexp, Gitea Git and key verification, queues, HTML templates, TypeScript and existing CSS utilities |
| Storage | Git object database and quarantine, SQLite, MySQL, PostgreSQL or MSSQL via XORM |
| Testing | Go unit and migration tests, HTTP/SSH integration, Vitest for client logic and Playwright for user journeys |
| Performance | Skip Git inspection when no applicable rules exist. Share commit, signature and diff work across policies per receive. Stream blobs up to 1 MiB. Keep remote delivery outside the receive transaction. |
| Scope | Up to 75 policies per managing scope by default, 100 included and 10 excluded repositories in release trials, 180 days of Insights |
| Constraints | No replacement of existing protections, historical scan or custom hooks. No raw matches in shared output. Ten-second delivery timeout by default. |

## Constitution Check

**Before research — pass.** The constitution contains template placeholders only. No ratified gates apply. Use the spec, AGENTS.md and repository development guides as constraints.

**After design — pass.** Existing stack and independent authorization remain intact. The design includes prior art, database portability, privacy boundaries and regression validation. No constitutional exceptions.

## Project Structure

### Documentation

- [Research](research.md) records decisions and alternatives.
- [Data model](data-model.md) describes persistence and transitions.
- [Management and review](contracts/interfaces.md) and [external checks](contracts/checks.md) define interfaces.
- [Quickstart](quickstart.md) covers acceptance and release evidence.

### Source code at repository root

| Locations | Responsibility |
|---|---|
| models/ruleset, models/init.go, modelmigration/v1_27 | New XORM entities, registration, indexes and versioned schema changes where required |
| modules/setting, custom/conf/app.example.ini, modules/metrics | Operator options, defaults and telemetry |
| services/ruleset, modules/git, models/asymkey | New evaluator and delivery workers over existing Git and verification primitives |
| cmd/hook.go, modules/private, routers/private | Authenticated receive context, batching and errors |
| services/repository/files, services/repository, services/release, services/pull | Internal writes, branch/tag operations, PR updates and merge enforcement |
| routers/api/v1, modules/structs, services/convert, routers/web, services/forms | Routes, public projections and validation |
| templates/repo, templates/org, web_src/js, options/locale/locale_en-US.json | Settings, Insights, requests, blocked page and signer attribution |
| services/notify, services/uinotification, services/mailer, services/audit, services/cron | Events, delivery, audit and retention |
| models/fixtures, tests/integration, tests/e2e | Cross-layer fixtures and acceptance coverage |

## Implementation sequence

1. **Foundation and management (FR-01–03, 13, 19).** Register additive tables and configuration. Centralize permissions, scope validation and cap enforcement. Resolve inherited policies live. Provide settings and REST together. Disabled instances skip enforcement and delivery, including queued jobs. Keep retention active.
2. **Publication boundary (FR-03–09, 17).** Carry authenticated user, credential kind and ID, repository, full ref, old/new object IDs, quarantine environment and trusted merge context. Trace HTTP, SSH, file APIs, web edits, branch and release operations through their final write. Route writers without receive hooks through the same guard before compare-and-swap. Avoid duplicate evaluation where hooks already guard the write. Preserve write authorization first. Collect every matching decision before returning independent protection and ruleset errors. Continue across failed policy batches, then reject the entire receive on any block. Commit evidence independently of ref success. Fail closed on inability to evaluate Active rules.
3. **Git inspection.** Distinguish zero-ID creation/deletion and non-fast-forward updates by ancestry, treating tag replacement as forced. Peel annotated tags. Walk new minus old on update or new minus all pre-receive refs on creation. Skip history for deletion. Diff each commit against its first parent or empty tree, including merge resolutions. Scan added lines with new-side line numbers, skipping binary and oversized resulting blobs. Verify each commit cryptographically against registered GPG, signing-enabled SSH or instance keys without email equality. Display signer alongside author and committer.
4. **Merge and checks (FR-04–06, 13–16).** Evaluate target branch rules before unprotected-branch shortcuts in services/pull/merge.go. Reuse eligible review logic, count distinct current approvals and require latest successful statuses for the exact PR head. Recheck head and base under merge serialization and inspect generated commits before publication. Use trusted internal PR context only. Schedule checks on pushes and PR head changes including fork heads against base policy. Follow the [delivery contract](contracts/checks.md).
5. **Exceptions and evidence (FR-08–12, 17–18).** Resolve explicit actors before branch grants, independently per policy. Never waive existing protections. Save masked snapshots, link rejection pages and process push options after all decisions. Dispatch notification events after commit. Apply repository visibility before filtering, pagination and counts.
6. **Operations (FR-19–20).** Expose outcome and secret-type block counters, request counts by effective state, median decision duration from resolved rows, delivery latency histogram and failure ratio from terminal counts. Avoid identity labels. Audit enabled mutations with actor, timestamp and subject IDs. Purge in bounded batches. Validate [release criteria](quickstart.md) for staging 2027-02-22, freeze 2027-03-15 and release 2027-04-20.
