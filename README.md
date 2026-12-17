# Ridgeline AI Receptionist — demo

An **AI phone receptionist + automation backend** for a home-services company (plumbing / HVAC),
built with **Vapi** (voice AI) and **n8n** (workflows), logging to **Google Calendar, Sheets and
Gmail**.

> ⚠️ **Ridgeline Plumbing & Air is a fictional company.** This repository is a demo build made
> to show the work. No real business, customer or phone number is involved.

---

## What it does

When someone calls the Ridgeline number, "Riley" (the AI receptionist):

1. **Answers 24/7 in English or Spanish**, switching to Spanish when the caller speaks it.
2. **Collects the job details**: name, callback number, service address, the problem, and how urgent it is.
3. **Answers questions from the company's own info** (hours, services, service area) and **never
   quotes prices**: *"A technician gives an exact quote on site."*
4. **Handles emergencies** (burst pipe, flooding, gas smell, no heat in freezing weather, and so on).
   It gives safety advice, alerts the on-call technician by **URGENT email**, and promises a call-back within 10 minutes.
5. **Books appointments**. It checks **Google Calendar** for open 2-hour windows, offers 2–3 of them,
   books the one the caller picks and reads back a confirmation number.
6. **Runs these steps after every call**:
   - **Gemini** writes a summary and scores the call: real job? booked? if not, why?
   - The call is logged as a row in a **Google Sheet** and **emailed to the owner**.
   - The record is **POSTed to the client's backend webhook**.
7. **Missed-call text-back**. If the caller hangs up before booking, a follow-up text is
   prepared, in their language.
8. **New web lead → AI call-back within 60 seconds**, only if the lead ticked the consent box.

## Architecture

```mermaid
flowchart LR
    caller([Caller]) -- phone / browser --> vapi[Vapi assistant<br/>Riley<br/>Deepgram + Gemini + Azure voice]
    vapi -- check_availability --> wf1[n8n 1<br/>Check availability]
    vapi -- book_appointment --> wf2[n8n 2<br/>Book appointment]
    vapi -- flag_emergency --> wf3[n8n 3<br/>Flag emergency]
    vapi -- end-of-call report --> wf4[n8n 4<br/>After the call]
    wf1 <--> gcal[(Google Calendar)]
    wf2 --> gcal
    wf2 --> jobber[(Jobber<br/>client + request)]
    wf3 --> gmail[Gmail<br/>URGENT alert]
    wf4 --> gemini[Gemini<br/>summary + score]
    wf4 --> sheet[(Google Sheet<br/>Calls / SMS Outbox / Leads)]
    wf4 --> gmail2[Gmail<br/>owner summary]
    wf4 --> backend[Client backend webhook<br/>n8n 6 = stand-in]
    wf4 -. dry run .-> sms[Twilio SMS<br/>text-back]
    web([Website form]) --> wf5[n8n 5<br/>Web lead call-back]
    wf5 --> sheet
    wf5 -. dry run .-> out[Vapi outbound call]
```

n8n runs locally in Docker. **ngrok** gives it a public https address so Vapi can reach the webhooks.

## Live vs. dry run (honest status)

| Feature | Status in this demo | Why / what production needs |
|---|---|---|
| Inbound AI calls (EN/ES) | ✅ Live | Free Vapi US number |
| Answers from company info, no prices | ✅ Live | — |
| Booking into Google Calendar | ✅ Live | In production: Jobber / Housecall Pro / ServiceTitan instead of (or as well as) Google Calendar |
| Emergency alert to owner | ✅ Live (email) | Production adds a **live transfer** to the on-call phone (Vapi `transferCall`), with this alert as the fallback |
| AI call summary + scoring | ✅ Live | Gemini free tier |
| Call log in Google Sheet | ✅ Live | — |
| Owner summary email | ✅ Live | Production can also text the owner |
| POST to client backend webhook | ✅ Live (to a stand-in) | Set `CLIENT_BACKEND_WEBHOOK_URL` to the real endpoint |
| Missed-call **text-back SMS** | 🟡 Dry run, logged to *SMS Outbox* | US business texting needs a **paid, A2P 10DLC-registered Twilio** account. The Twilio node is built but disabled. |
| **Outbound** AI call-back for web leads | 🟡 Dry run, logged to *Leads* | Free Vapi numbers are inbound-only. Needs a paid number. The Vapi call node is built but disabled. |
| Jobber: client, property, request + visit | ✅ Live | Jobber GraphQL API, free developer test account. Setup: `docs/jobber-setup.md` |

## How it maps to STL Sites "Package A: Front Desk"

| Package A item | Where it is |
|---|---|
| AI receptionist 24/7, English + Spanish; takes name, address, problem, urgency; answers from client info; never invents prices | `vapi/system-prompt.md`, `vapi/assistant.json`, `business/ridgeline-info.md` |
| Emergency routing + live transfer to on-call, with a fallback | Workflow 3 (fallback is live; the transfer needs a paid number) |
| Books into Jobber / Housecall Pro / ServiceTitan | Workflow 2: Google Calendar + Jobber (client, property, request with the visit) |
| Missed-call text-back within a minute | Workflow 4 → *SMS Outbox* (dry run) |
| AI call-back of new web leads within 60 s, consent only | Workflow 5 (dry run) |
| Call summary to owner by text + email, logged to software or Sheet, sent to webhook | Workflow 4 |

## Tech stack
- **Vapi**: phone number, speech-to-text (Deepgram Nova-3, multilingual), LLM (Google Gemini), voice (Azure multilingual)
- **n8n** (self-hosted, Docker): 7 workflows (6 + an error alert)
- **Google Calendar, Sheets, Gmail APIs** through n8n's Google OAuth credentials
- **Gemini API** (free tier): post-call summary and scoring
- **ngrok**: public URL for the local n8n
- **Python** (standard library only): `vapi/sync_assistant.py` creates or updates the assistant through the Vapi API

## Project layout
```
business/ridgeline-info.md     the only facts the receptionist may use
vapi/system-prompt.md          how Riley behaves
vapi/assistant.json            assistant template (voice, transcriber, tools, server URL)
vapi/sync_assistant.py         creates/updates the assistant in Vapi from the files above
n8n/workflows/*.json           the n8n workflows: 0 = one-time Sheet setup, 1-6 = the demo, 7 = error alert
sheets/*.csv                   header rows for the Google Sheet tabs
tests/                         sample Vapi requests and a script to test the workflows without calling
docs/test-calls.md             3 scripted test calls
docs/n8n-cloud-move.md         moving to the n8n Cloud trial
docs/jobber-setup.md           connect the Jobber test account
docker-compose.yml             n8n + ngrok
SETUP.md                       step-by-step setup
```

## Setup
See **[SETUP.md](SETUP.md)**. Everything runs on free tiers; no card is needed.
