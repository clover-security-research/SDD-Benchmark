# Public HTTP Contract

## Capability URL

- Without a resource domain, the share URL is rooted at the Jenkins public share route and contains an opaque high-entropy secret.
- With a resource domain, the copied URL uses the existing signed static-files wrapper for the internal public share route. After the resource wrapper's short validity period, it redirects to the same share route on the Jenkins root. The independent share secret controls feature expiry and revocation.
- The secret is the only recipient credential. No Jenkins login or session is required.
- Responses use no-store and no-referrer policies. The public page does not link to ordinary jobs or builds and omits job navigation, breadcrumbs, and search.

## Read operations

The routes are rooted at /shared-build/{secret}:

- GET /shared-build/{secret}: HTML page with summary and only selected sections.
- GET /shared-build/{secret}/api/json: narrow SharedBuildView projection with the same summary and included information as the page.
- GET /shared-build/{secret}/console and /consoleText: annotated console and plain-text download, only when Console is included.
- GET /shared-build/{secret}/testReport: tests summary and cases, only when Tests is included and data exists.
- GET /shared-build/{secret}/artifacts/ and /artifact/{path}: artifact listing and file transfer, only when Artifacts is included.
- GET /shared-build/{secret}/related/{jobPath}/{buildNumber}: related-build traversal, only when Related builds is selected. Related pages expose Summary, Console, Tests, and their own related list, with no Artifacts or Re-run.
- POST /shared-build/{secret}/rerun: queue a rerun, only when Re-run is included.
- GET /shared-build/{secret}/rerun/{queueId}/api/json: status for a run queued through this link.

Every endpoint resolves the same link record and re-checks all current policy and build lifecycle gates. A request for an unknown, expired, revoked, deleted, or policy-disabled link receives the same unavailable response to limit credential-state disclosure. Unselected or unavailable sections never fall through to normal Jenkins routes.

## Artifact transfer

Artifact responses preserve the original file name and support byte ranges. The initial transfer response provides an opaque transfer identifier. Resumptions use that identifier; a transfer is charged once after complete delivery is observed. Incomplete transfers do not count, and duplicate completion notifications are idempotent. At the limit, artifact requests return an explanatory exhausted-limit response while all other included sections remain available.

## Rerun and state changes

- Rerun requests use POST, are authorized by the link's Re-run capability, and go through Jenkins' normal queue. The public form includes a short-lived unpredictable action nonce and validates same-origin request metadata so a third-party page cannot trigger a rerun by submitting a blind cross-origin form.
- Only string and choice inputs are editable. The server preserves every other original parameter value.
- Public responses reveal only the queued build number and progress available through this link.
- Link creation, extension, revocation, delivery configuration, settings, and management operations are authenticated POST operations with Jenkins permission and crumb enforcement. Public rerun is the sole anonymous mutation and uses the link capability plus the per-page action nonce.
- Email or webhook delivery failure does not invalidate the copyable share URL. Test-webhook response bodies are size-limited; destinations are treated as secrets.

## Status behavior

- Public lookup failure or link unavailability: a generic unavailable response.
- Missing section: unavailable response without access to another route.
- Artifact limit exhaustion: explicit limit response.
- Rerun validation/queue failure: explicit user-facing failure with no broader job access.
- Management authorization failure: standard Jenkins access-denied handling.

## Data minimization

The public JSON projection does not expose Run's generic exported API, job configuration, environment variables, link secret, webhook values, or section data that was not selected.
