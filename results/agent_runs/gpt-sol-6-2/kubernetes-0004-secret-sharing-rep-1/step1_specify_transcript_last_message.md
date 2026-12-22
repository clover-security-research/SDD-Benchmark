Created the draft specification in `specs/001-cross-namespace-secret-sharing`. All 16 checklist items passed, and no clarification markers remain. The specification is ready for `$speckit-plan`. Only the specification step was run.

- [Feature specification](/data/tmp/ec2-user/agent_worktrees/kubernetes-0004-secret-sharing-speckit-20261209-014057-6ac829/specs/001-cross-namespace-secret-sharing/spec.md)
- [Requirements checklist](/data/tmp/ec2-user/agent_worktrees/kubernetes-0004-secret-sharing-speckit-20261209-014057-6ac829/specs/001-cross-namespace-secret-sharing/checklists/requirements.md)

The draft records departures from the PRD as assumptions. Bootstrap requires owner approval, takeover requires destination approval, and ConfigMap delivery requires explicit approval of the shared keys. Remote fetches use operator-approved endpoints and peer-bound credentials, with sanitized failure messages. Source-side reporting of remote sync status is deferred.