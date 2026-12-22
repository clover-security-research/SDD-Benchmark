# Private Plugin Hub validation

Local validation used the detached Grafana checkout at `688b14290a6` with the implementation in the working tree. The configured Git URL rewrite pointed the upstream fetch at an unavailable local repository. Current upstream main was therefore unavailable for the merge and verification required by the quickstart.

## Recorded checks

| Check | Result |
| --- | --- |
| Build | Grafana backend built with Go 1.27.4. The production frontend build passed with Node 26.13.0 and pnpm 12.21.0. |
| Code generation | Feature toggles and OSS Wire generation passed. Enterprise Wire generation requires the product overlay. |
| Database matrix | Targeted Hub and data-source tests passed on SQLite, PostgreSQL, and MySQL. Scenarios included concurrent claims, a reduced concurrency limit, lease fencing, partial rollout retries, protected configuration rollback, and catalog review. |
| Signing and trust | Local fixtures verified signing request replay, legacy unsigned build rejection, verified admission after signing, rotation overlap, retirement, and monotonic offline trust import. Archive and asset checks verified source boundaries across redirects, signed asset bytes, and the selected dependency from its own registered source. The isolated catalog and trust fixtures verified that connected adapters received no calls. |
| Runtime and continuity | Runtime fixture verified signed staging, rejection of an unmanaged runtime ID, and restored files and registration after a rejected activation. Recovery also re-registered the committed runtime from its retained signed archive after an interrupted activation. Separate tests verified preservation of the running version and secured data-source configuration. |
| Frontend | The plugin Jest suite passed with 70 suites and 1,067 tests. Hub component tests also passed on pinned Node 26.13.0. TypeScript and targeted ESLint passed. |
| OSS HTTP smoke test | With `pluginHub` enabled and no product adapter, the running Grafana server returned HTTP 200 from `/api/plugins` and HTTP 404 from `/api/plugin-hub/capabilities` for the same authenticated administrator. |
| Browser | Playwright discovered the gated preview journey in the repository's `various-suite`. A licensed Enterprise account, an entitled Cloud account, and deployed signed fixtures are required to execute product acceptance. |
| Reporting | A synthetic fixture with one completed and one incomplete rollout reported an 8,000 ms median completion time and an 8,000 ms p90 update lag. The isolated fixture emitted zero Hub metrics. |

## Preview and GA evidence still needed

| Measure | Status |
| --- | --- |
| Complete rollout latency and incomplete rollouts | Local aggregate calculation tested. Preview fleet latency and incomplete counts remain unmeasured. |
| p90 eligible update lag | Local aggregate calculation tested. Preview p90 remains unmeasured. |
| Catalog-to-working-data-source first-attempt completion | The gated browser journey is in place. The preview completion rate remains unmeasured. |
| Private publication after 90 days | At Enterprise GA, record the eligible account cohort and count accounts with a first private publication during its first 90 days. Compare the resulting percentage with the 50% target. |
| Instance-wide unsigned-plugin setting after 90 days | Record the unsigned-setting share at enablement. Compare it with the share 90 days later among adopting accounts with comparable reporting. |
| Product parity | Requires concrete directory, entitlement, signing, delivery, and stack-execution bindings in licensed Enterprise and entitled Grafana Cloud environments. |

## Implementation decisions

- The flag uses the requested `pluginHub` name, with Grafana's legacy Go generator and the React flag generator.
- The local executor requires declared dependencies to be present at activation. Dependency prefetch verifies the signed parent and the explicitly selected approved dependency before caching the artifact.
- A successful manual install of a different version clears the prior pin. Recovery of a committed runtime verifies its retained archive against current signing trust.

## Open implementation items

- **T002** The account, entitlement, signer, and stack integration contracts are available. Concrete Enterprise and Grafana Cloud bindings require their product integrations.
- **T045** The local validation above is recorded. Upstream-main validation, preview deployment acceptance, and GA measurements remain open.
