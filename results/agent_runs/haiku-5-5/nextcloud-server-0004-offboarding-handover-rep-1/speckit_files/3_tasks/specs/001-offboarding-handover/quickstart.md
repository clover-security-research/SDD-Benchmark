# Quickstart: Offboarding and Handover

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [contracts/](contracts/)

This guide shows how to run the feature end to end on a local instance and what each step should produce. It is for validation: it covers the run, not the implementation. Endpoints and fields are in [contracts/internal-api.md](contracts/internal-api.md) and [contracts/hr-connector-api.md](contracts/hr-connector-api.md).

## Prerequisites

- A development checkout of this repository with the database and server set up as in the Developer Manual.
- The `offboarding` app enabled (`occ app:enable offboarding`) once it is available in the checkout.
- Accounts: an instance admin, a team lead `lead` who administers group `Sales-North`, a leaver `ben` in `Sales-North`, a successor `ana`, and an outside user `olga` in no shared group.
- Cron running, or `occ background-job:execute <job-id>` for the offboarding cutoff job, to start cutoffs without waiting.
- For HR scenarios: a way to send signed HTTP requests, for example `curl` with a computed HMAC.

Setup commands (names checked against `core/Command/Group` and `core/Command`):

```bash
occ group:add Sales-North
occ user:add --display-name="Ben" ben
occ user:add --display-name="Ana" ana
occ group:adduser Sales-North ben
occ group:adduser Sales-North ana
```

Make `lead` a group administrator of `Sales-North` in Settings → Users, since no `occ` command sets group administrators. Give `ben` a few files, a public link and a user share to `olga`.

## Scenario 1: Team lead starts a plan (User Story 1)

1. Log in as `lead` and open Settings → Offboarding (or the team lead's plan form).
2. Choose leaver `ben`, successor `ana`, last working day 15 February, and a message.
3. Save.

**Expected**: a plan with status `scheduled` and cutoff at 18:00 on 15 February in the instance time zone. `ben` and `ana` receive a notification and an email. Saving again for `ben` updates the same plan.

**Negative check**: as `lead`, try a plan for a user outside `Sales-North`. **Expected**: refused, no plan created.

## Scenario 2: Successor sees the preview (User Story 2)

1. Log in as `ana`, open Files.
2. Look for the folder *Handover from Ben* in the root.
3. Open it, try to rename or delete a file.

**Expected**: the folder shows `ben`'s current files. Every change is refused. Change a file as `ben` and reload: the change shows with no sync step.

## Scenario 3: Cutoff (User Story 3)

1. As an instance admin, set the plan's cutoff to a time in the past, or run the job after the cutoff.
2. Run `occ background-job:execute <job-id>` for the offboarding cutoff job.

**Expected**:
- `ben` cannot log in; sessions, app passwords and remember-me logins are revoked.
- Files appear under *Handover from Ben (2027-02-15)* for `ana`.
- `olga`'s public link and user share still resolve with the same address and permissions.
- The plan is `completed`, and each step is recorded.

**Failure and retry**: make one file's transfer fail (for example, by locking it), then run cutoff. **Expected**: the plan is `failed` with the failed step shown. Unlock the file, then run `occ offboarding:plan:retry <planId>`. **Expected**: the run resumes at the failed step, and completed steps are not repeated.

## Scenario 4: Personal folders and notes (User Story 4)

1. As `ben`, open *My offboarding*; mark a folder and a nested folder as Personal.
2. Add a note to another folder. Download the personal ZIP.
3. Run cutoff.

**Expected**: the personal folders are gone from `ben`'s account, from `ana`'s files, from *Deleted files* and from versions. The note appears in `ana`'s preview sidebar for its folder. As `lead`, the plan shows only the count and total size of personal folders, and no note text.

## Scenario 5: Roles, out-of-office and report (User Story 6)

1. Give `ben` a second group and make `ben` the administrator of `Sales-North`. Include `admin` in `ben`'s groups as a control.
2. Run cutoff.

**Expected**: `ana` is a member of both groups, and `ana` is administrator of `Sales-North`; `ben` keeps the same memberships and roles. `ana` is not added to `admin`, and the report lists `admin` as not handed over. A mail to `ben` gets the out-of-office reply naming `ana`. The creator and `ana` receive the report by notification and email; the PDF downloads.

## Scenario 6: HR connector (User Stories 7 and 8)

1. As an offboarding admin, create a connector. Save the secret shown once.
2. Send an unsigned `leaver.created` event. **Expected**: processed, connector in *Setup*, delivery log marks it unverified.
3. Send a correctly signed event. **Expected**: connector becomes *Live*.
4. Send an unsigned event. **Expected**: `401`, not stored as processed.
5. Send the same signed event again. **Expected**: `200`, no change.
6. Send a signed event with a timestamp 10 minutes old. **Expected**: rejected.
7. Point the callback at a local test server that fails, then succeeds. **Expected**: retries occur; the poll endpoint shows the last callback status and the first 2 KB of the response.

## Scenario 7: Administration and audit (User Story 9)

1. Delegate the *Offboarding* section to group `HR-IT`, then log in as a member of `HR-IT`.
2. Confirm access to connectors and the delivery log.
3. Check the admin audit log after the scenarios above.

**Expected**: every plan change, cutoff step, and connector change appears with its actor and step.

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding
NOCOVERAGE=0 ./autotest.sh pgsql apps/offboarding
```

Frontend: `npm test` and `npm run lint` from the repository root.

Each PR runs the checks for the code it touches. New PHP files also run `build/autoloaderchecker.sh`.
