Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0001-image-verification-speckit-20261222-072131-9c07ef/specs/001-image-verification-policy/tasks.md).

- **36 tasks:** US1 11, US2 4, US3 6, US4 4; the remaining 11 cover setup, foundations, and polish.
- **Parallel work:** US1 tests and image matching/digest resolution can split across files. After US1, US2 and US3 can proceed in parallel; US4 can proceed alongside them when it uses policy-level trust.
- **Independent checks:** US1 verifies valid, unsigned, missing-attestation, and unmatched images. US2 checks Warn/Audit feedback and later Enforce denial. US3 checks namespace isolation and that bindings cannot change policy controls. US4 checks identity matches, untrusted chains, and private trust configuration.
- **Suggested MVP:** US1 enforcement.
- **Format:** All 36 tasks have sequential IDs, checklist syntax, file paths, and appropriate story labels. No extension hooks were registered.

No implementation tests were run; this turn covered task generation only. The human author remains responsible for submitted changes; see `CONTRIBUTING.md`.