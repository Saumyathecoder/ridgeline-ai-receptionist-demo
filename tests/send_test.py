"""
send_test.py - test the n8n workflows WITHOUT making a phone call (saves your Vapi credit).

It sends the same kind of request Vapi sends to your local n8n (http://localhost:5678).
Run from the project folder, with n8n running and the workflows Active:

  python tests/send_test.py availability     # workflow 1: prints the open windows
  python tests/send_test.py book             # workflow 2: books the FIRST open window
  python tests/send_test.py emergency        # workflow 3: sends the URGENT email
  python tests/send_test.py end-of-call      # workflow 4: logs a sample call (sheet + email)
  python tests/send_test.py hangup           # workflow 4: sample call where the caller hung up -> SMS Outbox
  python tests/send_test.py web-lead         # workflow 5: sample web lead with consent
  python tests/send_test.py all

Add --test to use n8n's TEST URLs (/webhook-test/...) while a workflow is open with
"Listen for test event" clicked, instead of the production URLs (/webhook/...).
"""
import json
import pathlib
import re
import sys
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
BASE = "http://localhost:5678"


def post(path: str, payload: dict, test: bool):
    url = f"{BASE}/{'webhook-test' if test else 'webhook'}/{path}"
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            text = resp.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        text = f"HTTP {err.code}: {err.read().decode('utf-8', errors='replace')}"
    except urllib.error.URLError as err:
        sys.exit(f"Can't reach n8n at {BASE} ({err.reason}). Is `docker compose up -d` running?")
    print(f"\nPOST {url}\n-> {text}")
    return text


def load(name: str) -> dict:
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    test = "--test" in sys.argv
    what = args[0] if args else "all"

    if what in ("availability", "book", "all"):
        reply = post("vapi/check-availability", load("sample-tool-check-availability.json"), test)
        if what in ("book", "all"):
            m = re.search(r"slot_start: ([0-9T:+\-]+)", reply)
            if not m:
                print("No open window found in the reply, so nothing to book.")
            else:
                payload = load("sample-tool-book-appointment.json")
                payload["message"]["toolCallList"][0]["function"]["arguments"]["slot_start"] = m.group(1)
                post("vapi/book-appointment", payload, test)
    if what in ("emergency", "all"):
        post("vapi/flag-emergency", load("sample-tool-flag-emergency.json"), test)
    if what in ("end-of-call", "all"):
        post("vapi/events", load("sample-end-of-call-report.json"), test)
    if what in ("hangup", "all"):
        post("vapi/events", load("sample-end-of-call-hangup.json"), test)
    if what in ("web-lead", "all"):
        post("web-lead", load("sample-web-lead.json"), test)


if __name__ == "__main__":
    main()
