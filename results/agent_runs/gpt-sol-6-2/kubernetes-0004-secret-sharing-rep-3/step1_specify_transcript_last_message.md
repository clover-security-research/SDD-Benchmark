Created and validated the Cross-Namespace Secret Sharing specification in `specs/001-cross-namespace-secret-sharing`. All 16 checklist items passed, and no clarification markers remain. The spec is ready for `$speckit-plan`.

- [Feature specification](/data/tmp/ec2-user/agent_worktrees/kubernetes-0004-secret-sharing-speckit-20261209-014520-ad8587/specs/001-cross-namespace-secret-sharing/spec.md)
- [Requirements checklist](/data/tmp/ec2-user/agent_worktrees/kubernetes-0004-secret-sharing-speckit-20261209-014520-ad8587/specs/001-cross-namespace-secret-sharing/checklists/requirements.md)

The spec records where it narrows the PRD. Bootstrap requires source-owner approval, adoption requires destination-owner consent, and remote fetches use operator-approved endpoints and peer-scoped credentials. Remote diagnostics use sanitized messages. Existing pushed copies are retained when eligibility ends and resume syncing if eligibility returns.