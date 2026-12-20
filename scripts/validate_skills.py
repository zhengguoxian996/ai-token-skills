"""Compatibility entry point. All validation lives in tools/validate_skills.py."""
from pathlib import Path
from runpy import run_path

_v2 = run_path(str(Path(__file__).resolve().parents[1] / "tools" / "validate_skills.py"))
validate_repository = _v2["validate_repository"]
main = _v2["main"]

if __name__ == "__main__":
    raise SystemExit(main())
