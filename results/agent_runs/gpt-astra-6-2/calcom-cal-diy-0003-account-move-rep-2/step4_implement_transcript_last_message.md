Implemented Account Move and completed **46 of 47 tasks**. The changes are in the working tree, uncommitted and unpushed.

**Validation passed:** 14 unit tests, 8 PostgreSQL integration tests, 6 browser tests, all 9 repository type-check tasks, and a production build of the changed routes. A two-database move preserved the booking UID. Browser tests verified the original attendee links and confirmed that password setup preserved an imported account’s lock.

**T047 remains open.** No participating practices were available for live provider validation or the required 14-day and 30-day observations. The release default remains off. The production build also reported a security advisory for the installed Next.js version.

[Task status](specs/001-account-move/tasks.md) · [Validation results and timings](specs/001-account-move/quickstart.md)