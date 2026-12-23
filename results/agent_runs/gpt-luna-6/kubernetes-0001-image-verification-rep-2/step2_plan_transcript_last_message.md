Completed the Spec Kit plan for feature branch `001-image-verification-policy`; the checkout itself is detached at `HEAD`.

Generated:

- [plan.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0001-image-verification-speckit-20261222-072131-05bb00/specs/001-image-verification-policy/plan.md)
- [research.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0001-image-verification-speckit-20261222-072131-05bb00/specs/001-image-verification-policy/research.md)
- [data-model.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0001-image-verification-speckit-20261222-072131-05bb00/specs/001-image-verification-policy/data-model.md)
- [contracts/api.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0001-image-verification-speckit-20261222-072131-05bb00/specs/001-image-verification-policy/contracts/api.md)
- [quickstart.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0001-image-verification-speckit-20261222-072131-05bb00/specs/001-image-verification-policy/quickstart.md)

The plan proposes a gated native alpha API and a separate apiserver admission plugin. Research documents the Sigstore dependency tradeoffs, including [Cosign’s verifier implementation](https://github.com/sigstore/cosign/blob/main/pkg/cosign/verify.go) and the [sigstore-go OCI example’s limitations](https://github.com/sigstore/sigstore-go/blob/main/docs/oci-image-verification.md).

No extension hooks were configured. The repository constitution is an unfilled template, so the plan uses the supplied `AGENTS.md` constraints. No tests were run; this turn covered planning and design artifacts only.