# Contract: Export files

UTF-8 CSV, comma-separated, one file per currency. Name: `{kind}-{scope}-{YYYY-MM}-{currency}.csv`, with the scope sanitized.

- Text cells are neutralized so spreadsheets do not evaluate them. Numbers use `.` and no thousands separator.
- Hours are `minutes ÷ 60` with up to 4 decimals.
- Amounts are rounded per line, half-up, to the currency's minor unit. Totals add the lines.

## Billing, plain

`Date, Person, Work item, Title, Description, Hours, Bill rate, Currency, Amount, Self-approved`

One row per approved billable entry, ordered by date, person, work item.

## Billing, Xero

`*ContactName, *InvoiceNumber, *InvoiceDate, *DueDate, *Description, *Quantity, *UnitAmount, *AccountCode, *TaxType, Currency`

- `ContactName`: client name, or project name if there is none.
- `InvoiceNumber`: `PLANE-{YYYYMM}-{first 8 characters of the export ID}`.
- `InvoiceDate`: last day of the month. `DueDate`: the same date; edited in Xero.
- `Description`: date, person, identifier, title and description.
- `AccountCode` and `TaxType` are blank, because Plane does not hold them.
- Xero computes `Quantity × UnitAmount`, so its line totals may differ by one minor unit from the plain file.

Check a generated file against Xero's current import template before release.

## Payout

`Person, Email, Hours, Cost rate, Currency, Amount, Self-approved hours`

One row per hourly contractor and cost rate; a rate change within the month produces two rows. Amounts are the sum of rounded entry amounts.

## Summary shown with every export

Time left out as unapproved, time left out as already sent, and entries without a rate.
