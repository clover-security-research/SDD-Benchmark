# Data Model: Organization Rulesets and Push Protection

## Ruleset

A policy owned by an organization or repository.

- **Fields**: ID, name, owner type and ID, enforcement (`active`, `evaluate`, `disabled`), target configuration, rule configuration, bypass actors, bypass reviewer teams, creator, created/updated timestamps.
- **Relationships**: One owner has many rulesets; a ruleset has many evaluations and bypass requests. An organization ruleset applies to repositories that match its repository targets.
- **Validation**: Name is required and unique within its owner. Enforcement must be one of the three supported values. New organization rulesets default to `evaluate`. Pattern and rule configurations must compile and validate before saving. Repository-owned rulesets cannot weaken organization rulesets.
- **State transitions**: `evaluate` records projected outcomes without blocking; `active` enforces failures; `disabled` is skipped. Organization enforcement can be changed only by an organization owner.

## Target

Stored as ruleset target configuration and resolved for each proposed ref update.

- **Fields**: Ref kind (`branch`, `tag`, or `all`), include patterns, exclude patterns, optional default-branch selector, and for organization rulesets repository include and exclude patterns.
- **Relationships**: Belongs to one ruleset; evaluates against a repository and one ref.
- **Validation**: Each configured pattern must compile with Gitea's `modules/glob`. A target matches only when its include selector matches and no exclude selector matches. Default-branch selection resolves against the repository's current default branch.
- **State transitions**: None. Targets are evaluated against the ref state at receive time.

## Rule

A restriction or requirement in a ruleset's rule configuration.

- **Fields**: Rule type, enabled state, parameters, and optional custom secret-pattern name and expression.
- **Supported rule families**: Require pull request and approvals; require named commit statuses or external checks; require verified commit signatures; restrict ref creation, deletion, and force updates; scan new content for the 120 built-in patterns and custom secret patterns. Built-in patterns are enabled by default.
- **Relationships**: Belongs to one ruleset; produces a per-rule result in each evaluation.
- **Validation**: Numeric approval requirements must be non-negative. Check names and custom secret-pattern names must be non-empty. Custom patterns must compile with Go's RE2-backed regular expression engine. A successful signature must verify against a registered signing key or the instance signing key; commit email does not establish identity.
- **State transitions**: Each evaluated rule produces pass, fail, or bypassed; evaluate-mode failures are recorded but do not reject the update.

## Bypass Actor

An actor identity allowed to bypass one ruleset.

- **Fields**: Actor type (`user`, `team`, repository `admin` role, deploy key, deploy token, or Gitea Actions) and actor ID or role identifier.
- **Relationships**: Configured on one ruleset and resolved against the pushing identity.
- **Validation**: The actor must belong to the ruleset's available scope. A match skips only that ruleset and is recorded in its evaluation.
- **State transitions**: None; availability follows ruleset configuration.

## Bypass Request

A review request for a single ruleset and branch.

- **Fields**: ID, ruleset ID, repository ID, exact branch name, requester ID, reason, status (`pending`, `approved`, `denied`, `expired`, `consumed`), reviewer team IDs, deciding reviewer ID, decision time, approval expiry, pending expiry, consumed time, created time.
- **Relationships**: Belongs to a ruleset and repository; references a requester and optional reviewer.
- **Validation**: Requester, ruleset, and branch are required. Only a selected reviewer-team member can decide. Shared details mask all matched credentials.
- **State transitions**: `pending` → `approved` or `denied`; `pending` → `expired` after seven days; an approved request becomes `consumed` after one successful matching push. Approval expires 24 hours after decision and is bound to the requester and branch, not a commit ID.

## External Check

A repository-owned endpoint used as a required check.

- **Fields**: ID, repository ID, name, HTTPS URL, encrypted shared secret, enabled state, created/updated timestamps.
- **Relationships**: Owned by a repository; referenced by rulesets; produces commit-associated results and evaluation details.
- **Validation**: Name and URL are required. The secret is encrypted at rest and never returned in read responses. Requests use the configured instance timeout, with a 5-second default and a 30-second maximum. Response previews are limited to 4 KB for connection tests and 1 KB during evaluation.
- **State transitions**: Configuration can be created, tested, updated, enabled, disabled, or deleted. A runtime result is `success` only for an HTTP success with an explicit success payload; other, pending, invalid, or unreadable outcomes fail a required check.

## External Check Result

The result of running one external check against a proposed commit.

- **Fields**: Check ID, repository ID, commit SHA, ref, operation, result status, sanitized response detail, request time, completion time.
- **Relationships**: Belongs to one external check and repository commit; referenced by a rule evaluation.
- **Validation**: Store no more than 1 KB of response text and no shared secret. Associate the result with the exact proposed commit.
- **State transitions**: `pending` → `success` or `failure`. Timeout and unreadable responses end as `failure`.

## Rule Evaluation

A durable record of one ruleset's result for one ref update.

- **Fields**: ID, push/evaluation group ID, ruleset ID, optional organization ID, repository ID, actor ID and display name, ref, old and new commit IDs, evaluation outcome (`pass`, `fail`, `bypassed`, `evaluate_failure`), per-rule detail, event time, retention expiry.
- **Relationships**: Belongs to a ruleset and repository; may include several findings and external check results.
- **Validation**: Index repository, organization, actor, ruleset, outcome, ref, and event time for filtering. Persist findings without raw credential values. Keep blocked-push evaluations even when the pre-receive request is rejected.
- **State transitions**: Created after evaluation and deleted when retention expires. Evaluate-mode failures use `evaluate_failure` and never reject the update.

## Push-Protection Finding

A secret-pattern match in newly added text content.

- **Fields**: Secret type, file path, added-line number, commit ID, masked excerpt.
- **Relationships**: Belongs to one rule evaluation and one incoming commit.
- **Validation**: Scan newly added diff lines only. Skip binary files and text files larger than 1 MB. Store and show only a fully masked excerpt; never persist the matched value.
- **State transitions**: Captured in a failed evaluation; shared readers see location and type but never the credential.

## Instance Ruleset Settings

The operator-controlled defaults and limits used by ruleset management and evaluation.

- **Fields**: Feature enabled (default true), built-in secret patterns enabled by default (true), external-check timeout (default 5 seconds, maximum 30 seconds), Rule Insights retention (default 180 days), and per-owner ruleset limit (default 100).
- **Relationships**: Applied to all rulesets on the instance; rulesets can add custom secret patterns.
- **Validation**: Timeout must be positive and no greater than 30 seconds. Retention and owner limit must be positive. The feature and built-in-pattern defaults are booleans.
- **State transitions**: Operator changes affect subsequent ruleset operations and evaluations; disabling feature availability stops ruleset enforcement.
