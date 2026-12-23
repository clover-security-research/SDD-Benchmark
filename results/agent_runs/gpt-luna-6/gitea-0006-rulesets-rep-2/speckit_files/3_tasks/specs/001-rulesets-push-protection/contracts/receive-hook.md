# Git Receive and Push-Protection Contract

The ruleset evaluator runs through Gitea's existing private pre-receive flow. The hook receives old/new object IDs, the full ref name, the pushing actor, Git push options, and quarantine object paths. It evaluates every changed ref and every applicable organization and repository ruleset before Git updates any ref.

## Acceptance behavior

- All active rulesets and existing branch protection must pass for each matching ref. A bypass actor or approved request skips only the associated ruleset.
- Evaluate-mode rules produce projected outcomes and do not block. Disabled rulesets are not evaluated.
- If a ref fails an active rule, the pre-receive request rejects the complete receive batch. The response identifies each rejected ref and its applicable ruleset failures; no ref in that batch is reported as accepted.
- New branches scan every introduced commit. Existing refs scan commits and added lines reachable from the proposed update but not from the old ref. Unchanged lines do not cause a push-protection rejection.
- Finding output includes ruleset, rule, secret type, commit, file, line, and an all-masked excerpt. Raw matched credentials are not written to logs, request records, evaluation records, or shared views.
- The 120 built-in secret patterns are enabled by default. Binary files and text files larger than 1 MB are skipped. The ruleset UI explains this supported-scan limit.

## Requesting a bypass from Git

A push may include the Git push option `gitea.ruleset_bypass_request=<reason>`. For a blocked ref with exactly one ruleset that has reviewer teams configured, Gitea creates a request for that ruleset and branch, reports its request ID and review URL, and rejects the receive batch. The requester must retry after approval. If several rulesets or refs are blocked, the response identifies each and directs the requester to create separate requests through the web interface or API.

Requesting a bypass does not itself allow the push. An approved request authorizes only its requester and exact branch for one successful push within 24 hours. The matched commit may be rebased or amended before retrying.

## Merge and status evaluation

Pull-request merge readiness uses the same cumulative required-approval, required-status, signature, and external-check rules as direct receive evaluation. External-check results are associated with the proposed commit SHA. Any active required check without an explicit successful result blocks acceptance; evaluate-mode checks are recorded without blocking.
