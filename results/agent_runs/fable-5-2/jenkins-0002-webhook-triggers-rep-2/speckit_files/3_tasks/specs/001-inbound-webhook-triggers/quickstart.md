# Quickstart: Validating Inbound Webhook Triggers

How to build, run and check the feature end to end. Contracts: [delivery endpoint](./contracts/delivery-endpoint.md), [callback](./contracts/callback.md), [REST API](./contracts/rest-api.md), [CLI](./contracts/cli.md). Entities: [data-model.md](./data-model.md).

## Prerequisites

- JDK 21 or 25, Maven 3.9.6+, Node.js and Yarn as described in `CONTRIBUTING.md`
- `curl`, `openssl`

## Build and run

```sh
# Build the WAR without tests
mvn -am -pl war,bom -Pquick-build clean install

# Run Jenkins from source at http://localhost:8080/jenkins/
mvn -pl war jetty:run
```

Front-end changes: `yarn start` in a second terminal while `jetty:run` is running.

## Automated tests

```sh
# Unit tests (signature check, path notation, glob, destination rules, reconciliation rules, statistics)
mvn -pl core test -Dtest='jenkins.webhooks.**'

# Functional tests (endpoint, permissions on every change path, dedupe, fan-out, redeliver, callback, CLI, API, restart)
mvn -pl test test -Dtest='jenkins.webhooks.**,hudson.cli.*WebhookCommandTest'

# Formatting and static checks
mvn spotless:apply
mvn -pl core,test verify -DskipTests
yarn lint
```

## Manual scenarios

Set up once: enable security with two users, `alice` and `bob` (matrix authorization from the test instance or any strategy), and a parameterized freestyle job `demo` with string parameters `BRANCH`, `GIT_SHA`, `ENV`.

```sh
J=http://localhost:8080/jenkins
send() {  # send <hook-id> <secret> <body> [query] [delivery-id]
  sig=$(printf '%s' "$3" | openssl dgst -sha256 -hmac "$2" -hex | sed 's/^.* //')
  curl -s -o /dev/stderr -w '%{http_code}\n' -X POST "$J/webhook/$1/${4:+?$4}" \
    -H 'Content-Type: application/json' -H "X-Jenkins-Signature: sha256=$sig" \
    ${5:+-H "X-Jenkins-Delivery: $5"} --data-binary "$3"
}
```

### 1. Create a hook and trigger a build (Story 1)

1. As `alice`: `demo` → **Webhooks** → **Add webhook**, preset Generic, events `trigger`, mapping `BRANCH ← $.ref`, `GIT_SHA ← $.sha`, allow `ENV` in the URL. Save.
2. **Expect**: hook URL and secret shown; after leaving the page the secret is not shown anywhere.
3. `send $ID $SECRET '{"ref":"refs/heads/main","sha":"abc123"}' 'ENV=prod-eu&X=1'`
4. **Expect**: `202` and `{"delivery":"…"}`; one build of `demo` with `BRANCH=refs/heads/main`, `GIT_SHA=abc123`, `ENV=prod-eu`; cause "Started by webhook … (delivery …) from 127.0.0.1"; the delivery shows `X` as ignored.
5. `send $ID wrong-secret '{}'` → **expect** `403`, no build, a `rejected` entry without body.

### 2. Filters and reasons (Stories 1, 3)

1. Set ref pattern `refs/heads/main`; send `{"ref":"refs/heads/feature/x"}`.
2. **Expect**: `202`; Deliveries shows `filtered: ref refs/heads/feature/x does not match refs/heads/main`.
3. Send a body containing `<script>alert(1)</script>` in a field and expand the delivery. **Expect**: literal text; `X-Jenkins-Signature` shown as present/redacted.

### 3. Duplicates (Story 4)

1. `send $ID $SECRET '{"ref":"refs/heads/main"}' '' dup-1` twice, then twice in parallel with `dup-2` (`& wait`).
2. **Expect**: all `202`; exactly one build per ID; the other copies are `duplicate`.

### 4. Not a side door (Story 2)

1. Create job `secret-deploy` that only `alice` may build. `bob` may configure and build `demo`.
2. As `bob`, add `secret-deploy` to **also start** on alice's hook → **expect** refusal: "secret-deploy: no such job, or you are not permitted to build it." Same text for `no-such-job`.
3. As `alice`, add `secret-deploy`. As `bob`, try to edit the mapping, regenerate the secret, take ownership → **expect** refused; disable → allowed.
4. Remove alice's Build permission on `secret-deploy`; send a delivery → **expect** `demo` builds, `secret-deploy` listed as not started.
5. As `bob`, `GET $J/job/demo/config.xml`, change `<owner>` to `alice` on a hook bob owns and add an also-start job bob cannot build, `POST` it back → **expect** refusal and unchanged configuration. Re-post the unmodified XML → **expect** success with hooks and owners unchanged.

### 5. Fan-out and redeliver (Stories 5, 6)

1. Hook with two also-start jobs; send one delivery → **expect** three builds linked from the delivery, each with only the parameters it defines.
2. As a user with Item/Read only, `POST …/deliveries/<record>/redeliver` → **expect** `403`. As a user with Build on all targets → **expect** a new delivery `<id>-r1` referencing the original and naming the user.
3. **Expect** no Redeliver action on `rejected` entries.

### 6. Callback (Story 7)

1. Start any HTTP server that accepts `POST` and prints requests, listening at `http://localhost:9000/cb` (for a single request, `nc -l 9000` is enough).
2. Send a delivery with `"callback_url":"http://localhost:9000/cb"` → **expect** no request; delivery shows "callback destination not permitted".
3. As administrator add `http://localhost:9000/` to **Permitted callback destinations**, and on the hook add the same allowed prefix. Send again → **expect** exactly one `POST` after the build ends, with `X-Jenkins-Callback-Signature`; status and latency on the delivery. Verify the signature with the recipe in the callback contract.
4. Post that callback body with its signature header back to the hook URL as `X-Jenkins-Signature` → **expect** `403`.

### 7. Administration, CLI, conversion, restart (Story 8)

1. Set history size to 5, send 7 deliveries → **expect** 5 retained.
2. `java -jar jenkins-cli.jar -s $J -auth alice:TOKEN create-webhook demo --preset generic --name cli` → secret printed once; `list-webhooks demo` shows no secret; `delete-webhook demo <id>`.
3. Enable **Trigger builds remotely** on `demo` → **expect** the **Convert to webhook** banner; convert → new Generic hook with a new secret; the old token URL still works.
4. Send a delivery and stop Jenkins immediately; start it again → **expect** the delivery present with a final outcome.
5. Restart with `-Djenkins.webhooks.enabled=false` → **expect** `404` from the endpoint and no Webhooks/Deliveries links.

### 8. Performance spot check (SC-002)

Send 50 signed deliveries per second for 60 s (for example with `hey` or a shell loop) and read **Manage Jenkins → Webhook statistics**. **Expect**: 99th percentile time to answer under 200 ms; backlog depth returns to 0.
