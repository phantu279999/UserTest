# UserTest Studio

[Tiếng Việt](README.vi.md) · [Run the demo](#run-the-demo) · [Engineering notes](docs/engineering.md) · [Tests](tests)

UserTest Studio is a local web testing tool for QA teams. A manual tester can build a case in a Vietnamese drag-and-drop editor. An automation engineer can run the same case from Python or CI. The test steps and the rules for finding each element live in separate JSON files.

**Python 3.12 · Playwright · Patchright · pytest · JavaScript · GitHub Actions**

## What if the old selector still works?

In the bundled demo, the **Delete** button now has the ID that used to belong to **Save draft**. A test that only checks whether `#old` exists could click the wrong button.

| What the test does | How to verify it |
|---|---|
| Rejects the stale selector because the button name is wrong | [Element definition](examples/draft/elements.json) and [lookup logic](src/adapters/lookup.py) |
| Finds the unique button named **Lưu nháp** inside the dialog | Step 3 in the [sample results](examples/draft/sample-report/results.json) says `save: role` |
| Compares the saved text with the input for each data row | [Test steps](examples/draft/flow.json) and [expected selector suggestions](examples/draft/sample-report/suggestions.json) |

The demo runs locally with AI disabled. If a candidate locator matches multiple elements, the runner stops that step. A successful run can suggest a new selector for review.

## Run the demo

Use Python 3.12. The first launch downloads dependencies and browser binaries. No account, API key or Node.js installation is needed for the demo.

| Windows | Linux or macOS |
|---|---|
| Double-click `run.bat` | Run `sh run.sh` from the repository root |

1. Open [Studio](http://127.0.0.1:8765) and keep the default **DRAFT** case.
2. To watch the browser on a desktop, choose **Cấu hình chạy → Xem chậm · 500 ms → Lưu cấu hình chạy**.
3. Click **Chạy test** (Run), then **Kết quả** (Results). Expect **2 cases and 8 passing steps**.

### Prefer the command line?

Run these commands in an activated Python virtual environment from the repository root.

```sh
python -m pip install -r requirements-playwright.txt
python -m playwright install chromium
python main.py --engine playwright --config examples/draft/flow.json --output-dir smoke
```

Open `smoke/report.html` for the results or use `smoke/junit.xml` in CI. The CLI runs headlessly by default.

## How a case is organized

A step refers to an element by a stable key. This excerpt comes from [flow.json](examples/draft/flow.json).

```json
{
  "id": "save",
  "name": "Lưu bản nháp",
  "type": "click",
  "target": "save"
}
```

The key `save` points to [elements.json](examples/draft/elements.json). When the page changes, a tester can update one shared definition and rerun every case that uses it. Studio keeps a version history for reviewing and restoring changes.

## Explore the implementation

- [Advanced example](examples/advanced/flow.json) uses CSV data, loops, a reusable flow and teardown.
- [Python SDK](usertest/__init__.py) exposes a suite runner, browser actions and custom Python keywords.
- [Browser tests](tests/test_phase15.py) cover recording, debugging and recovery. [GitHub Actions](.github/workflows/tests.yml) runs regression tests and builds the release artifacts.
- [Engineering notes](docs/engineering.md) explain the design, trade-offs and how to reproduce the tests. [Vietnamese guides](README.vi.md) cover the complete Studio workflow.

## Scope and privacy

Studio is a single-user application bound to localhost. Use test data. Traces, videos and local run files can contain page content. Optional AI features may send labels, prompts or screenshots to the selected provider. The automated AI tests use simulated responses.

## Credits

The original project includes this usage notice.

> This project is licensed by **Phan Anh Tu**.  
> Use and contribute freely with credit.
