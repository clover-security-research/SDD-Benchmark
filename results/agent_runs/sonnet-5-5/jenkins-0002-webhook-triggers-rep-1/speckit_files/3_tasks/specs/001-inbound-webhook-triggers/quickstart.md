# Quickstart: validating Inbound Webhook Triggers

## Prerequisites
Java 17 and Maven; from the repo root `mvn -DskipTests -pl core,war -am install` once.

## Automated validation
- Unit: `mvn -pl core test -Dtest='jenkins.webhook.*Test'`
- Integration: `mvn -pl test test -Dtest='jenkins.webhook.*Test,*Webhook*CommandTest'`
- Format/static checks: `mvn -pl core,test spotless:check spotbugs:check` (as in CI)

## Manual scenario (dev instance: `mvn -pl war jetty:run`)
1. Create a parameterized job with `BRANCH`, `GIT_SHA`, `ENV`.
2. Job → Webhooks → add a Generic hook; copy URL and one-time secret.
3. Send a signed delivery:
   `body='{"ref":"main","head_commit":{"id":"abc"}}'; sig=$(printf %s "$body" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //'); curl -i -H "X-Jenkins-Signature: sha256=$sig" -d "$body" "$URL?ENV=prod-eu"`
   Expect `202` with a delivery ID; a build with mapped values; URL `ENV` wins (US1).
4. Wrong secret → `403`; unknown ID → `404`; disabled hook → `202` and outcome `disabled` (US1).
5. Repeat the same `X-Jenkins-Delivery` twice, sequentially and in parallel → one build (US5).
6. Set a non-matching ref pattern → Deliveries tab shows `filtered` with reason; headers masked (US2).
7. Add also-start jobs (US3), callback URL to a local receiver (US4); stop the receiver to see retries.
8. As a user with only Read: no Deliveries detail, no Redeliver; as a configurer+builder: Redeliver runs as that user (US6).
9. As a teammate, edit events (owner unchanged); try adding also-start (rejected until Take ownership) (US7).
10. `java -jar jenkins-cli.jar create-webhook ...` / `list-webhooks` (secret only on create); export and re-import config.xml (US8). Set `-Djenkins.webhook.WebhookRootAction.DISABLED=true` to hide the feature.

Contracts: [http-endpoints](contracts/http-endpoints.md), [cli-commands](contracts/cli-commands.md), [callback-payload](contracts/callback-payload.md). Entities: [data-model](data-model.md).
