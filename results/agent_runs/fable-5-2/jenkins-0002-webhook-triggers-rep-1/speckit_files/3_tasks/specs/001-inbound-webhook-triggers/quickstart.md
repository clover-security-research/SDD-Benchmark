# Quickstart: validating Inbound Webhook Triggers

A run guide for proving the feature works end to end. Interfaces are specified in
[contracts/](contracts/), entities in [data-model.md](data-model.md).

## Prerequisites

- JDK 21 or 25, Maven 3.9.6+ (see `CONTRIBUTING.md`).
- `curl` and `openssl` for the manual scenarios.

## Build and automated tests

```sh
# build core + war without tests
mvn -am -pl war,bom -Pquick-build clean install

# unit tests of the feature (core module)
mvn -pl core test -Dtest='jenkins.webhook.**.*Test'

# integration tests of the feature (test module, JenkinsRule)
mvn -pl test test -Dtest='jenkins.webhook.**.*Test'

# formatting and frontend lint
mvn spotless:apply
yarn lint
```

Expected: all tests pass; no spotless, checkstyle or SpotBugs findings in `jenkins/webhook`.

## Manual scenarios

Start a development instance (`mvn -pl war hpi:run`, <http://localhost:8080/jenkins/>). Enable
security with three users and matrix-style permissions:

- `alice`: Item/Read, Configure, Build on `app` and on `svc-a`
- `bob`: Item/Read, Configure, Build on `app`; nothing on `svc-a`
- `carol`: Item/Read on `app` only

Create freestyle jobs `app` (string parameters `BRANCH`, `GIT_SHA`, `ENV`) and `svc-a`.

```sh
J=http://localhost:8080/jenkins
sign() { printf 'sha256=%s' "$(printf '%s' "$1" | openssl dgst -sha256 -hmac "$SECRET" | sed 's/^.* //')"; }
BODY='{"ref":"refs/heads/main","head_commit":{"id":"abc123"},"sender":{"login":"octo"}}'
```

### 1. Create a hook and build on push (story 1)

As `alice`: `app` → **Webhooks** → **Add webhook**, preset GitHub, events `push`. Copy the URL
into `HOOK` and the secret into `SECRET`.

```sh
curl -i -X POST "$HOOK" -H 'Content-Type: application/json' -H 'X-GitHub-Event: push' \
  -H 'X-GitHub-Delivery: d-1' -H "X-Hub-Signature-256: $(sign "$BODY")" -d "$BODY"
```

Expected: `202` and `{"delivery":"d-1"}`; a build of `app` starts whose cause names the hook,
`d-1` and the source address; `BRANCH=refs/heads/main`, `GIT_SHA=abc123`. Reloading the hook
page never shows the secret again.

```sh
curl -i -X POST "$HOOK" -H 'X-GitHub-Event: push' -H 'X-Hub-Signature-256: sha256=00' -d "$BODY"   # 403
curl -i -X POST "$HOOK" -H 'X-GitHub-Event: push' -d "$BODY"                                        # 403
curl -i -X POST "$J/webhook/00000000000000000000000000000000/" -d "$BODY"                           # 404
curl -i "$HOOK"                                                                                     # 405
head -c 6000000 /dev/zero | curl -i -X POST "$HOOK" --data-binary @-                                # 413
```

Expected: no build for any of these; the two `403` requests appear as `rejected` with time,
address, claimed event and reason only.

### 2. Deliveries tab (story 2)

As `carol`: `app` → **Webhooks** → **Deliveries**. Expected: delivery `d-1` with outcome
`triggered` and a build link; expanding it shows headers, query and body, with
`X-Hub-Signature-256` shown as "redacted"; no **Redeliver** button. Send a body containing
`<script>alert(1)</script>` as a value: it is displayed as text. Restart the instance: the list
is unchanged.

### 3. Filtering, mapping and URL parameters (story 3)

- Set ref pattern `refs/heads/main`; send a delivery with `"ref":"refs/heads/feature/x"` →
  `filtered`, reason shows ref and pattern.
- Send `X-GitHub-Event: release` → `filtered`, reason names the event.
- Send to `"$HOOK?ENV=prod-eu"` (sign the same body) → build has no `ENV` from the URL and the
  delivery notes "URL parameter ENV ignored". Add `ENV` to **Allowed URL parameters**, repeat
  with a new delivery ID → build has `ENV=prod-eu`.

### 4. Duplicates (story 4)

Repeat the request of scenario 1 with the same `X-GitHub-Delivery`. Expected: `202`, a
`duplicate` delivery, no second build. Then fire the same new ID twice in parallel:

```sh
for i in 1 2; do curl -s -X POST "$HOOK" -H 'X-GitHub-Event: push' -H 'X-GitHub-Delivery: d-par' \
  -H "X-Hub-Signature-256: $(sign "$BODY")" -d "$BODY" & done; wait
```

Expected: exactly one build, one `triggered` and one `duplicate` delivery.

### 5. Also start, shared editing, ownership (story 5)

- As `alice`, add `svc-a` to **Also start**. A delivery starts `app` and `svc-a`.
- As `bob`, open the hook: `svc-a` is not named ("1 entry not shown"). Try to save any change →
  refused with the generic also-start message. Try the same by posting an edited
  `job/app/config.xml` and by `update-job` → refused; the hook is unchanged.
- As `bob`, post a `config.xml` in which `<ownerId>` is `admin` → accepted only if nothing else
  changed, and the owner is still `alice`.
- As `bob`, **Take ownership**. A new delivery starts `app`; `svc-a` is listed as skipped with
  "hook owner may not build this job" (visible to `alice`, not to `bob` or `carol`).
- Remove `alice`'s Item/Build on `app` while she owns a hook → delivery is `failed`, "hook owner
  may not build this job".
- Copy `app` to `app2` as `alice` → the copy's hook has a different URL, is owned by `alice` and
  asks for **Regenerate secret**; the old secret is refused (`403`) at the new URL.

### 6. Redeliver (story 6)

As `alice`, press **Redeliver** on `d-1` → new delivery `d-1-r1`, referencing `d-1` and `alice`.
As `carol`, `POST …/delivery/<seq>/redeliver` directly → `403`. Regenerate the secret, then try
to redeliver `d-1` → refused. Redelivering a `rejected` entry is not offered and not possible.

### 7. Callback (story 7)

Run a local HTTP listener on port 9000 that logs POST bodies and answers `200`. Send a Generic-hook delivery with
`{"callback_url":"http://localhost:9000/cb"}`.

- Without approval: no connection is made; the delivery shows "callback destination not allowed".
- As administrator add `http://localhost:9000` under *Manage Jenkins → System → Webhooks →
  Approved callback destinations*; repeat → exactly one POST with the body of
  [contracts/callback.md](contracts/callback.md) after the build finished; status and latency
  are on the delivery.
- Make the listener answer `302` to `http://localhost:9001/` → not followed; outcome failed.

### 8. Administration, CLI, conversion, switch-off (story 8)

- `java -jar jenkins-cli.jar -s $J -auth alice:… list-webhooks app` → no secret in the output;
  `create-webhook app --name ci --preset generic` prints a secret once; as `carol` both
  `create-webhook` and `redeliver-webhook` fail with a permission error.
- `curl -u carol:… $J/job/app/webhooks/api/json` → hooks without secrets.
- Configure "Trigger builds remotely" on `app`; the job page shows **Convert to webhook** to
  `alice`/`bob`, not to `carol`. Convert → Generic hook, new secret shown once, the old
  `build?token=` URL still works.
- Switch the feature off in *Manage Jenkins → System*: no **Webhooks** link on jobs, hook URLs
  answer `404`. Switch it on again: hooks and history are intact.
- `manage/webhooks/` shows per-outcome rates, answer times, backlog and callback success rate.

## Load check (SC-002, SC-005)

With one Generic hook on a job whose builds are trivial, send 50 signed deliveries per second for
five minutes with unique IDs (any HTTP load tool that can add a per-request HMAC header, or a
short script around `curl --parallel`). Expected: 99th percentile of time to `202` under 200 ms
on `manage/webhooks/`, no `503`, and the number of `triggered` deliveries equals the number sent.
