"""Exercise the hosted server from the official Inspector CLI with a disposable guest."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import httpx

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli", help="Local Inspector entry point (otherwise use npx)")
    args = parser.parse_args()
    base = "https://twiggy-genie-fdwp.onrender.com"
    guest = httpx.post(base + "/api/eval/token", json={"city": "Bengaluru", "diet": "veg",
                       "budget": 500}, timeout=100).raise_for_status().json()
    command = (["node", str(Path(args.cli).resolve())] if args.cli else
               [shutil.which("npx"), "-y", "@modelcontextprotocol/inspector-cli@1.0.9"])
    headers = {"Authorization": "Bearer " + guest["token"]}
    try:
        for method, flags, expected in [
            ("tools/list", [], ["search_restaurants","get_menu","add_to_cart","view_cart",
                                "preview_order","place_order","track_order","cancel_order"]),
            ("tools/call", ["--tool-name","view_cart"], ["items","total","cart_version"])
        ]:
            result = subprocess.run(command + ["--cli",base+"/mcp","--transport","http",
                "--header","Authorization: "+headers["Authorization"],"--method",method]+flags,
                # Inspector CLI v1 checks for ../package.json relative to cwd.
                cwd=Path(__file__).resolve().parents[1]/"frontend"/"food",
                capture_output=True, timeout=120)
            if result.returncode or not all(k.encode() in result.stdout for k in expected):
                print(ascii((result.stderr+result.stdout).decode(errors="replace").replace(guest["token"],"[redacted]")[-650:]))
                raise SystemExit("Inspector failed on "+method)
            data = json.loads(result.stdout)
            if method == "tools/list":
                names = {tool["name"] for tool in data["tools"]
                         if tool.get("inputSchema") and tool.get("outputSchema")}
                if not names.issuperset(expected):
                    raise SystemExit("Missing typed tool")
            elif data.get("isError") or data["structuredContent"]["items"] != []:
                raise SystemExit("Expected a fresh guest cart")
            print("Inspector passed",method,*expected)
    finally:
        httpx.post(base+"/api/auth/logout",headers=headers,timeout=30).raise_for_status()

if __name__=="__main__":
    main()
