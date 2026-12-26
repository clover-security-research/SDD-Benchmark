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
