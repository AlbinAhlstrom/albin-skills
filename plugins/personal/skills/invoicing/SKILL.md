---
name: invoicing
description: "Swedish invoices with RUT deduction for childcare by a sole trader (enskild firma): new invoices, credit invoices, payout from Skatteverket, VAT limit. Use for \"faktura\", \"kreditfaktura\", \"rutavdrag\", \"rut\", \"Skatteverket\" or \"F-skatt\"."
---

# Invoices with RUT deduction

Childcare in the customer's home, sole trader with F-tax. Names, identity numbers, addresses, the Swish number and the last invoice number come from memory, from him or from the latest invoice, never from this repo. You are not a tax adviser: check amounts, limits and dates on skatteverket.se before stating them, and give the link.

## Each month

1. Ask for hours, dates and the last invoice number. Take the design from the latest invoice he has.
2. Make the invoice, see `references/invoice.md`. Next number in the series, never one that has been used.
3. Compute the sums in code. The customer pays the total minus the deduction.
4. When the customer has paid, the business requests the rest from Skatteverket (Mina sidor, BankID). **Last day is 31 January of the year after the customer paid.** Remind him.

## Corrections

An invoice that has been sent is never edited. Credit it with a new number and the same rows in minus, refund what was overpaid, then send a new invoice that says which one it replaces. RUT is only for hours that can be shown.

## Keep an eye on

- **VAT:** not registered while the year's turnover is at most 120,000 SEK (the 2026 limit). Childcare at home is otherwise subject to VAT. Add up the year when you make an invoice, and warn him from about 100,000.
- The deduction is 50 % of the labour cost, up to the customer's own yearly ceiling. If Skatteverket refuses, the customer pays the difference; the invoice says so.
