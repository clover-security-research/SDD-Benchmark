# Quickstart: Validating Rulesets & Push Protection

## Prerequisites
- `make build` (or `make watch`) and a local instance with an organization `acme`, repositories `app` and `sandbox-a`, users `owner`, `dev`, `reviewer` (team `release` in `acme`)
- `[ruleset] ENABLED = true` (the default)

## Automated checks
```bash
go test -run 'TestRuleset|TestSecretScan|TestRefPattern|TestExternalCheck' ./models/ruleset/ ./modules/ruleset/... ./services/ruleset/...
make test-sqlite#TestRuleset        # integration tests in tests/integration/ruleset_*_test.go
GITEA_TEST_E2E_FLAGS='ruleset' make test-e2e
```

## Manual scenarios
1. **Org policy (US1)**: as `owner`, create ruleset targeting repos `*` excluding `sandbox-*`, refs `~DEFAULT_BRANCH`, rule *Require a pull request*; confirm it saved as Evaluate, then set Active. `dev` pushes to `main` in `app` → rejected naming ruleset and rule; same in `sandbox-a` → accepted.
2. **Evaluate (US1.5)**: set to Evaluate; the push succeeds and Insights shows `evaluate-fail`.
3. **Secrets (US2)**: add `push_protection`; commit `AWS_SECRET_ACCESS_KEY=<40 random chars>` to `deploy/env.sh`, push → rejected with file, line, blocked-push link. Open the link as `dev` (full value) and as `reviewer` (404). Remove the line, push → accepted.
4. **Bypass (US3)**: add team `release` as reviewers; `git push -o ruleset.bypass-reason="hotfix"` → pending request; approve as `reviewer`; rebase and push → accepted, Insights shows *bypassed (request #N)*; `dev` approving own request → refused.
5. **Actions (US4)**: add *Gitea Actions* to bypass; run a workflow that pushes with the automatic token → accepted and recorded.
6. **Signatures (US5)**: register a GPG key for `dev`, commit with a different author email and sign → accepted; unsigned → rejected naming the commit.
7. **External check (US6)**: run a stub (`python3 -m http.server`-style handler returning `{"state":"success"}`), register it, push; status `ruleset/<name>` appears. Register `http://169.254.169.254/` → test connection is refused.
8. **Operator (US8)**: set `MAX_RULESETS_PER_OWNER = 2`; third create is refused; set `ENABLED = false` and confirm pages and APIs return 404 and pushes are not evaluated.

## Expected outcomes
Each scenario matches the acceptance scenarios in [spec.md](spec.md); API shapes follow [contracts/rest-api.md](contracts/rest-api.md); wire formats follow [contracts/hook-and-check-protocols.md](contracts/hook-and-check-protocols.md).
