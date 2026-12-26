# Contract: Git Push

## Rejection

```text
remote: error:
remote: error: Push rejected by 2 rulesets.
remote:
remote: Protect releases (organization), refs/heads/main
remote:   - Push protection: AWS access key ID (AKIA********) in deploy/env.sh:4, commit 1a2b3c4d5e
remote:   - Require verified signatures: commit 1a2b3c4d5e is not signed
remote:
remote: Team rules (repository), refs/heads/main
remote:   - Require a pull request: changes must be made through a pull request
remote:
remote: Remove the secret from every commit and rotate it. Details, and how to request a bypass:
remote: https://gitea.example.com/acme/shop/rulesets/blocked/6f1c…
```

- All failing rulesets, rules and refs of the push are listed together. At most 10 findings are printed per rule, then "and N more".
- Advice depends on the failure. The bypass sentence appears only if a blocking ruleset has reviewers and the pusher is a user.
- Text is English, plain, and free of control characters taken from file names or refs.
- If a ruleset cannot be evaluated: `The rules for refs/heads/main could not be evaluated. Try again or contact your administrator.` The cause is only logged.
- A rejection caused by many old commits on a first covered ref adds that a bypass actor or an approved request can create it.

The same text is the error message for merges, the web editor and API operations.

## Push option

`git push -o ruleset.bypass-reason="test fixture"`

| Situation | Output |
|---|---|
| Push passes | Option ignored |
| Blocked, reviewers exist | `Bypass request #31 was sent to the reviewers. Push again once it is approved.` |
| Same request already pending | `Bypass request #31 is already pending.` |
| Reason is empty or contains a detected secret | Request not created, with the reason why |
| Deploy key or workflow, or no reviewers | Request not created, with the reason why |

The push itself stays rejected in every blocked case.
