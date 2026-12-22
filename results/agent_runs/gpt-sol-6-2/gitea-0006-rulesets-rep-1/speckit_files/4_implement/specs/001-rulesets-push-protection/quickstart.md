# Validate rulesets on a development instance

Run these scenarios after implementation. Use Git and Git LFS, the Go toolchain in `go.mod`, Node and pnpm from `package.json`, and a disposable SQLite instance. Use only synthetic credentials and a local test service explicitly allowed by the instance outbound policy.

```sh
make help
make build
./gitea web --work-path "$(mktemp -d)"
```

Open the URL emitted by the server, finish setup with SQLite using an absolute database path inside the work directory, and create an administrator. Create an organization with two production repos and an excluded sandbox, a reviewer team, a contributor and a reader. Seed each repository and use the [interface contracts](contracts/interfaces.md) for management and API parity checks.

| Scenario | Run and verify |
| --- | --- |
| Layering and ref writers | Set an Active inherited default/release policy and a local Evaluate policy. Try ref creation, deletion, ordinary update and force push over HTTP and SSH. Repeat applicable changes through web/API and try branch rename/default change. Verify production protections, sandbox exclusion, independent legacy blocks and one Insight per matching policy. |
| PR and signing gates | Set two approvals and a required current-head status. Try direct updates and merges with zero, one and two approvals. Test passing Actions/published statuses followed by a head change. Push eligible GPG and SSH signed commits with differing author identity, plus an unsigned fixture. Verify signer, author and committer in Insights. |
| Credential protection | Configure a synthetic custom match and use built-in family fixtures. Push a two-commit sequence adding then removing the match. Inspect the ref with `git ls-remote origin refs/heads/main` before and after. Verify Active blocks and Evaluate records without veto. Check added-line location, masked display, public Insights and private blocked-page access. Verify binary and oversized files are skipped. |
| Review and automation | Request from web, API and `git push -o ruleset.bypass-reason="test exception"` on separate blocks. Check mail and in-product notifications. Submit competing decisions, rebase and push twice as the approved actor. Check wrong actor/ref/repo and simulated expiration via the integration clock fixture. Exercise automatic Actions credentials, SSH deploy keys and HTTPS deploy tokens and verify another policy can still veto. |
| External check | Use a controlled HTTP fixture that validates the HMAC and returns each verdict. Test the connection and open a PR on a preexisting head. Change the head and return the previous result late. Check successful current-head merge, pending retry, timeout/failure, diagnostics limits, denied redirects and rejection of same-name replacement authority. |
| Rollout and operations | Verify upgrade with legacy settings and zero policies, feature-off behavior, Evaluate defaults, rejection at 76 policies per owner and a 340-repository fixture. Check access-filtered pagination, audit events, metrics and retention with aged records. |

```sh
make test-backend
make test-integration
make fmt
make lint-go lint-js lint-css lint-templates
make generate-swagger swagger-validate
```

For focused runs use `make test-integration#TestName` or the repository's Playwright target with `GITEA_TEST_E2E_FLAGS` set to the feature test file. Record the SC-005 usability exercise and SC-006 production adoption and remediation rates separately from CI.

## Validation record

The development instance used SQLite on loopback. Go, Node, and pnpm met the repository's declared versions. The health endpoint reported passing database and cache checks. Git LFS was unavailable in the validation environment, so this instance was used for non-LFS checks.

SC-005 requires people to complete the usability exercise. No participants were available during implementation, and there is no observed usability result.

Start the SC-006 measurement window at general availability. Record adoption at launch and at 30, 60, and 90 days. Report remediation and closure outcomes at 90 days against the launch cohort. These are production measurements and remain pending.

The SQLite smoke test exercised ruleset creation and editing through REST, an accepted Evaluate push with an evaluate-fail outcome, an Active branch-creation veto, and an Active credential veto when one commit added a synthetic credential and the next removed it. The response and stored Insights omitted the synthetic credential. An anonymous browser request rendered the public repository's Insights.

The credential acceptance run rejected the custom match and synthetic AWS, Gitea, GitHub, GitLab, npm, PyPI, Slack, Stripe, and OpenSSH private-key fixtures before the refs changed. The binary and oversized-file controls were accepted. The HTTPS deploy-token run verified write scope, revocation, token-only issuance, actor attribution, and an independent ruleset veto. A controlled loopback check verified the signature over the exact POST body, a same-origin redirect, and redaction of the test response.

The bypass exercise used an inherited organization policy. It verified Git push-option, REST, and web submissions, idempotent resubmission, competing decisions, two approved pushes after rebasing, wrong-ref enforcement, expiration, and an in-product notification. Private Insights returned 404 to an anonymous request. Public Insights returned separate records and an access-scoped count across two one-item pages.

The external check exercise applied an explicitly authorized organization requirement, rejected a merge while the new head had a pending verdict, and accepted it after a successful current-head retry. An active dependency blocked deletion. A same-name replacement received a new check ID.

SC-001 passed with 340 included repositories and two excluded controls. Each included repository rejected the attempted ref creation and recorded the inherited ruleset; both excluded controls accepted the ref creation.

The ref-writer checks covered API default-branch changes, branch rename and deletion, tag creation and deletion, and file edits. The SSH deploy-key push and the automatic Actions job succeeded under their configured exceptions. The Actions job created a version branch and tag, and both evaluations attributed the bypass to the workflow task. Ruleset quota, findings expiry, live-request retention, metrics, and actor-attributed audit records were verified.

A delayed verdict for the previous PR head did not publish over the current head. The repository could not satisfy an inherited requirement with a same-name replacement until the replacement was authorized. An endpoint outside the configured outbound allowlist was rejected.

The PR run rejected merges with zero and one eligible approval and with two approvals but a missing native status. It accepted the merge after the current head passed the status check. Legacy branch protection independently vetoed another update. SSH and OpenPGP signatures were verified with signer identities distinct from author and committer. The web and REST ruleset forms agreed on create, edit, and delete.

The final build, Go lint, template lint, and Swagger 2.0 validation passed.

The local dummy mailer captured both the review-request email and the decision email. No mail was sent outside the test instance.

The pre-rulesets SQLite migration fixture retained its legacy branch protection unchanged and opened with empty ruleset and evaluation tables. With the feature disabled, an existing Active policy left a Git update eligible and no evaluation was written for that push. The feature-off REST routes returned 404.
