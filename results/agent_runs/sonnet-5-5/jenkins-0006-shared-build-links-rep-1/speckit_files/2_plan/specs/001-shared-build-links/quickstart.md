# Quickstart: Validating Shared Build Links

**Prerequisites**: JDK 17 and Maven (see `CONTRIBUTING.md`). Node and yarn are needed for front-end tests.

**Build and run locally**
- `mvn -pl core,war -am -DskipTests install`
- `mvn -pl war jetty:run -Djenkins.sharedlinks.SharedLinkSettings.enableFlag=true` (the flag is needed until general availability, per FR-039).

**Automated checks**
- Unit tests: `mvn -pl core test -Dtest='jenkins.sharedlinks.*'`
- Integration tests: `mvn -pl test test -Dtest='jenkins.sharedlinks.*Test'`
- Front end: `yarn test`

**Manual scenarios** (data shapes are in [data-model.md](data-model.md), endpoints in [contracts/](contracts/))
1. **Share and view (US1)**: Run a build. Choose Share, enter a label, tick Console only and take 7 days. Open the link in a private window. Expect the summary and console, no sidebar, and a 404 for other builds, the job page and `/api/json?tree=…` extras.
2. **Revoke, expire and switch off (US2)**: Revoke → the next request returns 410. Turn on "Don't allow sharing builds of this job", or a controller-wide off switch → 410, and the link works again when switched back on. Lower the maximum lifetime → expiry is clamped.
3. **Download limit (US3)**: Limit 3 on an artifact. Use `curl -r` to interrupt and resume (counts as 1). Download 3 times fully; the 4th returns the "downloads used" message. Try parallel and tiny-range requests and confirm the total stays at or below 3 copies.
4. **Related (US4)**: Use an upstream → downstream build pair. Both are listed and open. Edit the address to an unrelated build → 404, identical to an unknown id.
5. **Rerun (US5)**: Run again with an edited choice → a new build is queued with the cause. An invalid choice is rejected. A second press while one is running is refused.
6. **Delivery (US6)**: Point Send test at a local HTTPS test server (admin-permitted host). Confirm status and body are shown. Try `https://127.0.0.1`, `http://…` and a metadata address → "not permitted", with no connection made.
7. **Management (US7/US8)**: Verify the build link list, the job tab, the admin page with bulk revoke, and the settings.
8. **Lifecycle**: Restart the controller → links and download counts persist. Rename and move a job → the link works. Delete the build → 404.

**Expected**: All automated tests pass and no scenario leaks content outside the link's sections or build (SC-002).
