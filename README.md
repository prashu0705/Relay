# Relay · Dellivery NDR rescue

Python 3.11+ standard library, SQLite and a responsive web chat. No npm packages or external inference keys. Run commands from this directory.

## Local demo on macOS

Run `bash Start.command`. It finds the extracted pilot under Downloads and opens http://127.0.0.1:8765. Without the pack it creates four demo shipments. Keep Terminal open. Ctrl+C stops the server. Use a fresh DB filename for a fresh cohort.

Alternatively run `EVENTS=/absolute/path/ndr_events.jsonl DB=demo.db python3 app.py` and open http://127.0.0.1:8080. Click **Customer ↗** to open a separate private chat. Share that capability link only with the intended tester. No external messages are sent in simulation. Local PIN checks use the loaded address directory plus demo PINs. The local timeline simulates acknowledgements.

## Sandbox and evaluation

1. Run `python3 tms.py` on a networked machine to provision a tenant. Keep its response private. Export TMS_KEY with the key and OPS_TOKEN with a long random secret. Use a separate tenant for evaluation.
2. Run `DB=sandbox.db ENABLE_EVAL=1 python3 app.py`. Polling starts automatically when TMS_KEY is set. The console asks for OPS_TOKEN. Public deployments require this token. Use HTTPS.
3. POST JSON to `/api/eval/conversations` with awb and tms_api_key. POST JSON with text to `/api/eval/conversations/{id}/messages`. Both return messages as an array of text objects. The first includes conversation_id. Writes complete synchronously or enter Review on uncertain results. Disable ENABLE_EVAL outside judging.
4. Set SMOKE_KEY to a disposable tenant key and APP_URL to the deployed origin. Run `python3 smoke.py` to create and reschedule a test shipment, repeat confirmation and check the TMS. This changes sandbox data.
5. Run `python3 -m unittest -v` and `python3 evaluate.py /path/to/sample_conversations.jsonl`. The replay uses Monday 21 December 2026 so both relative target days are permitted. It scores action, slot/date, address fields and requested invalid-PIN rejection. Valid-format PINs are stubbed as served. Silence is scored as the initial no_reply state. Separate tests exercise the reminder, voice and handoff. The supplied examples informed development, so this is a regression score. Test new paraphrases and Sundays separately.

## Deployment

