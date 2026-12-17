"""UserTest public Python interface."""

from pathlib import Path
from src.core.catalog import load_suite, read
from src.core.advanced import PLUGINS
from src.core.data_sources import dataset, fake


def keyword(name):
    def register(fn):
        if name in PLUGINS:
            raise ValueError("Duplicate keyword " + name)
        PLUGINS[name] = fn
        return fn

    return register


class TestRunner:
    __test__ = False

    def __init__(self, project, environment=None, engine="playwright", output="log"):
        path = Path(project)
        self.path = path / "flow.json" if path.is_dir() else path
        self.engine, self.environment, self.output = engine, environment, Path(output)

    def run_suite(self, suite=None, evidence=False):
        from main import main

        args = [
            "--config",
            str(self.path),
            "--engine",
            self.engine,
            "--output-dir",
            str(self.output),
        ]
        if suite:
            args += ["--suite", suite]
        if self.environment:
            args += ["--environment", self.environment]
        if evidence:
            args += ["--evidence"]
        return main(args)


class UserTest:
    def __init__(self, project=None, engine="playwright", timeout=10, output="log"):
        self.engine, self.timeout = engine, timeout
        self.output = Path(output)
        self.output.mkdir(parents=True, exist_ok=True)
        self.objects = {}
        self.base = Path.cwd()
        if project:
            path = Path(project)
            path = path / "flow.json" if path.is_dir() else path
            self.base = path.parent
            self.objects = load_suite(path, engine).get("objects", {})

    def __enter__(self):
        from src.adapters.playwright_web import PlaywrightWeb

        self.web = PlaywrightWeb(self.timeout, self.engine)
        self.web.output_dir = self.output
        self.web.fixture_dir = self.base / "fixtures"
        return self

    def __exit__(self, *exc):
        self.web.quit_driver()

    def run(self, step):
        from src.core.objects import resolve_objects

        return self.web.process_action(
            resolve_objects(dict(objects=self.objects, step=step))["step"]
        )

    def open(self, url):
        return self.run(dict(type="get_domain", value=url))

    def click(self, target):
        return self.run(dict(type="click", target=target))

    def fill(self, target, value):
        return self.run(dict(type="clear_and_input", target=target, value=value))

    def expect(self, target):
        from src.core.objects import resolve_objects

        s = resolve_objects(
            dict(objects=self.objects, step=dict(type="verify", target=target))
        )["step"]
        self.web.notes = []
        return self.web.expect(self.web.resolve(s))
