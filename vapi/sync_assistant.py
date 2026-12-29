"""
sync_assistant.py - create or update the Ridgeline demo receptionist in Vapi.

What it does (in plain words):
  1. Reads your keys from the .env file in the project folder (it never prints them).
  2. Builds the assistant from vapi/assistant.json + vapi/system-prompt.md
     + business/ridgeline-info.md, and fills in your ngrok domain.
  3. Creates the assistant in Vapi, or updates it if one with the same name exists.
  4. Lists your Vapi phone numbers. With --attach it connects the assistant to your
     free phone number so calls to that number reach the receptionist.

Usage (run from the project folder):
  python vapi/sync_assistant.py --dry-run     # only builds vapi/assistant.final.json, no API calls
  python vapi/sync_assistant.py               # create/update the assistant
  python vapi/sync_assistant.py --attach      # ...and attach it to your (only) phone number
  python vapi/sync_assistant.py --paused      # "answer-only" mode for when n8n is offline (no booking tools,
                                              #  no webhooks); run again WITHOUT --paused to switch back

Uses only the Python standard library - nothing to install.
"""

import argparse
import json
import pathlib
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://api.vapi.ai"


def load_env(path: pathlib.Path) -> dict:
    """Very small .env reader: KEY=value lines, '#' comments ignored."""
    values = {}
    if not path.exists():
        sys.exit("No .env file found in the project folder. Copy .env.example to .env and fill it in.")
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def fill_placeholders(obj, replacements: dict):
    """Walk the JSON and replace {{NAME}} placeholders inside every string."""
    if isinstance(obj, dict):
        return {k: fill_placeholders(v, replacements) for k, v in obj.items()}
    if isinstance(obj, list):
        return [fill_placeholders(v, replacements) for v in obj]
    if isinstance(obj, str):
        for name, value in replacements.items():
            obj = obj.replace("{{" + name + "}}", value)
        return obj
    return obj


PAUSED_NOTE = """[DEMO STATUS: BOOKING PAUSED. THIS OVERRIDES EVERYTHING BELOW]
The booking system behind this demo line is switched off right now. You have NO tools: never try to check
availability, book, flag an emergency or confirm anything, and never invent times or confirmation numbers.
You CAN still greet callers, answer questions from the COMPANY INFO, and show how you handle a call.
- If the caller wants to book or schedule: say the booking part of this demo is paused at the moment, and that
  the 4-minute video on Saumya's portfolio shows the full booking flow, including Google Calendar and Jobber.
- If the caller describes an emergency: still give the safety advice from the rules below (for gas: leave the
  house, no switches or flames, call 911 or the gas company from outside), then explain that live alerts are
  paused on this demo line.
- If asked whether this is a demo: yes, it is a demonstration line built by Saumya Joshi.
Ignore every later instruction that mentions a tool, a confirmation number or the [Call flow] booking steps.

"""


def build_assistant(env: dict, paused: bool = False) -> dict:
    domain = env.get("NGROK_DOMAIN", "").replace("https://", "").replace("http://", "").strip("/")
    if not domain:
        sys.exit("NGROK_DOMAIN is empty in .env (example: something-random.ngrok-free.app).")

    template = json.loads((ROOT / "vapi" / "assistant.json").read_text(encoding="utf-8"))
    template.pop("_readme", None)

    prompt = (ROOT / "vapi" / "system-prompt.md").read_text(encoding="utf-8")
    company = (ROOT / "business" / "ridgeline-info.md").read_text(encoding="utf-8")
    prompt = prompt.replace("{{COMPANY_INFO}}", company)

    assistant = fill_placeholders(template, {"NGROK_DOMAIN": domain})
    if paused:
        # Answer-only mode: keep the voice and the hang-up tool, drop everything that calls n8n.
        prompt = PAUSED_NOTE + prompt
        assistant["model"]["tools"] = [t for t in assistant["model"].get("tools", []) if t.get("type") == "endCall"]
        assistant.pop("server", None)       # leave the stored URL alone...
        assistant["serverMessages"] = []     # ...but send it nothing (no tool calls, no end-of-call reports)
    assistant["model"]["messages"][0]["content"] = prompt
    return assistant


def call_api(method: str, path: str, key: str, body=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        API + path,
        data=data,
        method=method,
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "User-Agent": "ridgeline-demo-sync/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            text = resp.read().decode("utf-8")
            return json.loads(text) if text else None
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace")
        sys.exit(f"Vapi API error {err.code} on {method} {path}:\n{detail}")
    except urllib.error.URLError as err:
        sys.exit(f"Could not reach Vapi ({err.reason}). Check your internet connection.")


def main():
    parser = argparse.ArgumentParser(description="Create/update the Ridgeline demo assistant in Vapi.")
    parser.add_argument("--dry-run", action="store_true", help="only write vapi/assistant.final.json")
    parser.add_argument("--attach", action="store_true", help="attach the assistant to your phone number")
    parser.add_argument("--number-id", help="which phone number to attach (if you have more than one)")
    parser.add_argument("--paused", action="store_true",
                        help="answer-only mode: no booking tools, no n8n webhooks (run without it to switch back)")
    args = parser.parse_args()

    env = load_env(ROOT / ".env")
    assistant = build_assistant(env, paused=args.paused)
    if args.paused:
        print("PAUSED mode: booking tools and n8n webhooks removed; the assistant only answers questions.")

    out = ROOT / "vapi" / "assistant.final.json"
    out.write_text(json.dumps(assistant, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Built the assistant config -> {out.relative_to(ROOT)}")
    if args.dry_run:
        print("Dry run: nothing was sent to Vapi.")
        return

    key = env.get("VAPI_PRIVATE_KEY", "")
    if not key:
        sys.exit("VAPI_PRIVATE_KEY is empty in .env (Vapi dashboard -> API Keys -> Private key).")

    # 1. Create or update (matched by name)
    existing = call_api("GET", "/assistant?limit=100", key) or []
    match = next((a for a in existing if a.get("name") == assistant["name"]), None)
    if match:
        result = call_api("PATCH", f"/assistant/{match['id']}", key, assistant)
        print(f"Updated assistant '{result['name']}' (id {result['id']}).")
    else:
        result = call_api("POST", "/assistant", key, assistant)
        print(f"Created assistant '{result['name']}' (id {result['id']}).")
    assistant_id = result["id"]

    # 2. Phone numbers
    numbers = call_api("GET", "/phone-number", key) or []
    if not numbers:
        print("\nYou have no Vapi phone number yet. Create the FREE one in the dashboard")
        print("(Phone Numbers -> Create Phone Number -> Free Vapi Number), then run this again with --attach.")
        return
    print("\nYour Vapi phone numbers:")
    for n in numbers:
        mark = "  <- this assistant" if n.get("assistantId") == assistant_id else ""
        print(f"  {n.get('number') or n.get('sipUri') or '(pending)'}   id={n['id']}{mark}")

    if args.attach:
        target = None
        if args.number_id:
            target = next((n for n in numbers if n["id"] == args.number_id), None)
        elif len(numbers) == 1:
            target = numbers[0]
        if not target:
            sys.exit("More than one number: run again with --number-id <id> from the list above.")
        call_api("PATCH", f"/phone-number/{target['id']}", key, {"assistantId": assistant_id})
        print(f"\nAttached. Calls to {target.get('number')} now reach the Ridgeline receptionist.")
    else:
        print("\nTip: run with --attach to connect this assistant to your phone number.")


if __name__ == "__main__":
    main()
