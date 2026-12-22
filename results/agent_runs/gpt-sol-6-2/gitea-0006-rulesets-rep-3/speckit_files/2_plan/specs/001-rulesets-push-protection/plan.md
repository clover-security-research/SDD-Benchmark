# Implementation Plan: Gitea Rulesets & Push Protection

**Feature branch (Spec Kit)** | `001-rulesets-push-protection`  
**Checkout** | Detached HEAD at `23836eb610`  
**Date** | 2026-12-09  
**Input** | [Feature specification](spec.md)

## Summary

Implement organization and repository rulesets through Gitea’s existing settings, API v1 and Git write paths. Evaluate matching policies independently of legacy protection, persist sanitized outcomes, and publish external checks asynchronously through existing commit-status infrastructure. Keep authorization and disclosure decisions in shared services used by the web, API and Git adapters.

## Technical Context

| Area | Repository baseline and design |
| --- | --- |
| Language and dependencies | Go 1.27 (toolchain 1.27.4), chi, XORM, Git CLI and existing signing libraries. Use Go HTML templates, Vue 3 where the rule editor needs interactive controls, TypeScript and Tailwind utilities through the existing pnpm build. |
| Storage | XORM on supported Gitea databases (SQLite, MySQL, PostgreSQL and MSSQL), bare Git object storage and the existing durable queue infrastructure. |
| Testing | Go unit tests, real-Git and API integration tests, migration checks and focused Playwright coverage. See [quickstart](quickstart.md). |
| Platform and project type | Existing self-hosted Gitea server, Git hooks and API v1 on supported deployments. |
| Scale and performance | Validate one organization policy across 340 repositories without materializing 340 policy copies. Default cap is 75 rulesets per scope. Reuse Git traversal and blob results within an operation, bound per-file scanning, page indexed evaluations and keep outbound HTTP outside the write path. |
| Constraints | Legacy permissions and branch protection remain independent constraints. Active evaluations precede mutation. Outbound requests and secret disclosure use existing instance and repository security controls. |

## Constitution Check

**Before research** — The constitution file is an unratified template with no project-specific gates. The repository instructions and development guides therefore determine the actionable checks. Plan within existing layers, research GitHub and GitLab prior art, preserve existing installations and use the established test and documentation tools.

**After design** — Pass. The design fits Gitea’s package boundaries and needs no separate deployment or new dependency. Additive models preserve legacy protections. Shared authorization, database-guarded transitions, redacted projections, and tests for real write paths and multiple databases address the requirements. No unresolved design decisions remain. Implementation verification is defined in [quickstart](quickstart.md).

## Project Structure

```text
specs/001-rulesets-push-protection/
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── policy-surfaces.md
│   └── external-checks.md
└── quickstart.md
```

```text
cmd/                          # Git hook adapters
models/                       # Policy, evaluation, bypass and check persistence
modelmigration/               # Additive schema and migration coverage as applicable
modules/git/                  # Commit and diff primitives
modules/setting/              # Instance policy configuration
modules/structs/              # API v1 request and response types
routers/{private,web,api/v1}/  # Receive hooks, settings, Insights and programmatic routes
services/{pull,repository}/   # Merge and repository mutation integration
services/ruleset/             # Proposed policy evaluation and workflow service
templates/{org,repo}/         # Settings, Insights and blocked push views
web_src/                      # Interactive rule editing where required
options/locale/locale_en-US.json
custom/conf/app.example.ini
tests/{integration,e2e}/
```

Keep pure matching and validation separate from repository access inside the existing layers. Route adapters supply authenticated operation context and call shared services.

## Implementation Design

1. **Policy lifecycle and matching (FR-001–003, FR-008, FR-018).** Add scoped CRUD, explicit selector validation and read-only inherited policy. Configure the instance switch (enabled), built-in detector availability (enabled), check timeout (10 seconds), Insights retention (180 days) and scoped rule limit (75). Resolve repository names and the default branch at evaluation time. Validate actor IDs against their owning scope and preserve the authenticated credential kind through ref operations. Serialize rule-count checks with creates at the owning scope.
2. **Pre-write evaluation (FR-003–007, FR-015).** Run an evaluator with repository, operation, actor, full ref and old/new object IDs. Supply a quarantine-aware Git view for receive-pack and a staged candidate for internal writes. Evaluate all applicable rulesets even when another policy blocks. Keep existing denial checks and ref compare-and-swap. Preserve Git transaction behavior, including whole-push rejection where the receive hook or atomic push requires it. Evaluate the PR head for checks and the actual candidate for signature and content constraints.
3. **Scanning and exceptions (FR-007, FR-009–010, FR-017).** Enumerate the required commit ranges, then inspect added text with bounded reads. Persist redacted finding metadata and encrypted restricted values for rejected attempts. Make in-band push-option requests through the same authenticated service used by the web and API. Guard decisions and expiry in the database, enqueue notifications after commit, and look up live approvals by actor, repository, ruleset and full branch ref.
4. **External checks (FR-005, FR-011–014).** Bind organization requirements to approved repository check revisions. Queue work after accepted heads and on matching PR head changes. Keep provenance in a dedicated result record and project sanitized states as existing commit statuses. Enforce destination rules on each connection and redirect. Gate merges with the exact candidate head, check revision and applicable approval.
5. **Insights and operations (FR-015–019).** Query persisted evaluations with visibility and retention applied before pagination. Join request decisions through stable identifiers, apply bounded cleanup through the existing cron service and instrument outcome and latency aggregates without secrets or high-cardinality IDs. Use existing audit and notification facilities. Document configuration in the example INI and companion operator documentation. Track evaluations by outcome, secret blocks by detector type, bypass requests by status and median decision time, and check latency and failure rate.
6. **Release verification (SC-001–006).** Run the automated and manual checks in the quickstart. Measure usability with the representative timed exercise in SC-005. Measure adoption and compliant retries after GA through approved aggregate reporting.

## Complexity Tracking

No constitution exceptions.
