# Quickstart: Validating Inbound Webhook Triggers

## Prerequisites

JDK 21 or 25, Maven, `curl`, `openssl`. See `CONTRIBUTING.md`.

```bash
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl war hpi:run        # http://localhost:8080/jenkins/
```

## Automated checks

```bash
mvn -pl core test -Dtest='Webhook*Test'
mvn -pl test test -Dtest='Webhook*Test'
yarn test && yarn lint
mvn spotless:check
```

All must pass. Security-relevant suites are listed in [plan.md](plan.md#test-strategy).

## Manual setup

1. Enable security, with users `alice` (Read, Configure, Build), `bob` (Read, Configure) and `carol` (Read), and no anonymous access.
2. Create `payments-api` with string parameters `BRANCH`, `GIT_SHA`, `ENV`.
3. As `alice`: **Webhooks → Add webhook**, Generic, event `trigger`, defaults otherwise. Copy the URL and secret.

```bash
URL='<hook url>'; SECRET='<secret>'; HOOK='<hook id>'
BODY='{"event":"trigger","ref":"refs/heads/main","sha":"abc123","sender":"me"}'
sign() { printf '%s' "$1" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //'; }
send() { curl -si -X POST "$1" -H 'Content-Type: application/json' -H "X-Jenkins-Delivery: $2" -H "X-Jenkins-Signature: sha256=$3" --data-binary "$BODY"; }
```

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | `send "$URL" d1 "$(sign "$BODY")"` | `202`, `{"delivery":"d1"}`; one build as `alice` with `BRANCH=refs/heads/main`, `GIT_SHA=abc123` |
| 2 | Repeat 1; then 20 parallel copies of a new ID | Repeats are `duplicate`; one build per ID |
| 3 | `send "$URL" d2 bad`, then with the right signature | `403` and no build; then `202` and a build |
| 4 | Generate a signed URL with `ENV=prod-eu`; send to it, then change it to `prod-us` | Build has `ENV=prod-eu`; altered URL gives `403` |
| 5 | Send with a wrong hook ID; with the hook disabled; with `BODY=x` signed | `404`; `202` and `disabled`; `400` and `failed` |
| 6 | Set ref pattern `refs/heads/release/*` and send | `filtered`, naming ref and pattern |
| 7 | As `carol`, open Deliveries and the API | Reasons and payload visible, no signature or secret; no Redeliver, and calling it gives `403` |
| 8 | As `bob`, change the mapping in the UI and by uploading `config.xml`; upload it unchanged; disable the hook | Refused; refused; accepted; accepted |
| 9 | As a second job owner with Item/Build, upload XML naming `alice` as owner of a new hook | The uploader is the owner |
| 10 | Save the ordinary job configuration page; copy the job | Hooks unchanged; the copy has a new ID, no secret, and is disabled |
| 11 | Delete `alice`'s account and send | `202`, `failed` with reason; hook page offers **Take ownership** |
| 12 | Set the callback URL to `http://127.0.0.1:9000/` or `http://169.254.169.254/` | Build runs; callback not sent, with reason |
| 13 | List a private test host as administrator, use it as callback URL | One POST as in [result-callback.md](contracts/result-callback.md); 5xx is retried 3 times |
| 14 | Send, then restart Jenkins | History remains; sending the same ID gives `duplicate` |
| 15 | Start with `-Djenkins.webhooks.enabled=false` | `404`, no link; hooks return after removing it |

For 4, `url_signature` can be reproduced as described in [inbound-http.md](contracts/inbound-http.md):

```bash
Q='ENV=prod-eu'; SIG=$(sign "$(printf 'jenkins-webhook-url:v1\n%s\n%s' "$HOOK" "$Q")")
send "$URL?$Q&url_signature=sha256=$SIG" d3 "$(sign "$BODY")"
```

## Performance

Send 50 signed deliveries per second for 5 minutes with 10 KB bodies to a hook whose events do not match. The 99th percentile acknowledgement in `/manage/webhook-metrics/` must be under 200 ms (FR-053). Then point the same load at buildable jobs and compare the scheduling delay of an unrelated timer job with an idle run (FR-054).
