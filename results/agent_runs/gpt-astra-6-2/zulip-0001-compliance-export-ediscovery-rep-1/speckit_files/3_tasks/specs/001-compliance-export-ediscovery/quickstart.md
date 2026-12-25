# Post-implementation validation

Use a provisioned disposable source server with PostgreSQL, a running worker, private encrypted export storage, a configured HTTPS test receiver and an explicitly authorized test MinIO endpoint. Use a separate clean instance of the same Zulip version for import. Configure COMPLIANCE_EXPORT_ENABLED in source test settings and start the development environment with `./tools/run-dev`. The proposed routes and bundle layout are in [api.md](contracts/api.md) and [bundle.md](contracts/bundle.md).

1. Create Dana (owner), Vera (ordinary member), an administrator, five custodians, a second realm and a receiver. With the group empty all three users must be denied discovery. Assign Vera through realm settings. Verify Vera's ordinary privileges and portability consent behavior. Issue a token, poll repeatedly, remove Vera and confirm the same token and an earlier operator download grant are denied. Reassign for subsequent tests.
2. Inventory source IDs, histories, participants, reactions and upload byte digests before collection. Include an authored public post, a private post by a nonconsenting custodian, a channel post by a subscribed noncustodian, a personal and group DM, an edit with an old upload, and date-boundary controls. Place two overlapping holds, edit and delete covered messages, run retention and attachment cleanup and remove a custodian. Check ordinary clients see normal deletion and no hold events. Release one hold and verify the other still covers the records.
3. Submit a job using a member API key, replacing the shell variables with source fixture values:

   ```bash
   curl -fsS -u "$VERA_EMAIL:$VERA_API_KEY" "$SOURCE/api/v1/compliance/exports" \
       --data-urlencode 'matter=LIT-2027-014' --data-urlencode "custodian_ids=$CUSTODIAN_IDS_JSON"
   curl -fsS -u "$VERA_EMAIL:$VERA_API_KEY" "$SOURCE/api/v1/compliance/exports/$JOB_ID"
   ```

   Use the returned ID as JOB_ID. Change a fixture immediately after acceptance, interrupt a worker mid-page and resume. Require one record per matching source ID at the original boundary. Run a restricted channel/date collection and an empty collection. Reject foreign selectors, reversed dates and empty custodians before enqueue. Remove a required fixture object to force a specific collection failure with no published archive.
4. Request and follow a download grant, unpack the archive, and run the following in the clean review instance. Repeat each import with a fresh subdomain. Compare the independent inventory to the imported rows and file bytes using source-to-import identity mappings. Expect exact coverage, zero unrelated messages, valid old edit links and unusable source credentials, including for an empty result.

   ```bash
   ./manage.py import review "$EXTRACTED_REALM_DIRECTORY"
   ```

5. Exercise one callback through acknowledgement and actual fetch. Run two weekly ticks with a controlled clock. Interrupt the first upload, mutate an older responsive message, then restore MinIO. Verify identical bytes across retries, one acknowledged interval, and inclusion of the later change in the next interval. Reject an unapproved destination/redirect. Disable discovery mid-run, confirm no new jobs, handoffs or fetches and verify holds continue preserving data.
6. Check a foreign-realm job ID gives the same response as an absent ID. Delete a ready job and check prior grants immediately fail and storage cleanup completes. Advance the clock through 30 days for an undelivered and a callback-delivered job. Verify availability independently of delivery outcome. Release the last hold and run retention after other pins expire. Export audit history and reconstruct all actions, actors, scopes, attempts, retrievals and disposal without secret values.
7. Run the existing regression modules and the proposed feature suite in the provisioned checkout:

   ```bash
   ./tools/test-backend zerver.tests.test_realm_export zerver.tests.test_import_export zerver.tests.test_retention zerver.tests.test_compliance_export
   ./tools/lint
   ```

Include transaction/concurrency tests with independent DB connections and a multi-page collection with a bounded query/page and memory budget. Measure write-lock waits and queue lag under concurrent sends, edits and bulk retention. Test both filesystem and S3 source storage, duplicate queue events and crash recovery between remote acknowledgement and local commit.
