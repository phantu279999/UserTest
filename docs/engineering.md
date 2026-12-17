# How UserTest finds the right button

[Overview](../README.md) · [Vietnamese guide](../README.vi.md) · [CI workflow](../.github/workflows/tests.yml)

Start with step 3 of the [draft case](../examples/draft/flow.json). It asks the runner to click `save`. The step stays the same even if the layout changes.

## Follow one click

1. The [element catalog](../examples/draft/elements.json) defines `save` inside a dialog. Its first selector is `#old`. It also specifies a button named **Lưu nháp**.
2. The [lookup code](../src/adapters/lookup.py) checks the candidate. The ID now belongs to **Xóa** (Delete), so its name fails the check. The role and name identify the intended button.
3. The next step reads the output and checks its text against the input. Finding a button alone cannot prove the draft was saved.
4. Compare [step results](../examples/draft/sample-report/results.json) with [selector suggestions](../examples/draft/sample-report/suggestions.json). In Studio, review a suggestion, rerun the case and save a version to keep it.

**Why provide a name?** An XPath alone can still match after two buttons swap positions. The extra check helps catch this change. A translated label can also cause a mismatch, so use the label for the language under test. If the match is ambiguous, narrow the scope.

## Where to look in the code

| Question | Implementation | Tests |
|---|---|---|
| What makes an element definition valid? | [Catalog](../src/core/catalog.py) | [Catalog tests](../tests/test_catalog.py) |
| How do I control the browser window? | [Browser settings](../src/core/browser_settings.py) | [Settings tests](../tests/test_browser_settings.py) |
| How do I reuse steps and inspect results? | [Flows](../src/core/flows.py) and [reports](../src/core/report.py) | [Flow and report tests](../tests/test_flows_report.py) |

## Reproduce the regression suite

From the repository root, activate a Python 3.12 virtual environment and install the test dependencies.

```sh
python -m pip install pytest -r requirements-all.txt -r requirements-smart.txt
python -m playwright install chromium
```

Point both engines at the same Chromium executable. Choose the command for your shell.

**Bash**

```bash
export USERTEST_CHROMIUM="$(python scripts/browser_path.py)"
```

**PowerShell**

```powershell
$env:USERTEST_CHROMIUM = python scripts/browser_path.py
```

Run the suite and check the summary for skipped browser tests.

```sh
python -m pytest -q -rs tests
```

## Limits

Studio stores project history on the local machine. Use version control to share reviewed JSON files. Keep run artifacts private because they can include submitted values and page content.

The demo works without Gemini. Optional AI recovery can send button labels and a description to an external service. Use suggestion mode to review candidates before acting. See the [Vietnamese guide](../STUDIO.md) for the conditions for automatic clicks.
