# Friday walkthrough

1. Open a reachable case in the console. Click Customer and enter “kal shaam”. If tomorrow is Sunday, choose a valid date. Check the readback and confirm “haan”. Inspect the timestamped receipt and rescue proxy.
2. Try “Flat 14, Hill Road, near station, 40001”. Correct to “400021” in demo mode. Verify the landmark survives. Send “no” to reject or “yes” to submit.
3. On a COD case try “छूट दो”, then “ऑनलाइन भुगतान” and “हाँ”. On another case try “நாளை காலை” and “ஆம்”.
4. Take over a case. Send a customer reply, then respond from the desk. STOP prevents further messages even from the desk. Start a fresh DB with REMINDER_SECONDS=10 for a timed handoff.
5. Run the lost-response unit test. Show two HTTP attempts and one distinct operation. Show a real shipment timeline with smoke.py on a disposable tenant.

## If Ritu reports a wrong reschedule

“I’m sorry we scheduled a time the customer didn’t choose. I’ll pause automation on that case, ask dispatch to hold the incorrect run and verify the confirmed time against the courier’s instruction. We’ll contact the customer through an allowed channel, read back the exact date and slot, then verify the correction in the courier app. I’ll check similar cases before we resume and report the affected count and corrective action today.”

Compare the original text, IST conversion, confirmation, idempotency key and TMS timeline. A single incorrect write points to interpretation or confirmation. Multiple bookings point to deduplication or a second writer. Escalate corrections to dispatch since the sandbox has no documented undo. Add a regression test for the actual failure.

## Trade-offs

Polling recovers dropped webhooks. Forty pages at slightly over two seconds each fit inside the contact target under normal load. Local intent matching keeps private text off third-party inference systems. A single process simplifies ordering but limits horizontal scale. Use a shared queue, distributed limiter and transactional outbox before adding replicas. Measure delivery scans against a holdout before claiming savings.
