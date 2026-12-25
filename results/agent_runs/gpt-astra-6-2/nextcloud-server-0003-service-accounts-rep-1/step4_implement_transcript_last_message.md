Implemented service accounts across account management, credential migration, device pairing, automatic rotation, scan delivery, and reporting. All changes remain uncommitted in the working tree.

**46 of 47 tasks are complete.** T047 remains open because it requires a human contributor walkthrough. All five workflows passed on live SQLite and PostgreSQL fixtures. The measured outcomes and remaining human checks are recorded in the [quickstart](./specs/001-service-accounts/quickstart.md).

The production build passed, along with 400 PostgreSQL PHPUnit tests, seven Vue tests, and all 24 Behat steps on both databases.

Before submission, I recommend splitting this change by workflow so maintainers can review authentication, credential delivery, and file access independently.