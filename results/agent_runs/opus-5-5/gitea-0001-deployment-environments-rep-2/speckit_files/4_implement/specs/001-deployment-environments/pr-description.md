Title: enhance(actions): add deployment environments with approval gates

Jobs can target an `environment:` with its own secrets, variables and rules (reviewers, wait timer, branch policy, external gate). Values reach a job only after the rules pass. Off unless `[actions] ENVIRONMENTS = true`.

For the security review, deviations from the PRD:
- D1: secrets only after rules pass, branch policy on the run's ref, never for fork/untrusted runs
- D2: only configured reviewers approve, never the trigger user
- D3: re-runs need approval again
- D4: signed single-use gate callbacks
- D5: gates use the webhook allow-list
- D6: break-glass keeps bypassed gates, cannot bypass branch or fork rules
- D7: batch approval checks each run
- R7: environment secrets share the `secret` table behind an `environment_id = 0` default filter
- R9: `pull_request_target` fork runs count as untrusted

Fixes: https://github.com/go-gitea/gitea/issues/19700

Assisted-by: Claude Code:claude-opus-5-5
