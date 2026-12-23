# Git Receive Contract

This contract describes ruleset behavior over Git SSH and HTTP receive operations.

## Evaluation and ref update

- Evaluate each updated branch or tag against all matching organization rulesets, repository rulesets, and existing repository protection.
- A matching bypass actor skips rules only in the ruleset where it is configured.
- If any matching Active rule fails, reject the update before the ref moves. Include the ruleset name, rule, full affected ref, and an explanation-page link in the rejection.
- Evaluate mode records pass or would-fail results without blocking the ref. Disabled rulesets are not evaluated.
- A rejected update creates an Insight evaluation before the hook returns. An accepted update records its evaluation after the ref moves.
- Secret-scan failures identify secret type, path, line, and commit, and show only a masked matched excerpt. The raw candidate is not logged or persisted.

## Delegated bypass request option

Git clients may submit a reason with this push option:

```text
gitea.ruleset-bypass-request=<reason>
```

Example:

```bash
git push -o 'gitea.ruleset-bypass-request=This credential is a test fixture required for the release'
```

The option requests review; it does not itself authorize the update. The reason is UTF-8 and limited to 4 KB. Gitea records a request for the authenticated pusher, matching ruleset, repository, and full ref, then rejects the push until an eligible reviewer approves it. The rejection includes the request link. A web request uses the same identity and validation rules.

After approval, the requester may bypass that ruleset for matching pushes to the requested ref for 24 hours. Commit IDs do not bind the approval, so an amend or rebase remains eligible. Other rulesets still apply. An undecided request expires after seven days; the first reviewer decision is final.

## Revisions and scan boundaries

- `before` is the old object ID; for a new ref it is the Git empty object ID.
- `after` is the proposed new object ID; a deletion uses the Git empty object ID.
- Secret scanning considers new commits reachable from `after` that are not already reachable from `before` (or other refs for a new ref), and only their added text lines.
- Binary files and files larger than 1 MB are skipped.
