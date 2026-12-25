"""Run from the repository root with the project's Python environment."""
from pathlib import Path
import os
import uvicorn
from dotenv import load_dotenv


def main():
    os.chdir(Path(__file__).resolve().parent)
    load_dotenv()
    port=int(os.getenv("PORT","8765"))
    os.environ["INTERNAL_URL"]=f"http://127.0.0.1:{port}"
    if not all(Path("frontend/dist",name).is_file() for name in ("app.js","app.css")):
        raise SystemExit("Build the web app first. See README.md.")
    from backend.seed import seed
    seed()
    print(f"Open http://127.0.0.1:{port} in a browser",flush=True)
    uvicorn.run("backend.main:app",host="127.0.0.1",port=port)


if __name__=="__main__":
    main()
