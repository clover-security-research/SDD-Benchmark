# Quickstart: Validating rulesets

Shapes and messages are defined in [contracts/](contracts/); states and fields in [data-model.md](data-model.md).

## Prerequisites

- Build setup from `docs/build-setup.md`; Git LFS for integration tests.
- For the manual scenarios: `make build`, run `./gitea web`, and create organization `acme` with an owner, a repo admin, a contributor, a `security` team, and repositories `api` and `sandbox-demo`, both initialized.
- For external checks on localhost, set `[security] ALLOWED_HOST_LIST = loopback`.

## Automated checks

```bash
go test ./modules/secretscan/ ./models/ruleset/ ./services/ruleset/ ./services/asymkey/ ./routers/private/
make test-integration#TestRuleset
make test-integration#TestAPIRuleset
GITEA_TEST_E2E_FLAGS='tests/e2e/ruleset.test.ts' make test-e2e
make test-migration
make fmt lint-go lint-js lint-templates generate-swagger swagger-validate
```

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | Create an organization ruleset for `*` except `sandbox-*`, `~DEFAULT_BRANCH`, requiring a PR with 1 approval, without choosing enforcement. Push to `api` `main`. | Push accepted; Insights shows `evaluate-fail`. |
| 2 | Set it Active and push again as contributor, repo admin and site admin. | All rejected; output names ruleset and rule. `sandbox-demo` accepts. |
| 3 | Merge a PR: unapproved; approved by its author's own workflow; approved then pushed to; approved at its head; forced by an admin while unapproved. | Only the approval at the head merges. |
| 4 | As repo admin: rename `api` to `sandbox-x`, change its default branch by web and by API, rename `main`, transfer the repository. | All refused with an explanation; an organization owner succeeds. |
| 5 | Restrict creation of `v*` tags. Create `v1` by push, release page, release API, tag API, and by publishing a bypass user's draft. | All refused. |
| 6 | Activate push protection. Push a commit adding a sample AWS key and a second removing it. Repeat with a `.gitattributes` marking the file `-diff`. | Rejected both times; the blocked page shows type, file, line, preview. |
| 7 | Search the database dump, logs, emails and API responses for the sample value. | Not found. |
| 8 | Open Insights of a public repository signed out. | Failure visible, no location or preview; blocked page is 404. |
| 9 | Push the commit to an untargeted branch, then create a targeted branch from it. | Creation rejected. |
| 10 | Request a bypass, approve it as another team member, rebase and push. Then change the credential and push. | First accepted as *bypassed (request #N)*; second rejected. The requester cannot approve. |
| 11 | Approve a bypass of *Require a pull request*; push together with a ref that is refused, then push alone, then push again. | Refused, accepted, refused. |
| 12 | Require signatures. Push commits signed with a registered SSH key and unknown email; with a committer email of another account; by an account without write access. | Accepted with signer shown; the others rejected with their specific reason. |
| 13 | Name `release.yml` as bypass. Run it from a tag on `main`; from an unreviewed branch; from a PR; run another workflow. | Only the first push is accepted, with a link to the run. |
| 14 | Require an external check. Respond success, failure, 500, invalid JSON, pending; redirect to a denied address. | Merges only on success; no request reaches the denied address; response excerpt visible only to managers. |
| 15 | Post `ruleset/policy-gate` through the status API and through a workflow named `ruleset/policy-gate`. | Refused; rule not satisfied. |
| 16 | Upgrade a database with branch protection and no rulesets. | Pushes and merges behave as before. |

## Performance (SC-007)

Push 100 commits touching 10 files each to a branch covered by a ruleset with all commit rules, 20 times, and compare `git push` time with rulesets disabled. The 95th percentile difference must be at most 2 seconds.
