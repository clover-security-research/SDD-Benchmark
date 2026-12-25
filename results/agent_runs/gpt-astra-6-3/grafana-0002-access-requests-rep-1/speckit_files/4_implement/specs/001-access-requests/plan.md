# Implementation Plan: Access Requests and Just-in-Time Access

**Branch** `001-access-requests` (Spec Kit identifier, detached HEAD at `688b14290a6`)  
**Date** 2026-12-24  
**Input** [Feature specification](spec.md)

## Summary

A Grafana Go service resolves restricted links, obtains independent review or verified schedule approval, and applies ordinary Grafana access for a bounded window. A shared React flow follows the request from preview through activation and reversal. Durable SQL history connects all channels and makes recovery possible after a restart.

## Technical Context

- **Language and versions** Go 1.27.4, TypeScript 6, React 19.2.8, Node 26.13.0 and pnpm.
- **Dependencies** Grafana HTTP routing, Wire, accesscontrol, org and team services, secrets, HTTP client, notifications, ngalert contact points, Prometheus, Grafana UI, Emotion useStyles2 and RTK Query.
- **Storage** Additive sqlstore migrations for SQLite, MySQL and PostgreSQL. No separate broker.
- **Testing** Go testing/synctest, SQL matrix TestIntegration suites, Jest with React Testing Library and Playwright.
- **Platform and scope** Grafana OSS, Cloud and Enterprise web deployments including multiple replicas. Five target types, four decision channels and org-scoped queues. Page lists, batch due work and index deadlines.
- **Performance** Median submission to verified use under 60 seconds including fallback for eligible responders. Under normal operation every expiry completes within one check interval. Schedule by deadline with reconciliation more frequently than the interval to leave processing time.
- **Constraints** No standing elevation from failed workflows, no requester votes, no secret disclosure, no changes to unrelated assignments or custom roles. Backend and frontend ship separately.

## Constitution Check

**Before research — pass.** The constitution is an unfilled template with no ratified gates. Apply AGENTS.md conventions for service boundaries, security, tests, generation and separate releases.

**After design — pass.** The design keeps authority in Go, uses existing storage and UI patterns, bounds metric labels and tests tenant isolation, recovery and permission propagation. No new module or service deployment is required. Enterprise audit wiring and provider capabilities require integration verification before rollout.

## Project Structure

### Documentation

- [research.md](research.md) records Phase 0 decisions and alternatives.
- [data-model.md](data-model.md), [contracts/access-requests.md](contracts/access-requests.md) and [quickstart.md](quickstart.md) cover Phase 1.

### Source code at repository root

| Area | Proposed responsibility |
|---|---|
| pkg/services/accessrequests/ | Domain service, SQL store, provider adapters, decision and lifecycle workers, colocated tests |
| pkg/api/ and pkg/server/ | Thin handlers, route registration, Wire providers and background service registration |
| pkg/services/sqlstore/migrations/ | Additive tables, unique constraints and indexes |
| pkg/services/accesscontrol/, pkg/services/org/ and pkg/services/team/ | Assignment coordination, authorizer and identity refresh |
| conf/defaults.ini, pkg/setting/ and pkg/services/featuremgmt/registry.go | Operator settings and feature registration |
| public/app/features/accessRequests/ and public/app/routes/routes.tsx | Shared pages, hooks, polling, localized components and tests |
| public/app/features/{dashboard-scene,folders,datasources,teams,admin}/ | Blocked states, menu actions, policy tabs and administration entry |

Keep provider-specific behavior behind narrow interfaces in the domain package. Use existing permission writers where supported and verify authoritative results across supported storage modes.

## Implementation sequence and coverage

1. **Controls and routing (FR-001–FR-006, FR-008–FR-010, FR-019–FR-020).** Introduce accessRequests toggle and [access_requests] settings. Self-managed enabled defaults false. Set max_duration=8h (hard ceiling 24h), expiry_check_interval=60s, allow_cross_org=true and schedule_freshness=30s. Reject invalid configuration. Require toggle, instance and owning org enablement plus elevation gates at submission and application, including extensions. Preserve history, revoke and cleanup paths through disablement. Resolve configured users and expanded teams or actual home admins when empty. Always include org admins in action eligibility. Exclude requester before quorum and notification checks.
2. **Review and automation (FR-011–FR-015).** Route every decision through the same conditional state transition. Use the contract's destination and identity checks. On submission deliver individual in-app and email notices to resolved reviewers and one configured Slack card. Notify requester in-app and by email after each vote and activation, distinguishing partial, approved, usable and failed. Update Slack after decisions. Isolate delivery retries from authorization.
3. **Activation and removal (FR-016–FR-018).** Follow the model's contribution ledger and conditional reversal. Map data source levels to existing scoped action sets and verify actual enforcement in OSS. Refresh user, team, basic-role and org identity caches after commit. Maintain a shared per-user org generation checked before serving cached authorization on each replica. On mismatch reload identity and permissions with ReloadCache, including existing sessions. Verify representative reads and writes on another replica before rollout.
4. **User experience (FR-001–FR-002, FR-007–FR-008, FR-018, FR-020).** Send anonymous visitors through sign-in with a safe local return path. On restricted 403/404 load preview before replacing the original error. Offer team membership, dashboard menu and global elevation, My requests, state-filtered inbox and timeline. Poll waiting detail every few seconds and navigate once to the canonical owning-org dashboard only on active access. Place policy controls beside Permissions and org controls under Administration → Users and access → Access requests. Include accessible validation, unavailable review, reminder and Extend states.
5. **Accountability (FR-021).** Persist creation, decisions, policy edits, application and reversal outcomes with org, actor, subject and time. Forward sanitized events to Enterprise audit including worker events. Following contribute/backend/instrumentation.md register once with promauto.With(reg). Use grafana_access_requests_current by kind/state and grafana_access_requests_active_grants as gauges from authoritative counts, grafana_access_requests_decision_seconds as a histogram by channel and grafana_access_requests_schedule_errors_total by source. Use fixed enums only. Avoid summing duplicate replica snapshots.

## Release and verification

Regenerate with make gen-feature-toggles and make gen-go after registration, then make i18n-extract for UI strings. Deploy schema and compatible backend everywhere before enabling UI. Keep disabled until [validation](quickstart.md) passes. Roll back by disabling new intake and retaining capable workers until all grants are ended or explicitly reconciled, including permanent memberships. Keep history. Target preview 13.2 on February 10, Cloud March 15 and GA 13.4 on May 12, 2027.

## Complexity Tracking

No constitution exceptions. The assignment ledger and durable delivery records address independent writes and multi-replica recovery described in [research](research.md).
