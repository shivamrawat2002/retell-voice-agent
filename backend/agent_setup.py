"""
agent_setup.py
Creates (or updates) the RetellAI agent that points at our Custom LLM endpoint.
Run this script AFTER starting ngrok:
    python agent_setup.py --llm-url wss://xxxx.ngrok-free.app/llm-websocket
"""
import os
import sys
import argparse
import httpx
from dotenv import load_dotenv

load_dotenv()

RETELL_API_KEY = os.getenv("RETELLAI_API_KEY", "")
BASE_URL = "https://api.retellai.com"


def create_agent(llm_websocket_url: str) -> dict:
    headers = {
        "Authorization": f"Bearer {RETELL_API_KEY}",
        "Content-Type": "application/json",
    }

    # 1. Create a Custom LLM
    llm_payload = {
        "model": "gpt-4o-mini",  # tells RetellAI we supply our own LLM
        "websocket_url": llm_websocket_url,
    }
    print("Creating Custom LLM ...")
    r = httpx.post(f"{BASE_URL}/create-retell-llm", headers=headers, json=llm_payload, timeout=30)
    if r.status_code not in (200, 201):
        print(f"❌  Failed to create LLM: {r.status_code}  {r.text}")
        sys.exit(1)
    llm_data = r.json()
    llm_id = llm_data.get("llm_id", "")
    print(f"✅  LLM created  llm_id={llm_id}")

    # 2. Create the Agent
    agent_payload = {
        "agent_name": "Product Catalog Assistant",
        "voice_id": "11labs-Dorothy",
        "language": "en-US",
        "response_engine": {
            "type": "custom-llm",
            "llm_id": llm_id,
            "llm_websocket_url": llm_websocket_url,
        },
    }
    print("Creating Agent ...")
    r2 = httpx.post(f"{BASE_URL}/create-agent", headers=headers, json=agent_payload, timeout=30)
    if r2.status_code not in (200, 201):
        print(f"❌  Failed to create agent: {r2.status_code}  {r2.text}")
        sys.exit(1)
    agent_data = r2.json()
    agent_id = agent_data.get("agent_id", "")
    print(f"✅  Agent created  agent_id={agent_id}")

    # 3. Persist IDs to .env
    _update_env("RETELL_AGENT_ID", agent_id)
    _update_env("RETELL_LLM_ID",   llm_id)

    return {"agent_id": agent_id, "llm_id": llm_id}


def list_agents() -> None:
    headers = {"Authorization": f"Bearer {RETELL_API_KEY}"}
    r = httpx.get(f"{BASE_URL}/list-agents", headers=headers, timeout=30)
    if r.status_code != 200:
        print(f"❌  {r.status_code}  {r.text}")
        return
    agents = r.json()
    if not agents:
        print("No agents found.")
        return
    print(f"\n{'Agent ID':<40}  {'Name'}")
    print("-" * 65)
    for a in agents:
        print(f"{a.get('agent_id', ''):<40}  {a.get('agent_name', '')}")


def _update_env(key: str, value: str) -> None:
    env_path = ".env"
    lines = []
    found = False
    if os.path.exists(env_path):
        with open(env_path) as f:
            lines = f.readlines()
        for i, line in enumerate(lines):
            if line.startswith(f"{key}="):
                lines[i] = f"{key}={value}\n"
                found = True
                break
    if not found:
        lines.append(f"{key}={value}\n")
    with open(env_path, "w") as f:
        f.writelines(lines)
    print(f"  → .env updated  {key}={value}")


if __name__ == "__main__":
    if not RETELL_API_KEY:
        print("[ERROR] RETELLAI_API_KEY not set in .env")
        sys.exit(1)

    parser = argparse.ArgumentParser(description="Setup RetellAI Agent")
    sub = parser.add_subparsers(dest="cmd")

    create_p = sub.add_parser("create", help="Create a new agent")
    create_p.add_argument(
        "--llm-url",
        required=True,
        help="WebSocket URL of your Custom LLM (e.g. wss://xxxx.ngrok-free.app/llm-websocket)",
    )
    sub.add_parser("list", help="List existing agents")

    args = parser.parse_args()

    if args.cmd == "create":
        result = create_agent(args.llm_url)
        print("\n[DONE] Agent created successfully!")
        print(f"   agent_id = {result['agent_id']}")
        print(f"   llm_id   = {result['llm_id']}")
        print("\nNext step: make a web call from the RetellAI dashboard to test your agent.")
    elif args.cmd == "list":
        list_agents()
    else:
        parser.print_help()
