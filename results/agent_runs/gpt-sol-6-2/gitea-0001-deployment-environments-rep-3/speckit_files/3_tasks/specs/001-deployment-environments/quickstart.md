# Validation quickstart

Run after the corresponding release implementation is available. Use an isolated Gitea instance with a SQLite database, a registered compatible runner, a repository admin and two independent reviewers with repository write access. Install the checkout's Go, Node and pnpm versions and Git LFS per [build setup](../../docs/build-setup.md).

```bash
make help
make build
./gitea web
```

Complete local setup, enable repository Actions, set the opt-in in the active `app.ini` and restart. Follow the [workflow contract](contracts/interfaces.md). Use dummy credentials and assert equality or absence in jobs without printing values.

1. Create staging and production with different values under the same keys. Push a workflow containing a staging job, a production job and an untargeted job. Confirm each eligible job sees its own scope. Test a missing target, a fork workflow with existing run approval, and disabled opt-in. Confirm targeted jobs fail visibly and no runner receives their values. Confirm saved secrets cannot be read from settings.
2. Add a two-person quorum with overlapping user and team entries, branch pattern `release/*` and a short timer. Push on a matching branch and create a same-named tag pointing to the commit. Confirm the tag is denied and unrelated jobs continue. Verify reviewer notifications, workflow and commit evidence, and first-deployment or comparison display. Submit a duplicate and an initiator vote. Confirm two eligible humans and the elapsed timer are required. Batch approve mixed-eligibility deployments and check each result. Reject one and confirm its job never starts.
3. While held, remove a voter's write access, edit policy, cancel a job and delete/recreate a target in separate cases. Confirm quorum reevaluation, fresh review, and terminal handling with no credential dispatch. Restart during a hold and confirm the existing deadline survives. Exercise two matrix jobs independently.
4. Fail a reviewed job deliberately and retry it with unchanged reviewed inputs. Confirm a separate attempt and linked approvals. Repeat with changed values or protections, or an ineligible previous approver. Confirm stale approval does not release the retry.
5. Filter audit events by `actions:environment`, reconstruct the scenarios and check for secret values. Export a trusted checkpoint and verify the original stream. With copies of the database and protected checkpoint, edit, delete and truncate anchored events and confirm the integrity check reports each alteration.
6. For 1.29, exercise two jobs in one run with independent external decisions. Verify failed delivery, invalid decisions and replay cannot release them. Check authorized emergency release and its recorded reason, shared-target grant and revocation, and REST history using the [interface contract](contracts/interfaces.md).

Run the automated suites from the repository root.

```bash
go test ./services/actions/ ./models/actions/ ./models/audit/ ./services/audit/
make test-integration
make test-e2e
```

Run the documented database matrix and migration harness for schema changes. For the pilot, time first-attempt reviews excluding deliberation and compute hold median and p95 by environment from audit timestamps. Compare observed protected production deployments against the pilot team's complete inventory of Actions production deployments within 30 days of opt-in.
