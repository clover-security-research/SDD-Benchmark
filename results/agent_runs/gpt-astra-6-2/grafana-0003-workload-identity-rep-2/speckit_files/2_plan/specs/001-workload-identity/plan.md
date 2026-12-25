# Implementation Plan: Workload Identity for Service Accounts

**Feature** `001-workload-identity` · **Checkout** detached HEAD · **Date** 2026-12-25 · **Input** [feature specification](spec.md)

## Summary

Add a sessionless OIDC exchange for CI jobs and pods. Managers delegate trust on individual service accounts. Grafana verifies the presentation, evaluates eligible policies, and issues a short-lived signed credential bound to one org. Exchange performs the database work needed to make bearer authentication local on every replica. Deliver the backend contract first and the management UI in a separate frontend PR.

## Technical Context

| Area | Design baseline |
| --- | --- |
| Language and runtime | Go 1.27.4, TypeScript 6, React 19, pinned Node and pnpm workspaces |
| Dependencies | Existing go-jose, JMESPath, Grafana authn/accesscontrol, Wire, secrets and signing-key services, Redux Toolkit Query patterns, Grafana UI, Prometheus |
| Storage | Grafana SQL store and migrations for SQLite, MySQL and PostgreSQL. Separate policies, org preferences, exchange history and short-lived coordination state |
| Target | Grafana OSS, self-managed and multi-replica Cloud/Enterprise, browser management UI and external automation clients |
| Testing | Go unit and auth middleware tests, synctest for clock-driven behavior, database matrix integration tests, React Testing Library/Jest, Playwright and fleet load validation |
| Scale and limits | 2,000 authenticated requests/s without authentication SQL. 20 policies/account, newest 500 attempts/account, 600 exchanges/minute per issuer/subject by default |
| Compatibility | Preserve existing service-account and human authentication. Feature toggle workloadIdentity plus default-off instance setting. Separate org opt-out. Current policy/account state controls issuance, signed credentials remain valid to expiry |

## Constitution Check

Before research, the constitution in `.specify/memory/constitution.md` contains unratified template fields. It imposes no concrete project gates. Apply the supplied repository instructions for scoped permissions, existing code patterns, tests, generated files, separate backend/frontend PRs and instrumentation conventions.

After design, these checks pass at planning scope. Backend changes use existing authn, SQL and service-account seams, UI changes follow the service-account pages, and cross-project contracts have explicit owners. The validation guide covers authorization, storage compatibility, zero authentication reads and regressions. Implementation and runtime gates will be exercised when code exists.

## Project Structure

| Repository path | Planned change |
| --- | --- |
| specs/001-workload-identity/ | [Research](research.md), [data model](data-model.md), [HTTP contract](contracts/http.md), [client contract](contracts/clients.md) and [validation guide](quickstart.md) |
| pkg/services/serviceaccounts/ | Add workloadidentity domain package, account-scoped management handlers under api and persistent operations under database |
| pkg/services/sqlstore/migrations/ | Add portable tables/indexes and transactional constraints. Exercise all supported dialects |
| pkg/services/authn/clients/ and pkg/services/authn/authnimpl/ | Reserve workload bearer prefix and construct a service-account identity with its signed org role and permission snapshot |
| pkg/services/accesscontrol/ossaccesscontrol/ | Extend resource action sets and org-admin grants |
| pkg/setting/, conf/defaults.ini, pkg/services/featuremgmt/ | Parse operator settings, register toggle and expose effective capability to authorized UI |
| pkg/server/, pkg/middleware/loggermw/ | Wire services and pruning worker, propagate verified run attribution into request completion logs |
| public/app/features/serviceaccounts/, public/app/routes/, public/app/types/accessControl.ts | Policy editor and presets, history and recheck, scoped capability metadata, org settings and navigation |

## Implementation sequence

1. Establish SQL ownership, keys, settings and service contracts. Expose instance enablement, maximum lifetime (12h), discovery TTL (15m), rate and retention. Validate positive limits at startup. Regenerate Wire and feature flags with repository make targets.
2. Implement discovery, check issuer, candidate evaluation and issuance as one shared service. Use exact issuer, audience membership and all conditions. Apply deterministic ranking and current-snapshot revalidation before issuing. Commit success history before returning a credential. Use the same evaluator in diagnostic mode without signing.
3. Add prefix-specific authentication and request attribution. Bind namespace, query and header org selectors. Verify the whole auth middleware path for zero reads and both legacy and Kubernetes-style endpoints. Verify enterprise access control honors the mapped role and scoped grants.
4. Add scoped management APIs, opt-out, pruning and observability. Register exchange counters by issuer kind/outcome, duration histogram in seconds, fetch failures by kind and issued counts by role. Use a fixed unknown kind. Emit one workloadidentity log per attempt, including unattributable failures. Enterprise audit consumes success and policy mutation events. Correlate requests by jti and available repository/ref/run ID, project path/pipeline ID and subject. Keep raw presentations out of logs, audit, metrics and client DTOs.
5. Deliver React pages separately. Add Trust policies and Exchanges beside Tokens. Provide add/edit, enable/disable/delete, live condition preview, editable audience, role and lifetime, and explicit empty-condition trust summary. GitHub suggests repository/ref/environment, both GitLab options project_path/ref, Kubernetes sub with optional pasted keys, generic OIDC a custom URL. Render bounded diagnostic text safely. Gate controls by account permissions. Place org Settings before the dynamic account route under Administration → Users and access → Service accounts.
6. Validate the client releases against the published contract. Target GitHub Action and Terraform public preview with Grafana 13.2 on 2027-02-10, Cloud enablement on 2027-03-01 and GA with 13.4 on 2027-05-12. Roll back new issuance via instance or org setting. Preserve verification keys through outstanding expiry. Track SC-001 and SC-005 in observed manager/job-author sessions. Measure SC-002 with privacy-preserving stack-level adoption among active Terraform stacks by end of Q3 2027 and SC-003 against the annual 4,870 revocation baseline; keep stack and workload IDs out of Prometheus labels.
