"""Build a distributable without runtime projects, reports or local environments."""

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
EXCLUDE = {
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".git",
    ".pytest_cache",
    ".idea",
    ".usertest-history",
    "runs",
    "log",
    ".ruff_cache",
}
FOLDERS = {
    "src",
    "usertest",
    "scripts",
    "examples",
    "frontend",
    "docs",
    "tests",
    "docker",
    ".github",
}


def package(destination):
    with ZipFile(destination, "w", ZIP_DEFLATED) as archive:
        for file in sorted(ROOT.rglob("*")):
            rel = file.relative_to(ROOT)
            if (
                EXCLUDE.intersection(rel.parts)
                or not file.is_file()
                or file.is_symlink()
            ):
                continue
            if file.name.startswith(".env") or file.suffix in {".pyc", ".zip", ".log"}:
                continue
            if len(rel.parts) > 1 and rel.parts[0] not in FOLDERS:
                continue
            if (
                len(rel.parts) == 1
                and file.name
                not in {
                    "Jenkinsfile",
                    "Jenkinsfile.legacy",
                    "config_actions.json",
                    "pytest.ini",
                    "pyproject.toml",
                    "helper.txt",
                    "test_actions.py",
                    "start.py",
                    "main.py",
                    "setup.bat",
                    "setup.sh",
                    "run.bat",
                    "run.sh",
                }
                and file.suffix != ".md"
                and not file.name.startswith("requirements")
            ):
                continue
            archive.write(file, "UserTest/" + rel.as_posix())
    with ZipFile(destination) as archive:
        assert archive.testzip() is None
        for file in (
            "src/core/record.js",
            "frontend/studio/studio.js",
            "start.py",
            "frontend/fe-auto/dist/index.html",
        ):
            archive.getinfo("UserTest/" + file)
        print(destination, len(archive.namelist()), "files")


if __name__ == "__main__":
    package(Path.cwd() / "UserTest-Studio-0.15.1.zip")
