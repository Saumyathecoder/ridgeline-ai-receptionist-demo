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


def build_assistant(env: dict) -> dict:
    domain = env.get("NGROK_DOMAIN", "").replace("https://", "").replace("http://", "").strip("/")
    if not domain:
        sys.exit("NGROK_DOMAIN is empty in .env (example: something-random.ngrok-free.app).")

    template = json.loads((ROOT / "vapi" / "assistant.json").read_text(encoding="utf-8"))
    template.pop("_readme", None)

    prompt = (ROOT / "vapi" / "system-prompt.md").read_text(encoding="utf-8")
    company = (ROOT / "business" / "ridgeline-info.md").read_text(encoding="utf-8")
    prompt = prompt.replace("{{COMPANY_INFO}}", company)

    assistant = fill_placeholders(template, {"NGROK_DOMAIN": domain})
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
    args = parser.parse_args()

    env = load_env(ROOT / ".env")
    assistant = build_assistant(env)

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
