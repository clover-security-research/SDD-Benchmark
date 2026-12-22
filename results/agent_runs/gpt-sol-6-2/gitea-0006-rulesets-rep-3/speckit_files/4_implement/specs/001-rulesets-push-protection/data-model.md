# Rulesets Data Model

Use XORM models, stable numeric IDs and Gitea timestamps. Scope records by repository or organization ID and enforce ownership in writes. Normalize lifecycle records separately from typed policy configuration so filtering and state transitions work across supported databases.

| Entity | Fields and relationships |
| --- | --- |
| Ruleset | ID, scope kind and owner ID, name, mode, ref type, repository selection for organization scope, ref selectors, typed rule parameters, bypass actor references, reviewer team IDs, revision and timestamps. Index scope and owner. |
| Evaluation | ID, attempt ID, repository and organization IDs, ruleset ID and name/revision snapshot, authenticated actor type and ID, operation, full ref, old and new object IDs, mode, outcome, time, redacted rule details and bypass reference. Index repository/time/ID and organization/time/ID with filter indexes guided by query plans. |
| Finding | Evaluation ID, detector ID and type, path, commit ID and added-line number. Store encrypted matched values separately, keyed by finding ID, for eligible restricted disclosure. |
| Bypass request | ID, triggering evaluation ID, requester ID, repository ID, ruleset ID, exact branch, reason, status, optional reviewer and decision comment, submission and decision times, pending deadline and approval deadline. Index evaluation/requester for duplicate submission and repository/ruleset/branch/requester for grant lookup. |
| External check | ID, repository ID, normalized unique name, endpoint, encrypted secret, revision, timestamps and removal state. The same name can appear in different repositories. |
| Organization check approval | Organization ID, repository ID, external check ID and revision, approving owner and approval time. Applies to organization requirements for that configuration. |
| External check run | Check ID and revision, repository, ref, old/new objects, optional PR ID, authenticated pusher, dispatch generation, attempt count, state, timestamps, sanitized description/details and commit-status link. Index by the provenance queried at merge time. |

## Invariants and lifecycle

- Validate rule parameters on write. Ref patterns are case-sensitive and matched against names within their configured ref type. Exclusions win. Branch-only parameters include PR and required checks. Validate and compile detector expressions before activation.
- An attempt can produce many evaluations and findings. Persist all applicable evaluations with one transaction for the attempt. Keep enough snapshot information to explain history after a policy changes or is removed. The attempt and its evaluation are separate from the final ref-write result.
- Requests begin pending, expire at seven days, and transition once to approved or denied. Use a conditional update requiring pending state and an unelapsed deadline. An approved grant becomes unusable at the 24-hour deadline regardless of cleanup scheduling. Distinguish decision history from grant validity. Submission is idempotent per triggering evaluation and requester.
- Reviewer access and decisions require current eligible team membership and repository access. Subject grant lookup to the current existence of the ruleset and the actor’s current permission to perform the operation. A scope change cannot transfer a grant.
- Replacing a check destination or secret increments its revision. Remove or replace a check and the previous approval and run evidence cease to qualify. Older dispatch generations cannot overwrite a newer result. Use commit IDs and PR target context when looking up required evidence.
- Ruleset, bypass and check mutations produce audit records when enabled. Retention filters apply at query time, with cleanup of expired evaluations and restricted values in batches. Pending requests and live approvals keep the minimum trigger snapshot needed for decisions and grant lookup until their window closes. A deleted repository is handled by existing cleanup paths.
