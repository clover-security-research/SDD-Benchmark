# Gitea Apps acceptance evidence

Local verification on 2026-12-24 used SQLite. Automated checks below provide partial evidence. No design partner data or unaided participant observations were available.

| Criterion | Observed result | Evidence still needed |
| --- | --- | --- |
| SC-01 | Partner deactivation rate unavailable. No baseline supplied. | Measure distinct matched deactivations against participating partners' baseline by 30 June 2027. Target 30%. |
| SC-02 | Chromium and Firefox passed the access review and repository mode switch. Vitest passed the selection counter checks. | Observe ten owners selecting twelve designated repositories and explaining write access. At least nine must succeed. |
| SC-03 | TestGiteaApps verified HTTP 200 before suspension and HTTP 401 on the next repository list, Git upload-pack discovery and LFS upload batch requests after suspension. TestAppDelivery rejected the suspended destination at the eligibility check. | Record first requests for both accounts over REST, Git, LFS and packages, including existing secondary credentials and queued delivery counts. |
| SC-04 | Registration returned the dedicated bot and the integration test exchanged a delegated authorization code. | Verify automated and delegated releases on all history surfaces and compare seat counts. |
| SC-05 | Chromium and Firefox each submitted a manifest and reached the callback after one confirmation. Integration verified one successful conversion and rejection of reuse. | Observe ten developers independently. At least nine must finish without retyping or assistance. |
| SC-06 | TestAppDelivery captured a push and verified its installation data and signature. | Record first-success counts and exclusions in two simultaneous account streams. |

The browser suite ran on Chromium and Firefox. WebKit was unavailable. PostgreSQL, MySQL, MSSQL and the disabled mixed-version cluster rollout remain unverified.

## Local checks

The build, SQLite migrations, Go lint, changed JavaScript and template lint, app unit tests, webhook suite, TestGiteaApps, TestOAuth2, Vitest and four browser cases passed. Swagger validation passed. The generated Swagger and OpenAPI files retained identical SHA-256 checksums on regeneration. The repository's swagger-check compares with Git and reported the uncommitted API changes.
