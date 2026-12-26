# Validate discovery on a disposable deployment

Run this guide after implementing the [API](contracts/api.md) and [archive contract](contracts/bundle.md). Use a provisioned source checkout, a second empty review server at the same commit and migration state, a controlled TLS callback receiver, and a disposable MinIO bucket. Keep source and review storage and credentials separate.

From the source checkout run:

```sh
./tools/provision
./tools/test-backend zerver.tests.test_realm_export zerver.tests.test_import_export zerver.tests.test_retention
./tools/test-backend zerver.tests.test_compliance_export
./tools/lint
./tools/run-dev
```

The compliance test module is a planned implementation deliverable. Configure the source server with COMPLIANCE_EXPORT_ENABLED enabled, encrypted private bundle storage, a test encryption key and endpoint approval for the test realm's receiver and MinIO. Run the compliance queue worker and periodic dispatcher. Use a second realm to exercise isolation.

1. As owner, try listing jobs before delegation. Expect denial. Assign one ordinary member through the realm group setting. Verify their listing now succeeds, their ordinary private-channel access is unchanged, and an unassigned owner, administrator and member still cannot list jobs. Mint a token and repeat with Bearer authentication.
2. Record a fixture inventory of source message IDs, authors, edit versions, attachment hashes and relationships. Include two overlapping custodians, a private channel joined and later left, a channel message outside the membership interval, a group DM, a reaction, a nonconsenting member and an unrelated control. Record membership boundaries. Place two overlapping holds, edit a message, delete an attachment-bearing message, delete a custodian account and run ordinary retention. Check confidentiality and usual visibility as a member.
3. Export using the delegated operator's test API key. Set BASE to the realm URL, CUSTODIANS to a JSON list of fixture IDs, and OPERATOR_EMAIL and OPERATOR_KEY to disposable credentials.

   ```sh
   curl --fail-with-body -u "$OPERATOR_EMAIL:$OPERATOR_KEY" \
     --data-urlencode "custodian_ids=$CUSTODIANS" --data-urlencode matter=trial \
     "$BASE/api/v1/compliance/jobs"
   ```

   Set JOB to the returned job_id. Poll until ready, request a grant, and save the archive.

   ```sh
   api="$BASE/api/v1/compliance/jobs/$JOB"
   curl --fail-with-body -u "$OPERATOR_EMAIL:$OPERATOR_KEY" "$api"
   url=$(curl -fsS -u "$OPERATOR_EMAIL:$OPERATOR_KEY" -X POST "$api/download-link" | jq -er .url)
   curl -fsS "$url" -o trial.tar.gz
   ```

4. Transfer the archive to the clean review server, extract into an empty directory, and set EXPORT_DIR to the directory containing realm.json. Run `./manage.py import review "$EXPORT_DIR"`. Compare imported evidence against the independent inventory, mapping by source identity. Require all expected versions, attribution, files and links, zero unrelated messages and no reusable secrets. Repeat on fresh review instances with one channel selected, an empty matching interval and edits on both sides of a snapshot cutoff.
5. Release one hold and run retention. Verify the other still protects all its evidence. Release the last hold twice and verify ordinary disposal eligibility. Disable the flag during an active hold, delete a message, re-enable and verify preservation. Remove a required source blob in a disposable fixture and verify a failed job identifies the missing file and emits no completion notice.
6. Reject empty lists, inverted dates and foreign IDs before enqueue. Compare response status and body for foreign and nonexistent job IDs. Poll via token and verify session and routine activity listings. Remove group membership and try status, an issued grant and a due transfer. All must be denied. Check the original owner portability export still honors consent.
7. Run two weekly intervals against MinIO using a controlled clock. Interrupt the first upload, edit an older responsive message and delete another, then restore the endpoint. Verify increasing delays, a stable first snapshot, one verified object per interval, cursor advancement on success and both changes in the second bundle. Repeat with worker termination after remote acceptance and before the local commit.
8. Request webhook delivery. Record the notice ID, fetch URL and expiry. Confirm acknowledgment leaves bytes available. Interrupt a fetch, then complete it and check independent transfer and notice outcomes. On separate jobs, delete while a retry is due and advance the clock through grant expiry and the configured bundle lifetime. Verify old URLs cease working and canceled retries never publish.
9. Export every page of the trial matter's audit history after job deletion. Compare grants, tokens, holds, requests, configuration changes, attempts, actual downloads, expiry and deletion with the recorded actions. Require the operator, scope, matter, destination, time and outcome where applicable. Check that exported events and logs contain no secrets.
