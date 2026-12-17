# Day 2: connect Jobber (free developer test account)

**Goal:** every call that books a visit also creates, in Jobber:
- a **client** (name, phone, service address), and
- a **request** with an on-site **visit** in the booked 2-hour window.

That way "which field-service software have you actually connected?" has a true answer, with an example.

**Already built:** five Jobber steps at the end of workflow 2 (*Book appointment*). They ship
**switched off**. They run *after* the caller has heard "Booked", so a Jobber problem never
reaches the caller.

> Tested end to end on a Jobber developer test account (API version `2025-04-16`): a booking creates
> the client, adds the service address as a property, and creates a request with the visit in the
> booked window. Menu names on Jobber's developer site may differ a little: pick the closest match.

---

## 1. Jobber developer account + app (about 15 minutes)
1. Go to **https://developer.getjobber.com** and sign up with your **demo Gmail**.
2. Create a **test account** (Jobber calls it something like *Developer Testing Account* or *Test
   account*). It's a free Jobber account with fake data, made for developers.
3. **Create an app** (*Apps → New*):
   - **App name:** `Ridgeline AI receptionist (demo)`
   - **OAuth Callback URL:** `http://localhost:5678/rest/oauth2-credential/callback`
   - **Scopes:** tick **read and write** for **Clients** and **Requests**. Also tick read for
     Properties and Users if they're listed.
4. Save. Copy the app's **Client ID** and **Client secret** into `.env` as `JOBBER_CLIENT_ID`
   and `JOBBER_CLIENT_SECRET`. Don't paste them in chat.

## 2. Jobber login in n8n (about 5 minutes)
In n8n: **+ → Credential →** search **OAuth2 API** (the generic one).

| Field | Value |
|---|---|
| Grant Type | **Authorization Code** |
| Authorization URL | `https://api.getjobber.com/api/oauth/authorize` |
| Access Token URL | `https://api.getjobber.com/api/oauth/token` |
| Client ID / Client Secret | from `.env` |
| Scope | leave empty (the scopes come from the app settings) |
| Auth URI Query Parameters | leave empty |
| Authentication | **Send credentials in body** (labelled "Body") |

1. Check the **OAuth Redirect URL** shown at the top: it must match the callback URL from step 1.
2. Click **Connect my account**, and log in to the **test account** (not a real Jobber account).
   Approve the app.
3. Rename the credential to exactly `Jobber account`, then click **Save**.

## 3. Switch the Jobber steps on (about 5 minutes)
1. Open workflow **2 - Vapi: Book appointment**.
2. Select the 7 grey nodes whose names start with **Jobber:** (drag a box around them), then press
   **D** (or right-click → **Activate**).
3. Choose the credential `Jobber account` in the 3 Jobber HTTP nodes: **Jobber: create client**,
   **Jobber: add property** and **Jobber: create request + visit**.
4. **Save**, then **Publish**.

## 4. Test
```powershell
python tests/send_test.py book
```
Then:
- **n8n → Executions →** the newest *Book appointment* run → click **Jobber: result**.
  `ok: true` means it worked. If not, `errors` says why.
- **Jobber (test account) → Clients:** "Sam Carter (TEST)" with the phone and the address (property).
  **Requests:** "Kitchen sink draining slowly (AI receptionist, RPA-…)" with the visit on the schedule.

Then do one real **Talk**-button booking and check Jobber again. Take a screenshot of the client
and request: they're the "example" for the email and the video.

## If something fails
| What you see in *Jobber: result* | What to do |
|---|---|
| `401` / `Unauthorized` | The login expired or wasn't finished. Open the `Jobber account` credential → **Reconnect**. |
| An error about the API version | In `.env`, set `JOBBER_GRAPHQL_VERSION=` to the version shown in Jobber's developer docs, then run `docker compose up -d --force-recreate n8n`. |
| `Field 'X' doesn't exist` or `isn't defined` on a schedule or visit field | That's usually a small fix to the input built in **Jobber: prepare client + request** or **Jobber: request for this client**. Check Jobber's API docs for the field name in that API version. |
| The client is created but the request isn't | Check that the app has **write** access to Requests (step 1), then **Reconnect** the credential. |
