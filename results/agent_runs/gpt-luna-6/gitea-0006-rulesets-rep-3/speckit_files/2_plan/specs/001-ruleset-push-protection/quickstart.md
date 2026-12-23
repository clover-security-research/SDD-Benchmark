# Quickstart: Validate Organization Rulesets and Push Protection

## Prerequisites

- A development build of Gitea 1.27 with SQLite configured, plus Git LFS for the integration suite.
- One test organization with two repositories and a user who can push and open pull requests.
- An optional deterministic HTTP test server for external-check scenarios. If testing a private address, configure the instance egress allow list as described in [research.md](research.md).
- Use synthetic secret-pattern fixtures only; do not push real credentials.

No ruleset affects a repository until a user creates one. New organization rulesets start in Evaluate mode.

## Build and automated validation

From the repository root:

```bash
make build
make test-backend
make test-integration
make test-frontend
```

The integration suite requires Git LFS. For a focused local run after the feature tests are added, use the repository's documented `go test -run '^TestName$' ./modulepath/` form, replacing the test name and package with the ruleset test under investigation.

Expected result: model/service tests cover matching, rule aggregation, outcomes, expiry, and retries; integration tests exercise real SSH/HTTP pushes and merges; frontend tests cover the settings and Insights forms.

## Acceptance scenarios

1. **Organization targeting and Evaluate mode**: Create an organization ruleset whose repository include/exclude patterns select the two test repositories and whose ref patterns select one branch family. Push a change that would violate one rule. The ref moves, Rule Insights shows a would-fail result, and nonmatching repositories/refs have no event.
2. **Active ref rules and combined policy**: Change the ruleset to Active and push a forbidden delete, force update, or restricted ref creation. The push is rejected before the ref moves and the message names the ruleset, rule, ref, and explanation link. Add a repository ruleset that differs from the organization rule; verify every applicable active rule must pass. Existing branch protection must continue to apply.
3. **Secret scanning**: Push a synthetic recognized credential pattern on an included ref. The push is rejected and the finding identifies type, file, line, and commit with a masked matched excerpt. Repeat with a binary fixture, a file over 1 MB, and a change only to existing lines; those contents are not scanned.
4. **Bypass request**: Submit a reason in the web flow, then repeat with `git push -o 'gitea.ruleset-bypass-request=<reason>'`. A pending request is visible to the configured reviewer team. Decide it from two reviewer sessions and verify only the first decision takes effect. The requester can push the requested ref for 24 hours, including an amended commit; another ruleset still evaluates normally.
5. **Pull request requirements**: Require a pull request, approvals, named checks, and verified signatures. Verify direct updates and merges without the requirements are rejected. Register a GPG or SSH signing key and use a signed commit whose author email differs from the signing-key email; the signature rule follows the key identity.
6. **External check**: Configure an HTTP test service, send the connection test, and verify the shown status and body are bounded to 4 KB. Push to a targeted ref and update a pull-request head; the check appears as `ruleset/<name>`, and pending or failed status blocks merge until success. Return non-success, malformed, timeout, and redirect responses to verify failure handling, configured egress enforcement, redirect limits, retry count, and 1-KB displayed details.
7. **Insights, permissions, and retention**: Generate pass, fail, bypass, Evaluate, and bypass-request events. Verify repository readers can filter repository Insights; organization members can filter across organization repositories; public repository read access exposes only the masked finding excerpt. Confirm actor, ref, revisions, outcome, and per-rule result are recorded, and records older than configured retention are pruned.

## Operator settings

The proposed `[ruleset]` settings are:

```ini
[ruleset]
ENABLED = true
ENABLE_SECRET_PATTERNS = true
EXTERNAL_CHECK_TIMEOUT = 10s
INSIGHTS_RETENTION_DAYS = 180
MAX_RULESETS_PER_OWNER = 75
```

These are instance defaults. The ruleset feature can be disabled by an operator, and the configured secret-pattern toggle, check timeout, retention, and per-owner cap apply before a user creates or updates rulesets.

For the persisted entities and external protocols, see [data-model.md](data-model.md), [Git receive contract](contracts/git-receive.md), and [external-check contract](contracts/external-check.md).
