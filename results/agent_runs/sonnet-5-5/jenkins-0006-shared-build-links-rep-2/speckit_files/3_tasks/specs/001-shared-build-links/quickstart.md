# Quickstart: validating Shared Build Links

Prerequisites: JDK 17, Maven; build core with `mvn -pl core,cli,test -am install -DskipTests` (see CONTRIBUTING.md).

1. **Run tests for the feature**: `mvn -pl test test -Dtest='jenkins.model.sharedlinks.*Test,ShareBuildCommandTest'`
2. **Run the dev instance**: `mvn -pl war jetty:run -Djenkins.model.sharedlinks.enabled=true`, set the Jenkins URL, create a job and run a build.
3. **Core scenario (US1)**: On the build page choose Share, label it, tick only Console, lifetime 7 days; copy the link; open it in a private window → Summary and console show, with no login; `/tests`, `/artifact/...`, `/rerun` are refused; editing the address to another job/build returns nothing.
4. **Expiry/revoke (US2)**: Disable the creator's account → link still works; Revoke → next request is 410, including a console refresh.
5. **Limits (US3)**: Link with limit 3 → three complete downloads, then the 4th shows the "downloads have been used" message while Console still works; `curl -r` interrupted and resumed use one.
6. **Related (US4)** / **Re-run (US5)**: follow [holder-endpoints](contracts/holder-endpoints.md); verify cause text on the normal build page.
7. **Delivery (US6)**: Send test against a local HTTPS stub returning an error body → status and body shown; an `https://127.0.0.1` webhook is refused.
8. **Admin (US7)**: Manage Jenkins → Shared links: filters, bulk revoke, lower max lifetime and confirm links are cut.
9. **REST/CLI (US8)**: `java -jar jenkins-cli.jar share-build job 1 --label x --section console --days 7`; `--days 999` is refused.
10. **JSON (US9)**: `curl <link>/api/json` equals the page content.

Data shapes: [data-model.md](data-model.md).
