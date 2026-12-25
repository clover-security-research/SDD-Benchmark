# Quickstart: Validating Inbound Webhook Triggers

Run commands from the repository root.

## Prerequisites

- JDK 21 or 25, Maven, `curl`, `openssl`
- Node and Yarn are installed by the Maven build

## Build and automated tests

```bash
mvn -am -pl war,bom -Pquick-build clean install          # fast build without tests
mvn -am -pl core test -Dtest='jenkins/webhooks/*Test,jenkins/webhooks/**/*Test' -Dsurefire.failIfNoSpecifiedTests=false
mvn -am -pl war,bom -Dmaven.test.skip=false -DskipTests -Pquick-build install
mvn -pl test test -Dtest='jenkins/webhooks/*Test,jenkins/webhooks/**/*Test'           # integration and restart tests
yarn test && yarn lint                                   # front end
```

Expected: all pass. To try it by hand:

```bash
java -jar war/target/jenkins.war
```

Create the users `alice` and `bob`, a user `reader` with only Overall/Read and Item/Read, and a job `demo` with a string parameter `BRANCH`, a string parameter `ENV` and a password parameter `TOKEN`.

## Send helper

Create a **Generic** hook on `demo` as `alice`, with these mappings: `BRANCH ← $.ref`, `ENV ← $.env`, `TOKEN ← $.token`. Set the values it shows:

```bash
JENKINS_URL=http://localhost:8080; HOOK=…; SECRET=…
send() {  # send <body> <delivery-id> [query-with-signature]
  local sig; sig=$(printf '%s' "$1" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //')
  curl -s -w '\n%{http_code}\n' -X POST "$JENKINS_URL/webhook/$HOOK/${3:+?$3}" \
    -H 'Content-Type: application/json' -H "X-Jenkins-Signature: sha256=$sig" \
    -H "X-Jenkins-Delivery: $2" --data-binary "$1"
}
```

## Scenarios

| # | Do | Expect | Story |
|---|---|---|---|
| 1 | `send '{"ref":"refs/heads/main","token":"hunter2"}' d1` | `202`, `{"delivery":"d1"}`; one build as `alice` with the webhook cause | 1, 2 |
| 2 | Same with a wrong `SECRET` | `403`; no build; entry under rejected calls, without a body | 1 |
| 3 | Repeat scenario 1 | `202`; `duplicate`; no build | 4 |
| 4 | Set the ref pattern to `main`, send `refs/heads/feature/x` as `d2` | `filtered`; the reason names ref and pattern | 2, 3 |
| 5 | Open `d1` as `reader`, in the UI and through the API | `hunter2` is masked in parameters and body; signature redacted; no **Redeliver** | 3, 11 |
| 6 | Redeliver `d1` as `alice` | New delivery `d1-r1`, one build, requester shown | 7 |
| 7 | Generate a URL for `ENV=prod-eu` and send its query as the third argument | Build has `ENV=prod-eu` | 9 |
| 8 | Change `ENV` in that URL | `403` | 9 |
| 9 | As `bob` (Configure and Build on `demo`), change the ref pattern | Owner stays `alice`; the change log shows `bob` and the field | 6 |
| 10 | As `bob`, export `config.xml`, set `ownerId` to `admin`, submit | The owner does not become `admin` | 6 |
| 11 | As `bob`, add to **Also start** a job he may not build | Refused; hook unchanged, both in the UI and through `config.xml` | 5 |
| 12 | Remove `alice`'s Item/Build, send again | `failed` with the reason | 1 |
| 13 | Send with callback URL `http://127.0.0.1:9000/` and that host allowed | Callback `REFUSED`; nothing reaches port 9000 | 8 |
| 14 | Send, kill Jenkins (`kill -9`) at once, restart | Delivery is processed; at most one build | 4 |
| 15 | Copy `demo` | The copy's hook has a new URL and is disabled | 11 |
| 16 | Restart with `-Djenkins.webhooks.enabled=false` | Endpoint `404`, link hidden, hooks still in `config.xml` | FR-051 |

Exact formats: [delivery endpoint](./contracts/delivery-endpoint.md), [callback](./contracts/result-callback.md), [API and CLI](./contracts/web-api-and-cli.md), [job configuration](./contracts/job-configuration.md).

## Load check

On a controller with production-like storage, send 50 signed deliveries per second for 10 minutes to several hooks, using any load tool that can compute an HMAC per request. Then read `manage/webhooks/api/json`.

- Acknowledgement p99 is below 200 ms and there is no `503` (SC-002).
- The time to schedule manual builds is the same as with an equal number of manual builds and no webhooks (SC-010).
- Every acknowledged ID is in the history or was pruned after completion (SC-009).

## Provider check

Before release, connect one real repository per provider and confirm the headers, and the fields marked as unconfirmed in the delivery contract. For Bitbucket Cloud, force a `5xx` and record whether `X-Request-UUID` stays the same on the retry.