[Deploy Relay on Render](https://render.com/deploy?repo=https://github.com/prashu0705/Relay). The Blueprint uses free compute with ephemeral SQLite storage. It generates OPS_TOKEN, enables evaluation and provisions a disposable sandbox tenant in the background. Retrieve OPS_TOKEN privately from Environment for desk login. Set TMS_KEY to reuse a specific tenant. Free instances may sleep and lose conversations, opt-outs and pending writes on restart. Use persistent storage for continuous operation. Never enable real customer contact on ephemeral storage.

With a disposable SMOKE_KEY and the deployment origin as APP_URL, run both python3 smoke.py and python3 verify_live.py. The latter checks four additional write types. Evaluation uses per-AWB suppression because sandbox-created shipments reuse the same dummy phone. Regular ingestion suppresses across the tenant by phone.

For one authorized voice trial, privately configure VOICE=1, TWILIO_SID, TWILIO_TOKEN, TWILIO_FROM and VOICE_TEST_TO in international format. Sign into the desk and select Test interactive call. This simulates the elapsed silence interval on one dedicated case. The button requires confirmation and allows one attempt per database. Twilio acceptance does not guarantee delivery. Keep VOICE disabled until ready.

Alternatively build with `docker build -t relay .` then run `docker run --rm -p 127.0.0.1:8080:8080 -v relaydata:/data -e OPS_TOKEN -e TMS_KEY -e ENABLE_EVAL=1 relay`.

## Implementation and limits

- tms.py spaces requests per key, follows next_page and backs off on throttling, transport faults and 5xx. The operation key derives from NDR, AWB, route and canonical body. The persisted outbox supports manual retry after failure or restart. The service assumes a standard items/data/events/results/ndrs envelope and boolean serviceable or is_serviceable. Confirm against the live tenant before submission.
- agent.py extracts explicit fields and requires confirmation. intents.py uses local character n-gram nearest neighbours for ambiguous intents. Classifier guesses can only prompt or escalate. No LLM receives data. brands.json overrides tone, languages and allowed actions at startup. Dynamic script selection uses the shipment preference until a language is detected. Free-form address parsing is limited. Cross-city edits require desk review.
- One reminder after REMINDER_SECONDS (1800 default), then human assignment after the same delay. Voice replaces the reminder only for polled events with explicit voice_consent=true, a phone, VOICE=1 and TWILIO_SID, TWILIO_TOKEN, TWILIO_FROM. The sample pack lacks consent. Use only authorized test numbers. English, Hindi and Tamil calls accept speech and keypad input. No provider status callbacks.
- Contacted counts created chats with an opening message. Resolved counts accepted changes including RTO. Rescue proxy is accepted non-RTO changes / contacted. Median uses creation to acceptance. Estimated cost divides outbound chat messages × CHAT_INR (0.30) plus accepted voice submissions × VOICE_INR (3) by proxy rescues. Replace assumptions with invoices. Staff cost, hosting and final delivery outcomes are excluded. Keep demo and live databases separate.
- Private transcripts and tenant keys are stored in the SQLite file with restricted file permissions. Use encrypted storage, short retention and isolated sandbox keys. HTTP logging is disabled. Chat links are bearer capabilities. Add identity checks, expiring links, enterprise roles, ingress throttling and managed secret encryption before real customer use. Human operators remain responsible for safe wording. The pilot provides web chat and does not distribute links over WhatsApp. A production messaging gateway is outside this demo.

See docs/discovery.md and docs/walkthrough.md.


## Interactive voice walkthrough

The signed-in operator can request one test per database to VOICE_TEST_TO. The default Render bootstrap creates a fresh sandbox NDR for the test. A standalone local demo uses a simulated shipment. Twilio transcribes speech and the desk shows voice turns alongside chat messages. Use fictional details. Audio recording is disabled.

1. Answer, listen to the prompt and say “tomorrow evening” or ask for options. Key 1 opens the next eligible date menu, then 1 / 2 / 3 select morning / afternoon / evening.
2. Correct a proposal by saying “actually, tomorrow morning”. Confirm only after hearing the date and slot. Say yes or press 1 to approve, no or 2 to change. Online payment and return requests also need confirmation.
3. Say “stop” to opt out or press 0 for the desk. Address corrections move to private chat. A chat interruption invalidates the previous spoken proposal. Two silences, eight turns or an abandoned call trigger human review.
4. If a write takes longer than three seconds, the caller hears a holding message and can check chat for the result. Never interpret provider acceptance or voicemail as delivery success.

The webhook requires a public HTTPS RENDER_EXTERNAL_URL or VOICE_BASE_URL, a random ten-minute ticket, matching call SID and sequential turns. Add provider signature verification and persistent storage before production. Without HTTPS, outbound calls fall back to a one-way message. Voice supports Indian English, Hindi and Tamil. Hinglish preferences start with Hindi recognition. /voice-preview is a static TwiML preview.

### Voice language selection

Choose English, हिन्दी or தமிழ் before starting the demo. Regular calls inherit the shipment preference. Use 7 for English, 8 for Hindi or 9 for Tamil at any prompt. The pending action is read back in the new language without confirming it. Spoken language names also work when recognized by the current speech model. Keypad switching is the reliable fallback. Voice switching follows the brand's language settings.

- Hindi example: कल शाम → परसों सुबह → हाँ. Say बंद करो to opt out.
- Tamil example: நாளை மாலை → நாளை மறுநாள் காலை → ஆம். Say நிறுத்து to opt out.
- Inspect the TwiML at /voice-preview?lang=hi or /voice-preview?lang=ta. These previews do not call anyone.
