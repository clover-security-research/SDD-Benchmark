# Validation after implementation

Use JDK 21 or 25, Maven 3.9.6+, curl, OpenSSL and an isolated controller. From the repository root run the planned tests and launch the WAR:

```sh
mvn -am -pl war,bom -Pquick-build clean install
mvn -pl core,test -Dtest='Webhook*Test' -Dsurefire.failIfNoSpecifiedTests=false test
mvn -pl war hpi:run
```

Confirm both modules actually ran webhook tests. Configure a Freestyle job with zero quiet period, String parameters BRANCH and GIT_SHA, and a shell step printing those two variables. Create a Generic trigger hook with default mappings and ref glob refs/heads/main. Copy its URL and one-time secret into a private Bash session.

```bash
read -r -p 'Hook URL: ' url
read -rs -p 'Secret (replace <hook-secret>): ' secret
body='{"ref":"refs/heads/main","sha":"abc123"}'
send_hook() {
  sig=$(printf %s "$body" | openssl dgst -sha256 -hmac "$secret" -hex | awk '{print $NF}')
  curl -si -H 'Content-Type: application/json' -H "X-Jenkins-Signature: sha256=$sig" \
    -H "X-Jenkins-Delivery: $1" --data-binary "$body" "$url"
}
send_hook demo1
send_hook demo1
body='{"ref":"refs/heads/topic"}'
send_hook demo2
unset secret
```

Expect three 202 responses, one build with refs/heads/main and abc123, a duplicate and a filtered row explaining the mismatch. Use disposable credentials because OpenSSL command arguments may be visible locally.

## Acceptance runs

- Run provider fixtures against the [contract](contracts/webhooks.md), including signed GitHub forms, GitLab merge requests, rotation, disabled hooks, chunked limits, invalid paths, Unicode and every error status. Race identical IDs across workers and restart after receipt, submission and callback. Verify one dispatch per hook, independent attempts and no unauthorized starts.
- Add three targets with different defaults. Override ENV and a false boolean by query. Revoke one target's Build before dispatch and another while queued. Check partial outcomes, owner identity, removal, takeover, downstream and credential access, Pipeline Graph View and unchanged ordinary builds.
- Compare UI and API as reader and builder. Check masking and inert markup. Replay through UI, CLI and POST. Check ambiguous IDs, linked attempts and original immutability. Have each partner explain a filtered ref unaided and retry.
- Approve a test HTTPS recorder in System. Finish two jobs at different times with success and failure, cancel a third queued job. Return 503 then 200. Verify no early POST, identical combined failure bodies and recorded response. Test blocked redirects, timeout exhaustion and zero-start suppression.
- Convert a token job and exercise both routes. Round-trip XML, update-job, forms, DSL and CasC. Reject forged metadata. Reduce retention, restart and compare views. Toggle the global flag off and on and verify preservation and admin-only settings.
- Drive 50 unique signed requests/s for ten minutes with idle executors. Compare client p99 and controller metrics with plan targets and partner timestamps. Stall workers to fill 10,000 slots, expect 503 on overflow and simulated disk failure. Verify queue lock traces exclude journal and network work.

## Local acceptance evidence

On 2026-12-25 the quick-build reactor produced a WAR using Maven 3.9.11 with Corretto 21 and 25. The final Webhook*Test selection passed on both JDKs with 8 core tests and 11 integration tests, zero failures and zero skips. Tests use disposable credentials. No partner systems or production jobs were involved.

- SC-02 and SC-03. A loopback WAR with a zero-quiet-period Freestyle job received Generic JSON, a signed GitHub form, GitLab push and Bitbucket Cloud push. Two identical requests per preset produced eight 202 responses and four builds. The console recorded the configured user. This local exercise does not establish partner timing.
- SC-04. The harness loads the job page, expanded history, and both JSON routes after a rejected request, an accepted request and a duplicate. Partner diagnosis and timing remain unobserved.
- Optional plugins. A second controller used workflow-job 1624.ve973eb_34e031, workflow-cps 4410.vb_cd9345ec5d5, configuration-as-code 2165.vcf993974c8eb_, and pipeline-graph-view 1176.v7f04b_3a_11877. A trusted test Pipeline logged the owner identity before a sleep, survived a controller restart, logged the same owner after resumption and completed successfully. The cause text contained the hook name, delivery ID and sender IP. CasC export included webhookConfiguration. Maintainer review and design-partner observations require participants outside this workspace.

- SC-05. A local HTTPS recorder received a single combined result after the primary succeeded and the secondary failed. It returned 503, then 200. The two POST bodies were byte-identical, included both build numbers, names, results and URLs, and reported FAILURE. Each job ran once. The disposable controller trusted the recorder certificate and explicitly approved its private origin.
- Job DSL 3772.v5f87da_c3620a_ created a Freestyle project. After hook creation, a DSL description update without a webhook section preserved one hook. After restart, CasC applied a second description change through its jobs section and the webhook list remained identical.
- Pipeline Graph View returned the cause text in the rendered stages page and early console output. A separate Pipeline bound a disposable secret using Credentials Binding and logged the owner identity without printing the credential.
- Saturation. The harness suspended workers, staged 10,000 pending attempts, resumed admission under the job lock and verified HTTP status 503 with no claim for the overflow ID. A separate test removed the backing log and verified writes fail closed.
- SC-01. The ten-minute run sent 30,000 unique signed Generic requests with a nonmatching ref at 50 per second. All returned 202. Client p99 was 1,453 ms before the writer lock changes.
- A Java Flight Recorder profile on the local WAR showed journal force operations lasting up to 777 ms. After moving disk flush and snapshot copying outside the admission monitor, the highest sampled admission monitor wait was 102 ms. No queue lock was observed around journal I/O or network sends. A 10,000-request follow-up at 50 requests per second returned 10,000 acknowledgments with p99 554 ms. SC-01 was not met on this storage.

## Launch measurement

Use an opt-in cohort of controllers at LTS launch. Each participating administrator records a local, pseudonymous identifier per job using a legacy remote token, the initial cohort size, and the launch date. Keep the identity mapping on the controller. Exclude credentials, job names, URLs and payloads from reports. Ask for aggregate counts only and honor withdrawal.

At six months compare the monthly average of webhook support tickets over the first six full post-launch months with the fixed baseline of 167 tickets over the preceding twelve months (13.92 per month). Apply the same category and deduplication rules to both periods. SC-06 requires a decrease of at least 50 percent. At twelve months divide distinct original cohort jobs converted to a webhook by the original cohort size for participating controllers. Count each job once even when its legacy trigger remains enabled. Report deleted jobs, controller withdrawals and missing follow-up separately. SC-07 requires at least 40 percent conversion. These are future checks and no outcome has been assumed.
