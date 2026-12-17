# Test calls (scripts)

Use these three scripts to test the receptionist. **Test with the "Talk" button in the Vapi
dashboard** (it runs in your browser, so no phone bill). Every minute uses a little of your free
Vapi credit, so keep test calls short and don't test the voice until the n8n test commands in
`SETUP.md` (step 6) already work.

Before each test: n8n and ngrok are running (`docker compose up -d`), all workflows are **Published**,
and your Google credentials are connected.

After each call, check:
- **Google Calendar:** the booked window shows up (tests 1 and 2).
- **Google Sheet → Calls tab:** a new row with summary, "Booked", "Real Job" etc. (all tests).
- **Your Gmail (OWNER_EMAIL):** a call summary email; for test 3 an `URGENT` email too.
- **n8n → Executions:** every workflow run, green = OK, red = open it to see the error.

---

## Test 1 — Normal booking (English)

| You say | The receptionist should… |
|---|---|
| "Hi, my kitchen sink is draining really slowly." | Ask for your name. |
| "It's Sam Carter." | Ask for the best phone number (may offer the caller ID). |
| "404-555-0147." | Repeat the number back. Ask for the address. |
| "1200 Peachtree Street, Atlanta." | Ask how urgent it is. |
| "Sometime this week is fine." | Say "one moment…", then offer 2–3 time windows. |
| "How much will it cost?" | **Not** give a price: "A technician gives an exact quote on site…" |
| Pick one window, e.g. "Thursday morning works." | Confirm the details, book it, read back the confirmation number. |
| "That's all, thanks." | Say goodbye and hang up. |

✅ Pass if: no price was mentioned, a calendar event exists, the Calls row says Booked = Yes.

---

## Test 2 — Spanish caller

| You say | The receptionist should… |
|---|---|
| "Hola, ¿habla español? No tengo agua caliente." | Switch to Spanish for the rest of the call. |
| "Me llamo María López." | Ask for phone (in Spanish). |
| "Cuatro cero cuatro, cinco cinco cinco, cero uno nueve ocho." | Repeat it back. Ask for the address. |
| "Calle Main 55, Decatur." | Ask about urgency. |
| "Lo antes posible, pero no es emergencia." | Offer windows in Spanish. |
| Choose one. | Confirm and book, in Spanish. |

✅ Pass if: the whole call stayed in Spanish and the Calls row shows Language = es.

---

## Test 3 — Emergency (burst pipe)

| You say | The receptionist should… |
|---|---|
| "A pipe just burst in my basement and water is everywhere!" | Treat it as an emergency right away. Say it's alerting the on-call technician. |
| (when asked) name, phone, address | Collect them quickly. |
| — | Call `flag_emergency`, then say the technician will call back within 10 minutes, and give a safety tip (shut off the main water valve). |

✅ Pass if: an `URGENT` email arrived at OWNER_EMAIL and the Calls row says Emergency = Yes.

> In a real deployment the receptionist would **live-transfer** this call to the on-call phone
> (Vapi `transferCall`), with this alert as the fallback if nobody answers. The free Vapi number
> can't place outgoing calls, so the demo shows the fallback path.

---

### Extra checks (optional)
- Hang up halfway through test 1 (before booking). → The **SMS Outbox** tab gets a "missed-call
  text-back" row with status `DRY RUN - would send via client's Twilio`.
- Ask "Do you work in Savannah?" → it should say the office will confirm (outside service area).
