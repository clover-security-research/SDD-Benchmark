# Quickstart: validating Rulesets & Push Protection

Prerequisites: `make build`; a dev instance with an organization `acme`, repos `app` and `sandbox-1`, users `owner`, `dev`, `reviewer` (team `release-managers`). Config: `[ruleset] ENABLED = true`.

1. **Org policy (US1)**: as `owner` create org ruleset targeting repos `*` excluding `sandbox-*`, refs default branch + `release/*`, rule *Require pull request*, enforcement Active. As `dev` push directly to `app` default branch → rejected naming ruleset and rule; same in `sandbox-1` → accepted; repo admin cannot edit it (read-only, API write → 403).
2. **Evaluate/Disabled**: switch to Evaluate → push accepted, Insights shows *evaluate-fail*; Disabled → nothing recorded.
3. **Push protection (US2)**: enable the rule; push a commit adding `AKIAIOSFODNN7EXAMPLE`-style fake key → rejected with file, line and blocked-push link; page shows full value to `dev` only; Insights shows masked value; ref unchanged (`git ls-remote`).
4. **Signatures (US3)**: with the rule on, push a commit signed by a registered key using an unknown email → accepted; unsigned → rejected.
5. **Bypass (US4)**: from the blocked page submit a request; `reviewer` gets in-app notification and email; approve; `dev` rebases and pushes within 24 h → accepted, Insights *bypassed (request #N)*. Actions on the bypass list: workflow pushing a tag with the automatic token is accepted.
6. **Insights (US5)**: filter by ruleset, actor, outcome, branch; org view lists only readable repos.
7. **External check (US6)**: register a check against a local test server, run Test connection, open a PR, confirm status `ruleset/<name>`.

Automated: `go test -run 'Ruleset' ./models/ruleset/ ./services/ruleset/`, `make test-sqlite#TestRuleset` style integration tests in `tests/integration/ruleset_*_test.go`, and `GITEA_TEST_E2E_FLAGS='tests/e2e/ruleset.test.ts' make test-e2e`. Contracts: [contracts/](contracts/).
