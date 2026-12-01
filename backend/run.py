import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    app.run(
        host=app.config["BACKEND_HOST"],
        port=app.config["BACKEND_PORT"],
        debug=app.config["DEBUG"],
    )
