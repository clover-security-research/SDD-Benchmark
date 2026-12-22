# Contract: File formats (CSV import & exports)

All files are UTF-8 with a BOM on export (for Excel), comma-separated, RFC 4180 quoting, and `\r\n` line endings.

**Formula neutralisation (FR-055)**: every exported string cell goes through `plane.utils.csv_utils.sanitize_csv_value`. A cell starting with `=`, `+`, `-`, `@`, tab, CR or LF gets a leading `'`. Numeric columns (hours, rates, amounts) are written as plain decimal strings produced by the server, never as user text. Negative numbers cannot occur.

## 1. Week import (FR-023) — `POST timesheets/{week_start}/import/`

| Column | Required | Format |
|--------|----------|--------|
| `work_item` | yes | link, `PROJ-123` or UUID; resolved like *Add row* (visibility → `work_item_not_found`) |
| `date` | yes | `YYYY-MM-DD`, inside the target week |
| `hours` | yes | duration grammar (research R4): `1.5`, `1h 30m`, `90m` |
| `description` | no | ≤ 2,000 chars |
| `billable` | no | `true/false/yes/no/1/0`; default from the project |

- Header row is required; column names are case-insensitive and unknown columns are ignored.
- File limits: ≤ 1 MB and ≤ 1,000 lines.
- Lines create entries with `source = "timesheet"`. Each valid line **adds** minutes to the cell's timesheet entry (create or update). It does not replace it.
- Invalid lines are skipped and reported with their line number and `error_code`. Valid lines are committed.

## 2. Billing export — plain CSV (`kind=billing, format=csv`)

Header:

```text
Date,Person,Email,Project,Client,Work item,Title,Description,Hours,Bill rate,Currency,Amount
```

- One line per approved, billable entry in the month and scope, ordered by date, person and work item.
- `Hours` = minutes / 60 with 2 dp.
- `Amount` = round_half_up(minutes/60 × rate, 2).
- Totals: one footer line per currency, `TOTAL,,,,,,,,<hours>,,<currency>,<amount>`.
- Missing-rate section (edge case): after a blank line, the line `MISSING RATE`, then the same columns with empty `Bill rate`/`Amount`. These entries are never written as 0.

## 3. Billing export — Xero-ready CSV (`kind=billing, format=xero_csv`)

Header (Xero sales invoice import):

```text
*ContactName,EmailAddress,*InvoiceNumber,*InvoiceDate,*DueDate,*Description,*Quantity,*UnitAmount,*AccountCode,*TaxType,Currency
```

- `ContactName` = the client name, or the project name when scoped to a project.
- `InvoiceNumber`, `AccountCode` and `TaxType` are left empty for the finance team to fill in.
- `InvoiceDate` = the last day of the month; `DueDate` = the same date.
- One line per entry: `Description` = `"{IDENT}-{seq} {title} — {person} — {YYYY-MM-DD}: {description}"`, `Quantity` = hours (2 dp), `UnitAmount` = the bill rate.
- When there is more than one currency, the file has one block per currency, each starting with a `# Currency: XXX` line. Xero imports one currency per file, so the UI tells the user to split the file. Missing-rate entries are excluded and listed in the export record's `error` field.

## 4. Payout export (`kind=payout`)

- One file with a section per currency (spec assumption). Each section is the line `Currency: XXX`, then the header `Person,Email,Approved hours,Cost rate(s),Amount`, then one line per contractor and rate period, then a `TOTAL` line, then a blank line.
- A contractor is a member with a cost rate effective at any date in the month. When a rate changes mid-month, the contractor gets one line per rate period (for example `Ana,…,40.00,50.00,2000.00` and `Ana,…,20.00,55.00,1100.00`).
- Only approved entries are counted, billable or not.
- Approved hours of members with no cost rate are not exported (they are employees).

## 5. Calendar ICS input

- Content types accepted: `text/calendar`, `application/ics` and `text/plain` when the body starts with `BEGIN:VCALENDAR`. Anything else gets the status `not_a_calendar`.
- Size cap: 5 MB.
- Parsing rules are described in research R13.
