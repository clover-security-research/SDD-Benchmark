# Contract: Git output, push option and web pages

## Rejected push

The push fails as a whole. All refs and rulesets are evaluated and reported together.

```text
remote: Push rejected by ruleset "Protect production" (acme)
remote:   refs/heads/main
remote:   - Push protection: AWS secret access key
remote:       deploy/env.sh:3 in commit 1a2b3c4
remote:   - Require a pull request: changes must be made through a pull request
remote: Details and bypass request: https://gitea.example.com/acme/api/rulesets/blocked/0d9c…
```

- Never contains the credential or its preview. At most 10 findings are listed, then a count.
- The signature rule names the failed condition: not signed, invalid signature, unknown or unverified key, inactive account, signer without write access, committer email belongs to another account, or signer does not match author/committer.
- Failure to evaluate: `Rulesets could not be evaluated. Please try again.`
- Web and API operations return the same text without the `remote:` prefix.

## Push option

`git push -o ruleset.bypass-reason="test fixture"`: if the push is rejected, creates a request for every blocking ruleset that has reviewers and prints its link, or the reason it was not created. It has no effect on accepted pushes or for deploy keys and Actions. The option never changes the outcome of the push.

## Commit status

`ruleset/<check name>`: created only by Gitea.

## Web pages

| Path | Access |
|---|---|
| `/org/{org}/settings/rulesets`, `/new`, `/{id}` | org owner |
| `/org/{org}/settings/ruleset_checks` | org owner |
| `/org/{org}/rulesets/insights` | org member |
| `/{owner}/{repo}/settings/rulesets`, `/new`, `/{id}`; inherited are read-only | repo admin |
| `/{owner}/{repo}/settings/ruleset_checks` | repo admin |
| `/{owner}/{repo}/rulesets`, `/{id}` (read-only) | code reader |
| `/{owner}/{repo}/rulesets/insights`, `/{id}` | code reader |
| `/{owner}/{repo}/rulesets/bypass_requests/{id}` | code reader; decide: reviewers except the requester |
| `/{owner}/{repo}/rulesets/blocked/{push_id}` | pusher, code writers, reviewers; others get 404 |

The pull request merge box lists unmet Active rules. It does not offer a force merge past them.
