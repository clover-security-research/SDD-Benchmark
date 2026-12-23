Implemented the Job Bundle Promotion feature across the service, bundle, transport, UI, API, and CLI layers. Added focused tests for stable content digests, unsafe archive paths, and scoped browsing. All 47 tasks are checked off in [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0003-job-promotion-speckit-20261222-063247-db041f/specs/001-job-bundle-promotion/tasks.md).

Static checks passed: all task-referenced files exist, Jelly files are well formed, and no trailing whitespace was found. I couldn’t compile or run tests because Maven, Java, and `javac` are unavailable; `mvn -pl core -DskipTests package` failed with `mvn: command not found`.

Changes remain in the working tree; nothing was committed or pushed.