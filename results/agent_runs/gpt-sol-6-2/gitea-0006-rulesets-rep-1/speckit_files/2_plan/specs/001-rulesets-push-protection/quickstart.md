# Validate rulesets on a development instance

Run these scenarios after implementation. Use Git and Git LFS, the Go toolchain in `go.mod`, Node and pnpm from `package.json`, and a disposable SQLite instance. Use only synthetic credentials and a local test service explicitly allowed by the instance outbound policy.

```sh
make help
make build
./gitea web --work-path "$(mktemp -d)"
```

Open the URL emitted by the server, finish setup with SQLite and create an administrator. Create an organization with two production repos and an excluded sandbox, a reviewer team, a contributor and a reader. Seed each repository and use the [interface contracts](contracts/interfaces.md) for management and API parity checks.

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
