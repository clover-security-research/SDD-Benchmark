# Quickstart: Validating Inbound Webhook Triggers

These scenarios prove the feature end to end once it is implemented. Request formats are in [contracts/receiver.md](./contracts/receiver.md).

## Prerequisites

- JDK 21 or 25, Maven 3.9.6+, `curl`, `openssl`
- For signing in as different users: a Jenkins security realm with `alice` (administrator), `bob` (Item/Read, Configure and Build on one job) and `carol` (Item/Read only)

## Build and run

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run          # http://localhost:8080/jenkins/
```

## Automated tests

```sh
mvn -pl core test -Dtest='jenkins.webhooks.**'
# The first command's quick-build profile skips test classes, so build once without it:
mvn -am -pl war,bom clean install -DskipTests
mvn -pl test test -Dtest='jenkins.webhooks.**,*Webhook*CommandTest'
```

Expected: all pass. Before submitting, also run `mvn -pl core spotless:apply` if the repository's format check reports problems, and `yarn lint` if JavaScript or styles changed.

## Shared setup

As `bob`, create a job `demo` with string parameters `ENV` and `BRANCH`. Open **Webhooks → Add webhook**, choose **Generic**, and copy the URL and secret:

```sh
URL='http://localhost:8080/jenkins/webhook/<hook-id>/'
SECRET='<secret>'
BODY='{"event":"trigger","ref":"refs/heads/main"}'
sign() { printf '%s' "$1" | openssl dgst -sha256 -hmac "$SECRET" | awk '{print $NF}'; }
send() { curl -s -w '\n%{http_code}\n' "$1" -H 'Content-Type: application/json' \
  -H "X-Jenkins-Delivery: $2" -H "X-Jenkins-Signature: sha256=$(sign "$BODY")" --data-binary "$BODY"; }
```

## Scenarios

| # | Do this | Expect | Covers |
|---|---|---|---|
| 1 | `send "$URL" d-1` | `202`, `{"delivery":"d-1"}`. One build as `bob` with `BRANCH=refs/heads/main`, cause "Started by webhook … (delivery d-1) from …" | Stories 1, 3 |
| 2 | Repeat scenario 1 | `202`, listed as `duplicate`, no build | Story 4 |
| 3 | Restart Jenkins and repeat | Same as scenario 2 | Story 4 |
| 4 | `for i in $(seq 100); do send "$URL" d-2 & done; wait` | Exactly one build | SC-004 |
| 5 | Change `BODY` after computing the signature | `403`. A rejected attempt without content, and no build | SC-005 |
| 6 | `send "$URL?ENV=prod-eu" d-3` | `403` | Story 3 |
| 7 | Make a signed URL for `ENV=prod-eu` on the hook page, then send to it | Build with `ENV=prod-eu`. Editing the URL gives `403` | Story 3 |
| 8 | Set ref pattern `refs/heads/release/*` and send `d-4` | `filtered`, naming the ref and pattern. After fixing the pattern, sending `d-4` again builds | Stories 2, 4 |
| 9 | As `carol`, open the delivery | Content is visible, signature shown as redacted, no **Redeliver**. A direct `POST` to redeliver gives `403` | Stories 2, 7 |
| 10 | As `bob`, `POST config.xml` with `<owner>alice</owner>` | Owner is still `bob` | Story 5 |
| 11 | As `bob`, add a job he cannot build to **also start**, on the page and in `config.xml` | Both refused, nothing changed, and the same message as for a job that does not exist | Story 5 |
| 12 | Remove Item/Build from `bob` and send `d-5` | `failed` with the reason, and no build | Story 1 |
| 13 | Set a callback URL in the body (`callback_url`) with an empty allow-list | Build runs, callback `blocked`, and no request at the destination | SC-009 |
| 14 | Allow the destination, send again, and restart Jenkins during a Pipeline build | One callback after the build finishes | Story 8 |
| 15 | Copy the job | The copy's hook has a new URL, no secret, and is disabled | Edge case |
| 16 | Start with `-Djenkins.webhooks.enabled=false` | No pages, `404` from the URL. Hooks return after a normal restart | FR-048 |

## Secret check

After running the scenarios, this must print nothing:

```sh
grep -rF -- "$SECRET" war/work
```

Also search the console log for the secret and for the output of `sign "$BODY"`.

## Load check

Send 50 correctly signed deliveries per second, each with a new ID, for 10 minutes to a hook whose pattern filters most of them. Expect p99 acknowledgement ≤ 200 ms on **Manage Jenkins → Webhooks**, no `503`, and no measurable change in the time **Build Now** takes to queue a build, compared with an idle controller.
