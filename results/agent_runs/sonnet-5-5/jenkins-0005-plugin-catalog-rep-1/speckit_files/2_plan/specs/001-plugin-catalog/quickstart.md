# Quickstart: Validating the Plugin Catalog

**Prerequisites**: JDK 17+, Maven, a built checkout. See `CONTRIBUTING.md`.

1. Unit tests: `mvn -pl core test -Dtest='jenkins.plugins.catalog.**'`.
2. Integration tests: `mvn -pl test test -Dtest='jenkins.plugins.catalog.**'`. These use embedded HTTP servers as fake update sites.
3. Manual run: `mvn -pl war jetty:run`, or `mvn -am -pl war,test clean install -DskipTests` first.

## Scenarios
- **Off by default**: the Plugin Manager is unchanged and `/plugin-catalog` offers only an enable action to administrators (US7-1).
- **End to end**: enable, set the window to none, file a request as a Read-only user, approve with two users, **Apply now**, then confirm the queue shows *Installed* and a safe restart occurred (US1).
- **Preview**: file requests with a valid site URL, an archive URL, a login page, a 404, a slow server and a >5 MB response. Check the message for each (US2). Confirm that loopback and `169.254.169.254` are refused, including via a redirect.
- **Private site**: register a site signed by its own certificate, run Test connection, and confirm that a differently signed one is rejected. Check that the token is absent from the queue, audit log and API (US3). Confirm that a shadowing plugin waits for admin approval (FR-037).
- **Policies**: publish a newer patch, minor and major. Verify Latest patch, Latest and Pinned (US5) and a security-warning skip.
- **Rollback**: roll back with a retained version, with none, and with Roll back now, then check there is no immediate re-upgrade (US6).
- **Permissions**: run each persona against the matrix in [contracts/http-endpoints.md](contracts/http-endpoints.md).

Data shapes: [data-model.md](data-model.md).
