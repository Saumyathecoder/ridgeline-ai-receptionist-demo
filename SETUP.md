# Setup: step by step (all free)

Commands are shown for **Windows (PowerShell)**. On a **Mac**, use the Terminal app: the commands
are the same, except type `python3` instead of `python`.

Plan on about 1.5–2 hours the first time. Do the steps in order. If something fails, read
**Troubleshooting** at the bottom.

**Golden rule:** your keys go **only** into the `.env` file in this folder. Never paste them into
chat, screenshots or GitHub. `.env` is already listed in `.gitignore`, so git won't upload it.

---

## 0. What you need
- **Docker Desktop** (https://www.docker.com/products/docker-desktop/). Open it and wait until it says *Engine running*.
- **Python 3.10 or newer** (https://www.python.org/downloads/; on Windows tick "Add python.exe to PATH").
- A **Gmail address** for the demo. A new, separate one is best.
- These free accounts (no card needed):
  - **Vapi**: https://dashboard.vapi.ai
  - **ngrok**: https://dashboard.ngrok.com/signup
  - **Google AI Studio**, for the Gemini key: https://aistudio.google.com
  - **Google Cloud Console**, for the Calendar, Sheets and Gmail login: https://console.cloud.google.com
  - **GitHub**: https://github.com (later, to publish the project)

## 1. Fill in `.env`
Make your own copy of the example file (it is never uploaded to GitHub):

```powershell
copy .env.example .env
```
(Mac: `cp .env.example .env`)

Open `.env` in this folder with Notepad or VS Code and fill in:

| Key | Where to get it |
|---|---|
| `VAPI_PRIVATE_KEY`, `VAPI_PUBLIC_KEY` | Vapi dashboard → your org menu → **API Keys** |
| `GEMINI_API_KEY` | AI Studio → **Get API key** → Create API key |
| `NGROK_AUTHTOKEN` | ngrok dashboard → **Your Authtoken** |
| `NGROK_DOMAIN` | ngrok dashboard → **Domains** → your free static domain, e.g. `abc-def-123.ngrok-free.app` (no `https://`) |
| `OWNER_EMAIL` | the demo Gmail address. "Owner" alerts are sent here. |
| `GOOGLE_SHEET_ID` | filled in at step 4 |
| `GOOGLE_CALENDAR_ID` | leave as `primary` |
| `GEMINI_MODEL` | leave as is |
| `JOBBER_*` | leave empty for now (Day 2) |

Save the file.

## 2. Start n8n + ngrok
Open **PowerShell** in this folder (in File Explorer, click the address bar, type `powershell`, press Enter).
On a Mac: open Terminal, type `cd ` (with a space), drag this folder onto the window, press Enter.

```powershell
docker compose up -d
```

- Wait about 30 seconds, then open **http://localhost:5678**. n8n asks you to create an owner
  account (local to your PC). Use any email and a password you'll remember.
- Check the public address: open `https://YOUR_NGROK_DOMAIN/healthz` in the browser. It should
  show `{"status":"ok"}`. (ngrok may first show a "Visit site" page; click it.)

**Fallback, n8n only (no public address, for local testing):**
```powershell
docker run -it --rm --name n8n -p 5678:5678 -e GENERIC_TIMEZONE=America/New_York -e N8N_BLOCK_ENV_ACCESS_IN_NODE=false -v n8n_data:/home/node/.n8n docker.n8n.io/n8nio/n8n
```

## 3. Google login for n8n (Calendar, Sheets, Gmail)
This is the fiddliest step. Go slowly.

1. Go to https://console.cloud.google.com, sign in with the **demo Gmail**, and create a project
   called `ridgeline-demo`. No billing account is needed.
2. **APIs & Services → Library**: enable **Google Calendar API**, **Google Sheets API** and **Gmail API**.
3. **APIs & Services → OAuth consent screen** (also called "Google Auth Platform"):
   - User type **External**. App name `Ridgeline demo`. Support email = your demo Gmail.
   - **Audience / Test users**: add your demo Gmail as a test user.
4. **Clients → Create client → Web application**:
   - **Authorized redirect URI**: copy it from n8n. In n8n, go to **Credentials → Add credential →
     "Google Calendar OAuth2 API"** and the window shows the *OAuth Redirect URL*. It is normally
     `http://localhost:5678/rest/oauth2-credential/callback`. Paste exactly what n8n shows.
   - Create, then copy the **Client ID** and **Client Secret**.
5. In n8n, create these credentials. **Use exactly these names**; the workflows look for them:

| n8n credential type | Name it exactly |
|---|---|
| Google Calendar OAuth2 API | `Google Calendar account` |
| Google Sheets OAuth2 API | `Google Sheets account` |
| Gmail OAuth2 API | `Gmail account` |
| Header Auth: Name `x-goog-api-key`, Value = your Gemini key | `Gemini API key` |

   For the three Google ones, paste the same Client ID and Client Secret, click **Sign in with
   Google**, choose the demo Gmail, and allow everything. You'll see "Google hasn't verified this
   app": click **Continue**. That's normal for your own test app.

> ⏰ **Google test-mode logins expire after 7 days.** Before any demo, or before sending the
> number to a client, open each Google credential in n8n and click **Reconnect**.

## 4. Create the Google Sheet (one click)
1. In n8n: **Workflows → Create workflow → ⋯ (top right) → Import from File…** → pick
   `n8n/workflows/0-setup-create-sheet.json`.
2. Open the node **Google Sheets: create the sheet** and choose the credential
   `Google Sheets account`.
3. Click **Execute workflow** (bottom of the screen). All nodes should turn green.
4. Click the last node, **Copy the sheetId from here**. Copy the `sheetId` value into `.env` as
   `GOOGLE_SHEET_ID=...` and save. Open the `sheetUrl` link: you'll see the sheet
   **Ridgeline DEMO - call log**, with the tabs **Calls**, **SMS Outbox** and **Leads**.
5. Restart n8n so it reads the new value:
   ```powershell
   docker compose up -d --force-recreate n8n
   ```
   (Your workflows and logins are kept. Only the settings are re-read.)

**If the helper fails, make the sheet by hand:** in Google Drive, **New → Google Sheets**, name it
`Ridgeline DEMO - call log`, and make three tabs named exactly `Calls`, `SMS Outbox` and `Leads`.
In each tab, paste the header line from the matching file in `sheets/` into cell A1 and use
**Data → Split text to columns**. The sheet ID is the part of the URL between `/d/` and `/edit`.

## 5. Import the workflows
In n8n, for each file in `n8n/workflows/` from 1 to 7 (you already did 0):
**Workflows → Create workflow → ⋯ (top right) → Import from File…** → pick the file → **Save**.

Then open each node that has a ⚠️ warning, choose the matching credential from step 3, and save.
(Usually these are the Google Calendar / Sheets HTTP nodes, the Gmail nodes and the Gemini node.)

Finally, click **Publish** (top right) in each workflow. In n8n 2.x, **Save** only keeps a draft;
the phone line uses the **published** version. So: every time you change a workflow, click
**Publish** again. (Older n8n versions have an **Active** toggle instead.)

Workflows 3 and 4 refuse to publish until the Gmail credential is chosen. That's normal.

**Error alerts:** open each of workflows 1–6 → **⋯ → Settings → Error workflow** → choose
"7 - Error alert" → Save → Publish. If a workflow ever crashes, you get an email.

## 6. Test the workflows with NO phone call (free)
```powershell
python tests/send_test.py availability
python tests/send_test.py book
python tests/send_test.py emergency
python tests/send_test.py end-of-call
python tests/send_test.py hangup
python tests/send_test.py web-lead
```
After each one, look at **n8n → Executions** (green = good), your **Calendar**, the **Sheet** and
your **Gmail**. Fix anything red before moving on. Click the failed node to see the error.

## 7. Create the assistant in Vapi
```powershell
python vapi/sync_assistant.py --dry-run
python vapi/sync_assistant.py
```
The first command only builds `vapi/assistant.final.json` so you can look at it. The second creates
"Ridgeline Receptionist (DEMO)" in your Vapi account. Run it again any time you change the prompt
or the company info.

**About credit:** the AI "brain" (Gemini) is a small part of each call's cost. Most of the
credit goes to Vapi's own per-minute fee, speech-to-text and the voice. You *can* paste your free
Gemini key under Vapi dashboard → **Integrations / Provider keys** → Google, but the free Gemini
tier has a low requests-per-minute limit and a live call sends many requests. If calls start
going silent or erroring, remove that key again.

## 8. Get the free phone number and connect it
1. Vapi dashboard → **Phone Numbers → Create Phone Number → Free Vapi Number**. Pick a US area
   code, e.g. 404 or 470 for Atlanta. No card needed. Free numbers are **inbound only**.
2. Connect it to the assistant:
   ```powershell
   python vapi/sync_assistant.py --attach
   ```

## 9. Test calls
- Use the **Talk** button on the assistant page in the Vapi dashboard. It runs in your browser,
  so there's no phone bill. Follow the scripts in `docs/test-calls.md`.
- **Don't call the US number from an Indian phone.** International calls cost you money. The client
  in the US can call it normally.
- **Credit:** the free credit is small, roughly 40–60 call minutes. Keep tests short. Calls are
  capped at 5 minutes (`maxDurationSeconds`). Check usage in the Vapi dashboard.

## 10. Keep it reachable while you wait for the client
The phone number only works while **your PC, Docker, n8n and ngrok are running**. When you send the
number to a client, either keep the PC on (and stop it from sleeping), or move to the **n8n Cloud
14-day free trial** (step by step in `docs/n8n-cloud-move.md`).

---

## Troubleshooting
- **`docker compose` says it can't connect**: open Docker Desktop and wait for *Engine running*.
- **ngrok container keeps restarting**: run `docker compose logs ngrok`. Usually the authtoken or
  domain is wrong in `.env`. On very old ngrok versions, replace `--url=` with `--domain=` in
  `docker-compose.yml`.
- **`sync_assistant.py` prints "Vapi API error 400"**: read the message; it names the field Vapi
  didn't accept. Usually it's the voice or model name. In `vapi/assistant.json`, change `voiceId`
  to `emma`, or `model` to `gemini-2.5-flash`, and run it again.
- **Vapi says the tool failed**: n8n → Executions. If nothing arrived, the workflow isn't Published
  or ngrok isn't running. If a run is red, click the red node to see the error.
- **Gemini errors** in workflow 4: the `Gemini API key` credential is wrong, or the model name
  changed. Check the current free models at https://aistudio.google.com and update `GEMINI_MODEL`
  in `.env`, then `docker compose up -d --force-recreate n8n`.
- **Google "invalid_grant" / 401**: the 7-day test login expired. Reconnect the credential.
- **`$env` errors** ("access to env vars denied"): make sure you started n8n with
  `docker compose up -d`, which sets `N8N_BLOCK_ENV_ACCESS_IN_NODE=false`.
- **Stop everything**: `docker compose down`. Your workflows stay saved in the Docker volume `n8n_data`
(only `docker compose down -v` would delete it).
