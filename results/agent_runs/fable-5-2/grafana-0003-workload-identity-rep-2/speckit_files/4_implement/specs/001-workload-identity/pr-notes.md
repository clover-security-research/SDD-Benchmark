# PR notes: Workload Identity for Service Accounts

Nothing has been committed or pushed. The repository requires explicit human approval before any `git push`; these notes are the summary to review first.

The work is meant to ship as two PRs because backend and frontend deploy at different cadences. The backend PR must merge first: the frontend reads `config.workloadIdentity` and the `workloadIdentity` feature toggle, both of which the backend PR introduces.

## Backend PR

**What it adds**

- Feature toggle `workloadIdentity` (experimental, off by default, requires restart) and the `[auth.workload_identity]` configuration section (`enabled`, `max_token_lifetime`, `jwks_cache_ttl`, `exchange_rate_limit_per_minute`, `exchange_history_size`).
- Tables `workload_identity_trust_policy` and `workload_identity_exchange`, and a code migration that adds the two new actions to managed roles that already hold the service account `edit` / `admin` action sets.
- RBAC actions `serviceaccounts.trustpolicies:read` and `serviceaccounts.trustpolicies:write`, added to the fixed reader / writer roles and to the per-account Edit (read) and Admin (read and write) levels.
- Package `pkg/services/workloadidentity/` (`wiimpl`, `wiapi`, `database`, `issuer`, `witest`):
  - unauthenticated RFC 8693 exchange at `POST /api/workload-identity/token`;
  - trust policy CRUD, Check issuer, Check policy and exchange history under `/api/serviceaccounts/:serviceAccountId/`;
  - the per-organization switch at `/api/org/workload-identity`.
- Authentication client `auth.client.workload-identity` for `glwi_` bearer tokens and a post-auth hook that applies the token's role.
- Request log attribution (`wiTokenId`, `wiPolicy` and a fixed set of claim fields), four Prometheus metrics, and a cleanup job for exchange history.
- `workloadIdentity` block in the frontend settings, regenerated Wire graph, feature toggle files, migration ID golden file, and Swagger / OpenAPI specs.
- Documentation: configuration reference, HTTP API reference and a new administration page.

**Existing behaviour touched — please review closely**

- `pkg/services/authn/clients/api_key.go`: the API key client's `Test` no longer claims bearer tokens that start with `glwi_`. Without this a rejected workload token would fall through to the API key client.
- `pkg/services/authn/identity.go`: `Identity.GetCacheKey` appends `-wi-<role>` for workload identities. Permission assembly is deduplicated by this key, so two tokens for the same service account with different roles would otherwise share one in-flight result. `SignedInUser.GetCacheKey` is unchanged.
- `pkg/services/authn/authnimpl/registration.go` and `pkg/services/cleanup/cleanup.go`: both providers take one more dependency.
- `pkg/services/serviceaccounts/database/store.go`: deleting a service account also deletes its trust policies and exchange history.
- `pkg/server/wire_core.go` and `pkg/server/bootstrap/wire/sets.go`: the providers had to be added to both sets for Wire to resolve them.
- The generated frontend toggle files (`featureToggles.gen.ts`, `openfeature*.gen.*`) are produced by the backend generator but live under `packages/`; decide which PR carries them.

**Enterprise follow-up (outside this repository)**

- Audit logging on audit-enabled editions must not record the body of `POST /api/workload-identity/token`: it contains the platform token.

## Frontend PR

- Tabs on the service account page (Trust policies, Exchanges) under `public/app/features/serviceaccounts/workloadidentity/`, using RTK Query; trust policy form with GitHub Actions / GitLab CI presets; Check issuer and Check policy dialogs; exchange history; per-organization switch on the service accounts list page.
- New strings in `public/locales/en-US/grafana.json`.
- `WorkloadIdentityConfig` type on the runtime config.

Deviations from the plan's file list, for reviewers:

- Extra files `utils.ts`, `testFixtures.ts` and `OrgWorkloadIdentitySwitch.tsx`.
- The tab bar is only rendered when the workload identity tabs are available, so the page is unchanged when the feature is off. The tabs are hidden for externally managed service accounts.
- The organization switch is shown only to users who hold `serviceaccounts.trustpolicies:write`.
- The toggle is generated with `React: true` so components can read it through the OpenFeature hook.

## Decisions for feature owners to confirm

From research.md:

1. Disabled or deleted service accounts stop working immediately, including for tokens already issued. Disabling a policy or the organization switch does not revoke issued tokens, as specified.
2. A token's role is capped by the service account's current role on every request, so lowering the account's role takes effect immediately; raising it does not raise existing tokens.
3. Exchange history retention uses separate pools for successes, verified failures and unverified attempts, and a failed exchange is described and recorded for at most 10 policies.
4. Unverified attempts appear in a history only when the request named that service account.
5. Outbound fetches refuse link-local addresses and do not follow redirects. Private and loopback addresses remain reachable, so Check issuer can be pointed at internal HTTPS services by anyone with Admin on a service account; the response shown on failure is limited to 2 KiB.
6. A per-client-IP limit applies to unverified exchange requests, in addition to the specified issuer + subject limit.
7. Rate limits and key caches are per replica.
8. The audit pipeline on audit-enabled editions must not record the exchange request body (see the enterprise follow-up above).
9. The service account identifier in the exchange contract is the UID.

Made during implementation:

10. The per-client-IP limiter uses `web.RemoteAddr`, which follows the repository convention of trusting `X-Real-IP` / `X-Forwarded-For`. A client behind a shared address that exhausts the failure allowance gets `429` on every exchange from that address until the allowance refills, including exchanges that would have succeeded.
11. A service account whose role is `None` can exchange; the token carries `None` and the `role` metric label can be `None`.
12. A role mapping that returns an unsupported role fails the exchange and is counted under the `no_match` metric outcome. A role mapping that fails to evaluate or returns nothing falls back to the service account's role.
13. A failure to write exchange history is logged and does not fail the exchange.
14. The authenticated identity carries the token ID, policy UID, service account UID, role and the attribution claims so the role hook and the request logger need no extra lookup.

15. Lowering or disabling a service account reaches already-issued tokens after the existing signed-in user cache expires (a few seconds), the same as for service account tokens.
16. An integer claim larger than a signed 64-bit value never satisfies a condition.
17. Policy, service account and organization names in the no-match description are quoted with Go string quoting, which differs from JSON quoting only for non-printable or non-ASCII characters.

## Verification status

Run on the final tree:

- `go build ./pkg/...`: clean.
- `golangci-lint run --config .golangci.yml` over every changed or added Go package: 0 issues.
- `go test` over every changed or added Go package, plus `./pkg/services/sqlstore/migrations/...` and `./pkg/services/authn/...`: all pass (SQLite only; the Postgres and MySQL matrices were not run).
- `make openapi3-gen`: spec regenerated and valid.
- Frontend (before the last backend changes, frontend files untouched since): jest for `public/app/features/serviceaccounts` passes (63 tests), `tsc --noEmit` and the packages typecheck pass, eslint and prettier clean on the touched files. Repo-wide `pnpm lint` was not run.
- quickstart.md Scenarios 1 to 7 and the observability check were walked through over HTTP against a locally built server and a local HTTPS test issuer; every API-observable expectation held, and neither `glwi_` tokens nor platform tokens appeared in the server log or the database file. The browser steps (preset form, tabs, dialogs, hidden controls) were not exercised in a browser; they are covered by the jest tests only.
- The documentation pages were not built with the docs toolchain.
