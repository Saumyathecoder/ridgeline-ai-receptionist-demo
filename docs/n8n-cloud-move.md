# Moving to the n8n Cloud trial (do this just before you send the email)

**Why:** on your laptop, the phone line only works while the laptop, Docker, n8n and ngrok are all
running. On n8n Cloud, it works 24/7, so anyone you send the number to can call it any time.

**The trial:** 14 days with Pro features (including **Variables**) and up to 1,000 executions.
That's plenty: one call uses about 3–5 executions. Start it **on the day you send the email**,
so the 14 days cover the time the client is deciding.

About an hour in total. You do everything again that you did on the laptop, except Docker and
ngrok.

---

## 1. Start the trial
1. Sign up at **https://n8n.io** (Get started / free trial) with your demo Gmail.
2. Choose a workspace name. Your n8n address becomes something like
   `https://YOURNAME.app.n8n.cloud`. Write it down.
3. In the **Cloud console**, set the **timezone** to **America/New_York**.

## 2. Settings → Variables (replaces the laptop's `.env` settings)
On the laptop, workflows read settings from `.env`. n8n Cloud can't do that, so the workflows read
n8n **Variables** first. In n8n: **Overview → Variables** (or **Settings → Variables**) → add
all 6. **All 6 are required on Cloud**, or the workflows stop with an error:

| Key | Value |
|---|---|
| `OWNER_EMAIL` | your demo Gmail |
| `GOOGLE_SHEET_ID` | same as in `.env` |
| `GOOGLE_CALENDAR_ID` | `primary` |
| `GEMINI_MODEL` | same as in `.env` |
| `CLIENT_BACKEND_WEBHOOK_URL` | `https://YOURNAME.app.n8n.cloud/webhook/demo/client-backend` |
| `JOBBER_GRAPHQL_VERSION` | `2025-04-16` |

## 3. Google and Jobber logins
1. **Google Cloud Console → Google Auth Platform → Clients →** your `n8n` client →
   **Authorized redirect URIs → Add URI:**
   `https://oauth.n8n.cloud/oauth2/callback` → **Save**. This is n8n Cloud's shared callback address;
   always check it matches the **OAuth Redirect URL** n8n shows in the credential form.
   (Keep the localhost one too.)
2. If Jobber is connected: in the Jobber developer app, set the Callback URL to the same
   `https://oauth.n8n.cloud/oauth2/callback`.
3. In n8n Cloud, create the credentials again with **the same names**: `Google Calendar account`,
   `Google Sheets account`, `Gmail account`, `Gemini API key` (and `Jobber account`). Same steps as
   on the laptop.

## 4. Import and publish
1. Import workflows **1 to 7** (you don't need workflow 0: the Sheet already exists).
2. Choose the credentials in every node with a ⚠️ warning. In workflow 2, switch on the Jobber nodes
   only if Jobber is connected.
3. **Publish** each workflow, and set **Settings → Error workflow** to "7 - Error alert" in
   workflows 1–6.

## 5. Point Vapi at the cloud
1. In your laptop's `.env`, change `NGROK_DOMAIN=` to `YOURNAME.app.n8n.cloud` (no `https://`).
2. Run:
   ```powershell
   python vapi/sync_assistant.py
   ```
   That updates the assistant's tool and report URLs to the cloud.

## 6. Test
- Edit `tests/send_test.py`: change `BASE = "http://localhost:5678"` to your cloud address, run
  `python tests/send_test.py availability`, then change it back.
- Do one short **Talk**-button call (a booking) and check the Calendar, the Sheet and your Gmail.
- Then you can stop the laptop's copy: `docker compose down` (your workflows stay saved).

**7-day Google logins:** the Google sign-in in test mode still expires every 7 days, on Cloud too.
Reconnect the 3 Google credentials in n8n Cloud the day you send the email, and again 6–7 days later.
