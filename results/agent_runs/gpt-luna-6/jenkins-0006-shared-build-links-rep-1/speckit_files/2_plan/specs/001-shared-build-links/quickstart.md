# Quickstart: Shared Build Links Validation

This guide is for validating an implementation in a Jenkins development controller. It describes observable scenarios; it does not prescribe implementation code.

## Prerequisites

- Build the Jenkins checkout with its supported JDK and Maven toolchain.
- Start a test or development controller with a job that has a completed build.
- For the relevant scenarios, configure a test mail service, an HTTPS chat incoming webhook, a resource-domain URL, and a job with parameters, artifacts, and test results.
- Review the public HTTP and CLI contracts in contracts/.

## Build a development controller

From the repository root:

    mvn -pl core -am -DskipTests install
    mvn -pl war -am -DskipTests package

Run the focused core tests after implementation:

    mvn -pl core -Dtest=SharedBuildLink*Test test

Run focused CLI coverage:

    mvn -pl core -Dtest=jenkins.cli.ShareBuildLinkCommandTest test

## Validate one-build scope and anonymous access

1. Create two jobs and at least one build in each. Include an artifact and console output in the first build.
2. Sign in as a user with build-read and share permission. Create a labeled link for the first build with Summary and Console, leaving Artifacts and other optional sections off.
3. Open the copied URL in a private browser without a Jenkins session.
4. Confirm the summary and annotated console are available, including the plain-text console form.
5. Request the artifact endpoint, an unselected section, the linked job's normal URL, and the second job. Confirm none provide content.
6. Request the JSON view and confirm it contains only the selected build projection.

## Validate policy, expiry, and lifecycle

1. Set the controller maximum to a small valid duration and confirm values outside 1–180 days are rejected.
2. Create a link, disable sharing for its folder or job, and confirm the next public request is unavailable. Re-enable the scope and confirm a still-valid, unrevoked link works again.
3. Revoke the link and confirm the next request is unavailable. Repeat with expiry and controller-wide disablement.
4. Delete a build/job and confirm the record is removed from management. Rename or move a live job and confirm the link still resolves.
5. Create an upgraded-controller configuration and a fresh-install configuration; verify their initial feature defaults follow the specification.

## Validate artifacts and resumptions

1. Create an Artifacts link with a limit of one completed download.
2. Start a large artifact transfer and interrupt it. Resume it with byte-range requests using the same transfer identifier.
3. Confirm the resumed transfer counts once after completion, and that a second completed transfer is denied with the limit message.
4. Confirm Summary and Console remain available after the artifact limit is reached.
5. Repeat with a configured non-default ArtifactManager to ensure the link route does not assume controller-local artifact files.

## Validate rerun and running builds

1. Create a parameterized job with string, choice, and non-editable parameter types. Share a build with Re-run enabled.
2. Confirm the holder can change supported string/choice values, other values remain unchanged, and the new run follows normal queue behavior.
3. Confirm the queued run records the shared-link label and sharer as its cause, and that only its number/progress is exposed through the link.
4. For a running shared build, confirm the console refreshes every five seconds and stops refreshing after finalization.

## Validate delivery, ownership, and resource domain

1. Create and send a link by email and by each supported chat provider. Verify the message contains label, build, result, and link. Send a sample webhook message and confirm response status/body are bounded and displayed.
2. For a running build, select send-when-finished. Complete it as success, failure, then abort in separate runs. Confirm delivery starts after finalization and retries at 1, 5, and 15 minutes when a simulated failure occurs.
3. Confirm the sharer can extend/revoke their link, a job/folder owner can revoke only within scope, and an administrator can filter and bulk revoke controller-wide links.
4. Configure a resource domain and create a share. Confirm the copied URL starts on that host, opens without Jenkins credentials, and continues through the normal Jenkins host after the resource wrapper lifetime elapses.
5. Confirm shared pages retain supported controller branding while omitting job navigation, breadcrumbs, and search.

