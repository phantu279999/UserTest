"""Opt-in inference for QA. Model responses are data only."""

import hashlib, json, os
from difflib import SequenceMatcher
from urllib.request import Request, urlopen

CACHE = {}
STATS = dict(calls=0, hits=0)


def provider():
    return os.getenv("USERTEST_AI_PROVIDER", "gemini").lower()


def ask(prompt, image=None):
    p = provider()
    key = hashlib.sha256(p.encode() + prompt.encode() + (image or b"")).digest()
    if key in CACHE:
        STATS["hits"] += 1
        return CACHE[key]
    if STATS["calls"] >= int(os.getenv("USERTEST_AI_LIMIT", "10")):
        raise ValueError("AI call limit")
    STATS["calls"] += 1
    if image and p != "gemini":
        raise ValueError("Vision requires Gemini")
    if p == "gemini":
        from google import genai
        from google.genai import types

        contents = (
            [prompt, types.Part.from_bytes(data=image, mime_type="image/png")]
            if image
            else prompt
        )
        with genai.Client(
            api_key=os.environ["GEMINI_API_KEY"], http_options={"timeout": 15000}
        ) as client:
            text = client.models.generate_content(
                model=os.environ["GEMINI_MODEL"], contents=contents
            ).text
    elif p == "openai":
        from openai import OpenAI

        with OpenAI(timeout=15, max_retries=0) as client:
            text = client.responses.create(
                model=os.environ["OPENAI_MODEL"], input=prompt
            ).output_text
    elif p == "anthropic":
        from anthropic import Anthropic

        with Anthropic(timeout=15, max_retries=0) as client:
            text = (
                client.messages.create(
                    model=os.environ["ANTHROPIC_MODEL"],
                    max_tokens=600,
                    messages=[{"role": "user", "content": prompt}],
                )
                .content[0]
                .text
            )
    elif p == "ollama":
        body = json.dumps(
            dict(model=os.environ["OLLAMA_MODEL"], prompt=prompt, stream=False)
        ).encode()
        with urlopen(
            Request(
                "http://127.0.0.1:11434/api/generate",
                body,
                {"Content-Type": "application/json"},
            ),
            timeout=30,
        ) as response:
            text = json.load(response)["response"]
    else:
        raise ValueError("Unknown AI provider")
    CACHE[key] = text.strip()
    return CACHE[key]


def fingerprint(root, spec, events):
    fp = spec.get("fingerprint", {})
    if not fp.get("tag") or not fp.get("label"):
        return
    loc = root.locator("button,input,textarea,select,a,[role],[contenteditable]")
    ranks = []
    for i, row in enumerate(loc.evaluate_all("""els=>els.slice(0,120).map(e=>({
        tag:e.localName,role:e.getAttribute('role')||'',label:(e.getAttribute('aria-label')||e.placeholder||e.innerText||'').trim().slice(0,100),
        parent:e.parentElement?.localName||'',type:e.getAttribute('type')||''}))""")):
        if (
            row["tag"] != fp["tag"]
            or row["role"] != fp.get("role", "")
            or row["type"] != fp.get("type", "")
        ):
            continue
        score = round(
            35
            + 10 * (row["parent"] == fp.get("parent"))
            + 55
            * SequenceMatcher(
                None, row["label"].casefold(), fp["label"].casefold()
            ).ratio()
        )
        ranks.append((score, i, row))
    if not ranks:
        return
    ranks.sort(reverse=True)
    score, i, row = ranks[0]
    if score < 70 or (len(ranks) > 1 and score - ranks[1][0] < 12):
        return
    candidate = loc.nth(i)
    if not candidate.is_visible():
        return
    from src.adapters.lookup import stable_selector

    selector = stable_selector(root, candidate)
    if not selector:
        return
    automatic = (
        score == 100
        and row["label"] == fp["label"]
        and not spec.get("role")
        and spec.get("trust_fingerprint") is True
    )
    if events is not None:
        events.append(
            dict(
                key=spec["key"],
                source="Fingerprint",
                score=score,
                decision="matched" if automatic else "review",
                selector=selector,
                name=row["label"],
            )
        )
    if automatic:
        return root.locator(selector), "fingerprint"
