#!/usr/bin/env python3
import argparse
import json
import logging
from pathlib import Path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run legacy JSON web test cases")
    parser.add_argument(
        "--driver",
        default="chrome",
        choices=[
            "chrome",
            "chrome_headless",
            "chrome_mobile",
            "chrome_mobile_headless",
            "firefox",
            "chrome_grid",
            "grid",
        ],
    )
    parser.add_argument("--config", default="config_actions.json")
    parser.add_argument("--output-dir", default="log")
    parser.add_argument("--timeout", type=float, default=10)
    parser.add_argument(
        "--engine", choices=["selenium", "playwright", "patchright"], default="selenium"
    )
    parser.add_argument("--environment", default=None)
    parser.add_argument("--suite")
    parser.add_argument("--include-tag", action="append", default=[])
    parser.add_argument("--exclude-tag", action="append", default=[])
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--history", action="store_true")
    parser.add_argument("--validate-only", action="store_true")
    ai = parser.add_mutually_exclusive_group()
    ai.add_argument("--gemini-suggest", action="store_true")
    ai.add_argument("--gemini-auto", action="store_true")
    parser.add_argument("--update-elements", action="store_true")
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--evidence", action="store_true")
    parser.add_argument(
        "--browser-settings", help="File JSON cấu hình trình duyệt, dùng với một worker"
    )
    args = parser.parse_args(argv)
    process = None
    code = 1
    try:
        if (args.gemini_suggest or args.gemini_auto) and (
            args.workers != 1 or args.engine == "selenium"
        ):
            raise ValueError(
                "Gemini suggestions require a single Playwright/Patchright worker"
            )
        import math

        from src.core.browser_settings import normalize

        settings = None
        if args.browser_settings:
            if args.workers != 1 or args.engine == "selenium":
                raise ValueError(
                    "Browser settings require a single Playwright/Patchright worker"
                )
            settings = normalize(
                json.loads(Path(args.browser_settings).read_text(encoding="utf-8-sig")),
                args.engine,
            )
            args.timeout = settings["timeout"]
        capture = args.evidence or bool(settings and settings["screenshot"])
        if args.workers < 1:
            raise ValueError("workers must be at least 1")
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            raise ValueError("timeout must be positive and finite")
        from src.base_selenium.process_actions import ProcessActions
        from src.core.catalog import load_suite

        config_path = Path(args.config)
        original = config_path.read_bytes()
        document = json.loads(original)
        references = list(document.get("element_pages", {}).values())
        if document.get("elements_file"):
            references.append(document["elements_file"])
        external = bool(references)
        if args.update_elements and external:
            previous = {
                p: p.read_bytes()
                for p in (config_path.parent / ref for ref in references)
            }
        data = load_suite(args.config, args.engine)
        if args.update_elements and (not external or args.workers != 1):
            raise ValueError("Updating requires elements_file and one worker")
        from src.core.selection import select_cases

        data = select_cases(data, args.suite, args.include_tag, args.exclude_tag)
        from src.core.schema import compile_config

        data = compile_config(data, args.environment)
        ProcessActions.validate(data)
        from src.core.advanced import CONTROL, EXTRA, walk, AdvancedRunner

        special = any(
            s["type"] in CONTROL | EXTRA
            for name in data["run"]
            for s in walk(data[name]["action"])
        )
        if (special or args.debug or args.evidence) and args.engine == "selenium":
            raise ValueError("Advanced flows require Playwright or Patchright")
        if args.workers > 1 and (args.debug or args.evidence):
            raise ValueError("Debug and evidence require a single worker")
        if args.engine in ("playwright", "patchright"):
            from src.adapters.playwright_web import PlaywrightWeb

            PlaywrightWeb.validate(data)
        if args.validate_only:
            print("Configuration valid")
            return 0
        if args.history:
            from datetime import datetime, timezone
            from uuid import uuid4

            args.output_dir = str(
                Path(args.output_dir)
                / (
                    datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                    + "-"
                    + uuid4().hex[:8]
                )
            )
        print(f"Results directory: {args.output_dir}")
        kinds = {
            step["type"] == "api_request"
            for name in data["run"]
            for step in data[name]["action"]
        }
        if args.workers > 1:
            from src.core.parallel import run_parallel

            class ParallelRun:
                def app_run(self):
                    return run_parallel(
                        data,
                        args.output_dir,
                        args.workers,
                        args.engine,
                        args.driver,
                        args.timeout,
                    )

                def quit_driver(self):
                    pass

            process = ParallelRun()
        elif True in kinds or args.engine in ("playwright", "patchright"):
            from src.core.api_runner import ApiRunner

            factory = AdvancedRunner if special or args.debug or capture else ApiRunner
            process = factory(data, args.output_dir, args.timeout)
            if args.debug:
                from src.core.diagnostics import Debugger

                process.debug = Debugger(args.output_dir)
            if args.engine in ("playwright", "patchright"):

                def launch():
                    web = PlaywrightWeb(
                        args.timeout,
                        args.engine,
                        "auto" if args.gemini_auto else args.gemini_suggest,
                        settings=settings,
                        output=args.output_dir,
                    )
                    web.output_dir = Path(args.output_dir)
                    web.fixture_dir = Path(args.config).resolve().parent / "fixtures"
                    if capture:
                        from src.core.diagnostics import Evidence

                        web.evidence = Evidence(
                            web,
                            args.output_dir,
                            trace=args.evidence,
                            screenshot=settings["screenshot"] if settings else True,
                            legacy_video=settings is None,
                        )
                    return web

                process.web_factory = launch
            else:
                process.web_factory = lambda: ProcessActions(
                    "chrome_grid" if args.driver == "grid" else args.driver,
                    timeout=args.timeout,
                    output_dir=args.output_dir,
                )
        else:
            process = ProcessActions(
                "chrome_grid" if args.driver == "grid" else args.driver,
                timeout=args.timeout,
                config_path=args.config,
                output_dir=args.output_dir,
            )
            process.environment = args.environment
        process.execution_data = data
        results = process.app_run()
        code = 0 if results and all(row["status"] for row in results) else 1
        if external and args.workers == 1 and getattr(process, "web", None):
            (Path(args.output_dir) / "healing.json").write_text(
                json.dumps(process.web.events, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            if code:
                (Path(args.output_dir) / "suggestions.json").write_text(
                    "{}", encoding="utf-8"
                )
        if (
            external
            and args.workers == 1
            and code == 0
            and getattr(process, "web", None)
        ):
            from src.core.catalog import save_candidates

            if args.update_elements and (
                original != config_path.read_bytes()
                or any(before != p.read_bytes() for p, before in previous.items())
            ):
                raise ValueError(
                    "Configuration changed during run. No selectors written."
                )
            save_candidates(
                args.config, process.web, args.output_dir, args.update_elements
            )
        summary = {
            "config": args.config,
            "engine": args.engine,
            "environment": args.environment,
            "suite": args.suite,
            "include_tags": args.include_tag,
            "exclude_tags": args.exclude_tag,
            "workers": args.workers,
            "cases": data["run"],
            "steps": len(results),
            "exit_code": code,
        }
        output = Path(args.output_dir)
        output.mkdir(parents=True, exist_ok=True)
        from src.adapters.intelligence import STATS, provider

        (output / "ai-usage.json").write_text(
            json.dumps(dict(STATS, provider=provider())), encoding="utf8"
        )
        from src.core.metrics import junit

        code = 1
        if settings:
            summary["browser_settings"] = settings
        junit(results, output / "junit.xml")
        code = summary["exit_code"]
        (output / "run.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        web = getattr(process, "web", None)
        if (
            settings
            and web
            and (settings["keep_finished"] or (code and settings["keep_failure"]))
        ):
            if hasattr(web, "evidence"):
                web.evidence.finish()
                del web.evidence
            web.hold(bool(code))
    except Exception as exc:
        logging.error("%s: %s", type(exc).__name__, exc)
    finally:
        if process is not None:
            try:
                process.quit_driver()
            except Exception as exc:
                logging.error("Browser cleanup failed: %s", exc)
                code = 1
    if "summary" in locals():
        summary["exit_code"] = code
        try:
            (Path(args.output_dir) / "run.json").write_text(
                json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except OSError as exc:
            logging.error("Could not save run metadata: %s", exc)
            code = 1
    return code


if __name__ == "__main__":
    raise SystemExit(main())
