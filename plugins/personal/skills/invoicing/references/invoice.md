# Invoice with RUT deduction

Checked against Skatteverket's list in November 2026. Check again if a year has passed.

**Head**
- FAKTURA nr [next in series], invoice date, due date
- From: name, identity number (is the organisation number for a sole trader), address, "Godkänd för F-skatt"
- To: customer's name, identity number, address
- Where the work was done and which dates
- Only for corrections: "Ersätter faktura [nr], krediterad genom kreditfaktura [nr]"

**Rows**

| Row | Amount |
|---|---|
| Barnpassning i kundens hem, [dates], [hours] tim à [rate] kr | hours × rate |
| Material och övriga kostnader | 0 kr |
| Summa arbetskostnad | sum |
| Rutavdrag | −50 % |
| **Att betala** | sum − deduction |

**Text**
- Not VAT registered: "Säljaren är undantagen från momsplikt enligt 18 kap. mervärdesskattelagen."
- Payment: Swish to [number], reference "Faktura [nr]"
- "Rutavdraget förutsätter att Skatteverket godkänner utbetalningen. Annars betalar kunden mellanskillnaden."
- "Tack för förtroendet!"

**Look:** follow the latest invoice. Keep the wording simple: "Rutavdrag", not "Avgår rutavdrag (preliminär skattereduktion)".

**Credit invoice:** the same head, KREDITFAKTURA nr [next in series], "Kreditering av faktura [nr] ([date]), orsak: […]", the same rows in minus.

**Names of files:** `Faktura 012.pdf`, `Kreditfaktura 013.pdf`.
