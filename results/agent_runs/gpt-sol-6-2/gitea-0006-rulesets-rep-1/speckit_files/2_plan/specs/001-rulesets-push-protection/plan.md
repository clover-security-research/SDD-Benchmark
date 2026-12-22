# Implementation Plan: Gitea Rulesets & Push Protection

**Feature** `001-rulesets-push-protection` | **Checkout** detached at `23836eb610` | **Date** 2026-12-09 | [Specification](spec.md)

## Summary

Add one ruleset evaluator for organization and repository policy, enforce it before ref changes, and record an outcome for each matching policy. Layer it alongside legacy protection. Add management, blocked-push and Insights views, delegated approvals, and asynchronous current-head external checks.

## Technical Context

| Area | Approach |
| --- | --- |
| Languages | Go 1.27 (toolchain 1.27.4), Go HTML templates, TypeScript and existing Vue components where applicable. Node ≥22.18 and pnpm 12.17.0. |
| Dependencies | Existing Git commands and hooks, XORM, router and context middleware, queue, notification, mail, audit and metrics facilities. |
| Storage | Existing SQLite, MySQL, PostgreSQL and SQL Server support. Register models and append versioned migrations in the checkout's current migration registry. |
| Platform | Existing Gitea server, Git clients over HTTP and SSH, browsers, Actions and authorized external HTTP services. |
| Testing | Go unit and integration tests, SQLite-first migration and upgrade coverage, targeted Playwright scenarios and a local HTTP fixture. |
| Performance | Demonstrate 340 repositories under one policy. Fetch rules by owner, skip Git work when no enabled policy matches, reuse commit evidence across policies, bound blob reads and keep HTTP off the ref write path. |
| Constraints | Preserve legacy behavior and ref atomicity. Preserve repository authorization and avoid credential disclosure. Retention defaults to 180 days, the owner limit to 75 and outbound timeout to 10 seconds. Feature and built-ins default enabled. |

## Constitution Check

The constitution is the unfilled Spec Kit template and defines no ratified gates. Apply repository contribution, layering, migration, testing and style conventions. Phase 0 uses GitHub and GitLab prior art and the existing Gitea entry points. Phase 1 keeps the design in the current application, reuses authorization and outbound controls, and tests compatibility and access boundaries. No gate violations identified.

## Project Structure

- `models/`, `modelmigration/` and `modules/setting/` hold the policy entities, migrations and operator settings.
- Plan a policy service under `services/ruleset/`. Its callers include `routers/private/hook_pre_receive.go`, the ref writers in `services/repository/` and `services/release/`, and merge flows in `services/pull/`.
- Add management and read routes under `routers/web/` and `routers/api/v1/` with matching templates, API types in `modules/structs/`, and strings in `options/locale/locale_en-US.json`.
- Reuse `services/repository/commitstatus/`, `services/notify/`, `services/audit/`, `services/cron/` and `modules/metrics/`.
- Use colocated unit tests, `tests/integration/` and `tests/e2e/`. See [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md) and [validation](quickstart.md).

## Implementation Design

1. **Policy and persistence (FR-001–004, FR-019).** Add settings, DB registration, empty-on-upgrade migration, validation and scoped policy queries. Match repository, target kind and ref using the proposed operation and current owner. On repo rename or transfer, re-resolve inheritance and make the policy transition visible to the affected owners. For ref rename and default-branch changes, evaluate affected source and destination identities under the inherited policy, using the settings snapshot at the mutation boundary.
2. **Enforcement (FR-003–009, FR-016).** Pass the actor credential, old/new IDs, ref, Git environment and trusted PR context into one evaluator. Pre-receive covers HTTP, SSH and hook-driven internal pushes. Keep the existing permission and legacy protection decisions. Evaluate all authorized attempted refs and matching policies before returning policy rejection. Guard branch and release operations that mutate refs directly and cover API/web default-branch changes. Match decisions to the exact old/new IDs written by each path. Validate merges in the final push with the actual generated commit and trusted PR context, recheck the current head, and reuse Gitea review eligibility and head status selection. Use advisory merge UI checks without creating duplicate Insights rows. Compute commit evidence from the old tip or repository reachability for new refs. Scan eligible added lines in each commit, checking merge-resolution additions without re-scanning inherited unchanged lines. Ship 40 built-in patterns across specified families and support validated custom patterns. Reuse signing primitives and indexed key lookup, keeping ruleset key identity separate from legacy signature trust.
3. **Actor bypass and review (FR-009–012).** Reuse authenticated user, team, role, SSH deploy key and automatic Actions identities. Add repository deploy-token issuance, revocation and Git HTTPS authentication with write permission scoped to the repository. Keep bypass policy-local. Store blocked evaluations even when Git rejects the update. Bind requests to the submitter's authorized blocked evaluation. Use the parsed Git push option on new branch-push rejections with reviewers. Resolve reviewer/team access at request and decision time. Persist a first-wins decision before sending notifications and evaluate approval lifetime at authorization time.
4. **External checks (FR-006, FR-013–015).** Schedule deliveries through the queue from accepted matching pushes and PR creation, synchronization and retargeting notifications. Persist runs before dispatch and make retries idempotent. Evaluate against the trusted verdict for the exact current head and authorized revision. Protect the reserved commit status namespace and publish through the existing service. Reuse webhook egress and proxy controls for tests and live calls. Apply timeout, redirect and retry limits, sign outbound payloads and sanitize trace and display data. Refuse removal of a check referenced by an active requirement until the dependency is deliberately changed by its owner.
5. **Management, visibility and operations (FR-001–002, FR-010–011, FR-013, FR-016–020).** Use identical service authorization for web and API. Filter organization Insights by current repository access before pagination and totals. Render only safe snapshots, with submitter/reviewer-only detail for blocked pages and appropriate request privacy. Use localized notifications and existing audit recording with real actor attribution. Register bounded metrics for outcomes, secret type, request state/decision latency and check latency/failures. Purge expired Insights and findings through cron. Track rollout adoption, linked remediation and explicit case closure for SC-006.
6. **Verification.** Cover legacy/no-rules and feature-off behavior, access and rollout limits, all ref mutation entry points, race-sensitive approvals, external delivery and stale verdicts, and credential redaction. Regenerate Swagger and run formatting and scoped lint targets with code changes. Use the validation guide for release acceptance and treat usability and 90-day rollout targets as separate measurements.
