# STE and Economist modes of a review

Step 3 of `SKILL.md` applies these instructions in the per-section pass when the user passed `--ste` or `--economist`.

## STE mode

In STE mode, when the STE rewrite of a sentence would lose meaning, precision, or force (`T.keep-original`), do not record a violation of the STE rule for it. List it under **Items requiring author judgment** instead, with the STE rule and a short reason, so `/ai-slop:apply-review-report` leaves it alone. No suggested change may change a quotation or a literal string (`T.quotations`, `T.literals`).

## Economist mode

In Economist mode, assess structure and reader needs before local wording. Record a violation of an Economist rule only for a demonstrated problem, citing its rule ID with `E.`. Combine overlapping violations at one location rather than reporting the same edit under multiple rule sets. When a proposed edit requires an essential fact or interpretation absent from the source, put a focused question under **Keep the best version of the author's argument** (`E.keep-original`). An unknown actor is not itself a violation when the passive suits the passage. Preserve exact figures and required statistical reporting. Economist mode alone does not add sentence-length limits, number quotas, or STE metrics.
