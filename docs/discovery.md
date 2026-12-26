# Dellivery NDR pilot • decision note

## Problem and users

The client brief puts first-attempt failures at 18% of COD shipments. Ritu’s 40-person Gurugram desk works a spreadsheet, reaches about 35% by phone and often calls after the courier has started a return. At ₹150–200 in two-way freight per return, late contact hurts both brand margins and retention.

Customers need a quick way to correct delivery details in their own language. Fatima’s desk needs unresolved cases and a way to pause automation. Couriers need one authoritative instruction per confirmed change. Ritu and brand managers need delivered outcomes and a cost comparison. Karan owns a rate-limited, unreliable TMS.

## Five-day scope

Poll every page, deduplicate NDR IDs within a tenant and open a web conversation. Aim for first outreach within 30 minutes of the attempt. Distinguish message creation from customer receipt. Confirm explicit choices before changing a slot, updating an address, requesting prepaid or returning an order. Check serviceability, respect IST and exclude Sundays. The TMS owns payment links. Allow one reminder and hand off silence. Use voice as that single reminder only with documented consent. Treat STOP as immediate suppression even during human takeover.

Defer payment collection, refunds, discounts, free shipping, courier routing, cross-city edits, outbound WhatsApp templates and automated fraud adjudication. The web pilot assumes access through a private link. Verify link distribution, consent, language coverage and courier cutoffs with operations before rollout.

## Measurement plan

Randomize eligible shipments by customer within brand, reason and region against the existing call workflow. Track assignment through a fixed outcome window, including unreachable customers. Report sample sizes, uncertainty and pending outcomes separately.

|Four-week KPI|Definition and target|
|---|---|
|RTO|Final returns / mature eligible shipments, from 31% to below 24%. Confirm the historic denominator with Ritu before comparison.|
|Reattempt success|Delivered on next attempt / mature reattempts, above 70%.|
|Resolution|Median from NDR to accepted outcome under two hours. Monitor p90 and unresolved backlog.|
|Cost|Total channel, voice, inference and desk costs / incremental deliveries saved versus control. Review above ₹10.|

Week one checks contact within 30 minutes, customer response versus 35% call reach, confirmed-write latency, language errors, invalid PIN recovery, human queue age and repeat bookings. Join final scan data before estimating avoided freight. Dashboard rescue is an early proxy.

## Risks and controls

A lost response can duplicate a job. Persist the intended payload and reuse its key. Escalate ambiguous failures. A refusal may be a family member’s order, so confirm before RTO. Stop rollout on any duplicate booking, contact after STOP or PII disclosure. Review a daily sample with Fatima across languages. Restrict transcript access and agree retention and deletion with legal.
