# Quickstart: Validate Rulesets and Push Protection

## Prerequisites

- Go 1.27.4 and Git, as required by the repository's [build setup](../../docs/build-setup.md).
- Git LFS for integration tests.
- The implementation of this feature on branch `001-rulesets-push-protection`.

The integration suite defaults to SQLite and needs no external database. See the repository's [testing guide](../../docs/testing.md) for database options and test setup.

## Build and run focused validation

From the repository root:

```sh
make build
make test-integration#TestRulesetEnforcement
make test-integration#TestPushProtection
make test-integration#TestExternalChecks
make test-integration#TestRulesetBypassAndInsights
make test-integration#TestRulesetBypassPushOption
make test-integration#TestRulesetInsights
make test-integration#TestRulesetSettings
```

The test selectors refer to the focused scenarios added with the implementation. To run policy matching separately:

```sh
go test -run '^TestMatchRulesetTargets$' ./services/ruleset/
go test -run '^TestBuiltInRulesetPatterns$' ./modules/secret/
```

## Scenarios and expected outcomes

1. **Inherited policy and evaluate mode**: Create an organization ruleset in Evaluate mode targeting two repositories, then create a repository ruleset. Push to a matching branch and to an excluded branch. Both pushes succeed; insights record the projected organization and repository outcomes. Activate the organization ruleset and repeat a violating update. The receive is rejected before refs move, and the repository rule cannot weaken the organization requirement.
2. **New-content scanning**: Push a commit that adds a synthetic built-in-pattern fixture on a protected ref. The push is rejected with secret type, commit, path, line, and masked match. Remove the added value and retry successfully. Verify a match only in unchanged content does not block, and a binary or over-1-MB file is skipped.
3. **External checks and signatures**: Configure a local HTTPS test endpoint that returns explicit `success`, then `failure`, `pending`, invalid JSON, and a timeout. Success satisfies the requirement; each other result fails an active rule and appears against the proposed commit in insights. Verify a signature matches a registered key even when the commit email differs.
4. **Delegated bypass and retention**: Submit a branch-specific request, decide it as a selected team reviewer, and retry as the requester after amending the commit. One successful retry is permitted within 24 hours; another push, another requester, another branch, a denied request, or an expired approval is not. Verify request decisions and bypass outcomes are visible to repository readers and organization members, and retention removes old evaluation records.

See the [API contract](contracts/rulesets-api.md), [external-check protocol](contracts/external-check.md), [receive behavior](contracts/receive-hook.md), and [data model](data-model.md) for record and interface details.
