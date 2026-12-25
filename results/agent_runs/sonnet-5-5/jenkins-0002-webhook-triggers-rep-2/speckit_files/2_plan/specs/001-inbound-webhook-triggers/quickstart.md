# Quickstart: Validating Inbound Webhook Triggers

Prerequisites: JDK 17+ and Maven (the repository's standard toolchain), `curl`, `openssl`. Build and test commands run from the repository root.

## 1. Automated checks

```bash
mvn -pl core test -Dtest='jenkins.webhooks.*Test'          # unit: JSONPath, glob, signatures, redaction, origin rule
mvn -pl test test -Dtest='jenkins.webhooks.*Test,*Webhook*CommandTest'   # integration + CLI
mvn -pl core,test spotless:check                          # formatting, per repo convention
```

Expected: all green. The integration suite covers the permission matrix (SC-003), concurrent duplicates (SC-005) and restart recovery.

## 2. Run Jenkins locally

```bash
mvn -pl war -am -DskipTests install && mvn -pl war jetty:run   # or the repository's documented dev run
```

Create a freestyle job `demo` with a string parameter `BRANCH`.

## 3. Create a hook and send a delivery (US1, US2)

1. Open **demo → Webhooks → Add webhook**. Choose Generic, event `trigger`, ref pattern `refs/heads/main`, and map `BRANCH ← $.ref`. Copy the secret shown once, and the hook URL `/webhook/<id>/`.
2. Send a signed delivery:

```bash
BODY='{"event":"trigger","ref":"refs/heads/main"}'
SIG="sha256=$(printf %s "$BODY" | openssl dgst -sha256 -hmac "$SECRET" -hex | sed 's/.* //')"
curl -i -X POST "http://localhost:8080/webhook/$HOOK_ID/" -H "X-Jenkins-Signature: $SIG" -d "$BODY"
```

Expected: `202 {"delivery":"…"}`, a build starts as the hook owner with the cause "Started by webhook …", and `BRANCH` equals `refs/heads/main`.

3. Negative checks:
   - A wrong signature gives `403`, a random hook ID gives `404`, and `ref` `refs/heads/x` gives `202` but is shown as `filtered` with the reason.
   - Resending the same `X-Jenkins-Delivery` gives `202` and is recorded as `duplicate`.

## 4. Deliveries, redelivery, permissions (US3, US5)

- As a Read-only user: the Deliveries tab shows the reasons and the raw request, with `X-Jenkins-Signature` shown as `[redacted]`, and there is no Redeliver button. `POST …/redeliver` returns 403.
- As a user with Build: Redeliver creates `<id>-r1`.
- Remove Build from the owner and send a delivery: no build starts, and the reason is recorded.

## 5. Callback (US6)

Run `python3 -m http.server 9000` or any listener. Set the hook's callback URL to `http://localhost:9000/cb`. Send a delivery with `callback_url` pointing at `http://localhost:9000/other` (accepted) and at `http://evil.example/` (ignored, with the reason recorded). Expected: exactly one result POST per delivery after the build finishes.

## 6. CLI and admin (US9, US10)

```bash
java -jar jenkins-cli.jar -s http://localhost:8080/ create-webhook demo --preset generic --name ci --event trigger
java -jar jenkins-cli.jar -s http://localhost:8080/ list-webhooks demo
```

Expected: the secret is printed once by `create-webhook` and never by `list-webhooks`. Start with `-Djenkins.webhooks.WebhookRootAction.enabled=false`: the Webhooks links and commands are gone and `/webhook/<id>/` answers `404`.

See [contracts/](contracts/) for the exact wire formats and [data-model.md](data-model.md) for entities.
