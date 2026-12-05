"""Build the React frontend and serve it alongside the local FastAPI app."""

import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--skip-build", action="store_true", help="Use an existing frontend/dist build.")
    args = parser.parse_args()

    frontend = ROOT / "frontend"
    if not args.skip_build:
        command = ["cmd.exe", "/d", "/c", "npm", "run", "build"] if sys.platform == "win32" else ["npm", "run", "build"]
        subprocess.run(command, cwd=frontend, check=True)
    if not (frontend / "dist" / "index.html").is_file():
        parser.error("frontend/dist is missing. Run npm ci in frontend, then start without --skip-build.")
    if not any((ROOT / "data" / "osha").glob("*.csv")):
        parser.error("The source data is missing. Follow Artifact restoration in README.md.")

    import uvicorn
    from fastapi.staticfiles import StaticFiles
    from backend.app.main import app

    app.mount("/", StaticFiles(directory=frontend / "dist", html=True), name="frontend")
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
