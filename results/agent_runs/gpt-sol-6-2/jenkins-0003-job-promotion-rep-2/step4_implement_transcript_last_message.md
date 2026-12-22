Completed 8 of 32 tasks in [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0003-job-promotion-speckit-20261209-020314-64a724/specs/001-job-bundle-promotion/tasks.md). The working tree includes portable job and folder bundle export, CLI inspection, encrypted transfer of supported secrets, owner-scoped staging, and read-only destination previews.

The Maven reactor packaged the Jenkins WAR and passed all eight selected tests. A live smoke test also passed from a Java 21 source controller to a Java 25 destination controller.

The feature remains incomplete. Transactional import and rollback, promotion history, trusted controller links, approvals, handoff, and the remaining acceptance trials are still open.