# Quickstart Validation: Inbound Webhook Triggers

This guide describes end-to-end validation scenarios for implementation and review. It does not add product setup beyond the feature's intended Jenkins UI and provider configuration.

## Prerequisites

- A Jenkins controller built from this checkout with the core tests available.
- A test job that accepts a string parameter such as `BRANCH` and a Jenkins user with `Item.CONFIGURE`, `Item.READ`, and `Item.BUILD` on that job.
- For provider scenarios, a reachable controller URL and a test provider or local HTTP client capable of computing the specified HMAC. Avoid using a production secret.

## Build and test commands

Run focused core tests after implementation:

```sh
mvn -pl core -DskipTests=false -Dtest='**/jenkins/webhook/*Test' test
```

Run the full core test module when validating interactions with general job configuration, security, queue, and listener behavior:

```sh
mvn -pl core -DskipTests=false test
```

Start Jenkins from the repository's normal development workflow and open a test job's **Webhooks** action.

## Scenarios

1. **Configure and authenticate**: Create a Generic hook with `event=trigger`, a `$.ref` mapping to `BRANCH`, and a generated secret. Copy the secret once. Send a correctly signed JSON request to the displayed URL. Expect a prompt `202` response containing the delivery ID, one build under the hook owner's authority, and a delivery record. Repeat with a missing/incorrect signature; expect `403`, no build, and a redacted rejected record when attributable.
2. **Filter and override parameters**: Set event and glob ref filters. Send a request that fails each filter and verify a `FILTERED` record with a reason and no build. Send a matching request with a query `BRANCH=override`; verify query value wins and values above 4 KiB are not passed.
3. **Deduplicate and recover**: Send the same provider delivery ID twice, including concurrent requests. Expect one build chain and a duplicate outcome for the repeated ID. Restart Jenkins with a durable pending record and verify processing resumes without admitting the same key twice.
4. **Permission boundaries and redelivery**: Configure an additional target the hook owner cannot build and verify it is recorded as unavailable without bypassing permissions. As a read-only user, inspect request details and confirm token/signature headers are masked. Redeliver an authenticated filtered delivery after changing its filter; expect a new ID linked to the original and processing under current configuration.
5. **Callback lifecycle**: Configure a test callback receiver, trigger multiple targets, and wait until all builds finish. Verify exactly one callback contains each build result, and inspect callback status, latency, attempts, and bounded response content in delivery details. Exercise timeout/5xx behavior and confirm callback failure does not rerun builds.
6. **Automation and legacy conversion**: Export and restore the job configuration, checking hook settings survive and credentials remain encrypted. Exercise equivalent CLI and programmatic list/create/delete/detail/redeliver operations with both authorized and unauthorized users. Convert a legacy remote-trigger token to a Generic hook and verify the legacy trigger still works.

For the exact request, response, permission, and callback shapes, see [contracts/webhook-api.md](contracts/webhook-api.md). For persisted entities and state transitions, see [data-model.md](data-model.md).
