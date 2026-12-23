# Data Model: Organization Rulesets & Push Protection

## Ruleset

One policy collection owned by either an organization or a repository. Store its identity, owner IDs, name, enforcement state, and timestamps as columns. Exactly one of organization owner or repository owner is set. Enforce the configured maximum (default 75) per owner.

Its typed JSON configuration contains:

- Organization repository include and exclude name patterns.
- Branch/tag ref selectors: explicit name, wildcard, default branch, or all refs, with include and exclude lists.
- Rules with stable IDs for deletion, force push, creation, pull-request merge, approval count, named status contexts, external checks, verified signatures, and built-in/custom secret patterns.
- Typed bypass actor references for users, organization teams, repository Admin, deploy keys/tokens, and the Gitea Actions automatic token.
- Bypass reviewer team IDs.

States are Active, Evaluate, and Disabled. Organization rulesets default to Evaluate. Organization owners control inherited state; repository users cannot edit an inherited ruleset. Repository rulesets may add requirements, but cannot reduce organization or legacy requirements.

## Rule

A named rule inside a ruleset, with a stable ID, rule type, and type-specific configuration. Supported types cover ref changes, pull-request review, required statuses and external checks, commit signatures, and secret push protection. Custom secret patterns are named Go regular expressions; reject invalid expressions when saving the ruleset. Every referenced reviewer team belongs to the owning organization, and every external-check reference belongs to the repository.

## Rule evaluation

Each matching ruleset is evaluated independently for one ref update. All matching Active rules apply together with repository branch protection. A failure in an Active ruleset rejects the update or merge unless that ruleset has a valid bypass. Evaluate records failures but does not block and does not add a pull-request status. Disabled rulesets produce no evaluation.

## Evaluation record

One immutable record per matching ruleset and attempted push or merge. Columns: ruleset ID, repository ID, actor ID/type, ref name/type, old and new commit IDs, timestamp, and outcome. Outcomes are pass, fail, bypassed, and evaluate-fail. Store per-rule results, failing commits/check contexts, and secret finding metadata in a typed JSON field. Index by repository/time, ruleset/time, actor/time, outcome, and ref to support insight filters.

Evaluation rows and their findings follow the configured retention period (default 180 days). The cleanup task removes expired records. Public repository insights expose outcome and finding metadata; exact matched secret text is redacted except to the blocked pusher and designated reviewers.

## Secret finding

A finding belongs to an evaluation and includes the detector type, file path, line, commit ID, and matched text required by the blocked-push view. Encrypt matched text at rest with the existing secret helper and decrypt it only for an authorized blocked-push or review view. Binary files and files larger than 1 MB are not scanned. The scanner examines added lines in new commits, not unchanged history.

## Bypass request

Persist the ruleset, repository, requester, branch, reason, request status, created/expiry times, and decision actor/time. Status transitions are:

`pending -> approved | denied | expired`

Only a designated reviewer team member may decide, and a conditional update from pending makes the first decision final. Pending requests expire after seven days. An approval authorizes only its requester, ruleset, and branch for 24 hours, including after a rebase or amend. Record when the approval is used. Notify reviewers and the requester through existing in-product and email services.

## External check

Repository-owned configuration contains name, destination, encrypted shared secret, and created/updated timestamps. The secret is not included in list/detail responses. A connection test reports the HTTP status and at most 4 KB of response content.

Each execution is associated with an external-check ID, repository, target ref, optional pull request, head commit ID, state, start/finish times, HTTP status, and bounded response excerpt. States are pending, success, and failure. Required checks only satisfy merge policy when the result is success for the current proposed head commit. Failure details expose at most the first 1 KB of response content.

## Instance settings

Add settings for feature enabled (default true), built-in patterns enabled (true), external-check timeout (10 seconds), insight retention (180 days), and ruleset maximum per owner (75). The scanner starts with 40 curated built-in patterns. Setting changes do not modify stored rulesets or past evaluation records; global disablement suppresses feature enforcement and management until re-enabled.
