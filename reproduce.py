"""Run the checked-in notebook's code from the command line."""
import argparse
import json
import os
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--checks-only", action="store_true",
        help="Verify the data and Table 1 without running the final plotting cell.",
    )
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    notebook_path = root / "Analysis.ipynb"
    notebook = json.loads(notebook_path.read_text(encoding="utf-8"))
    cells = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"]
    os.chdir(root)
    scope = {"__name__": "__main__"}
    for index, cell in enumerate(cells[:-1] if args.checks_only else cells, start=1):
        source = "".join(cell["source"])
        exec(compile(source, f"{notebook_path} (code cell {index})", "exec"), scope)


if __name__ == "__main__":
    main()
