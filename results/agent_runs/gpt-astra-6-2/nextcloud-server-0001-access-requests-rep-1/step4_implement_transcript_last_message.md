Implemented the access-request feature and left the changes uncommitted in the working tree. **41 of 42 tasks are complete.** T042 remains open for human accessibility and usability trials and the design-partner beta scheduled for January 14, 2027.

The production build, OpenAPI checker, and autoloader checker passed. Validation included 160 focused PHPUnit tests, 19 PostgreSQL integration tests, 181 frontend tests, and four Behat scenarios. Live trials verified competing decisions, SMTP failure and retry without duplicate grants, federated approval and revocation, and keyboard submission at a mobile viewport.

The full sharing suites still report two cache-test failures. Both reproduced on PostgreSQL with the original sharing-provider and mount-cache implementations restored.

[Task checklist](specs/001-access-requests/tasks.md) · [Live trial results](specs/001-access-requests/quickstart.md)