"""Exercise the isolated study view against local fixtures only."""
from pathlib import Path

from test_ui_smoke import _playwright_browser


def test_mobile_question_guard_and_submission():
    bridge = (Path(__file__).resolve().parents[1] / "packaging/mobile/turbosparx-mobile-bridge.js").read_text()
    adapter = bridge[bridge.index("function questionStep("):bridge.index("async function solveLocal(")]
    with _playwright_browser() as browser:
        page = browser.new_page()
        fixture = """<main><section data-testid="question">What is 7 + 8?</section>
        <input type="number"><button onclick="window.sent++">Submit answer</button></main>"""
        page.route("**/*", lambda route: route.fulfill(content_type="text/html", body=fixture))
        for origin in ("https://example.org", "https://maths.sparx-learning.com"):
            page.goto(origin)
            page.evaluate("() => {window.sent=0; window.step=" + adapter + "}")
            question = page.evaluate("step({})")
            if origin.endswith("example.org"):
                assert question is None
                continue
            assert question == {"question": "What is 7 + 8?"}
            job = {**question, "answer": "15"}
            assert page.evaluate("j=>step(j)", {**job, "answer": "invalid"}) is None
            assert page.evaluate("j=>step(j)", job) == "filled"
            assert page.evaluate("j=>step(j)", {**job, "submit": True, "question": "changed"}) is None
            assert page.evaluate("window.sent") == 0
            assert page.evaluate("j=>step(j)", {**job, "submit": True}) == "submitted"
            assert page.evaluate("window.sent") == 1
            page.evaluate("document.querySelector('input').value=''; document.querySelector('section').innerHTML+=' <canvas></canvas>'")
            assert page.evaluate("step({})") is None


def test_mobile_session_without_saved_hotkeys():
    bridge = Path(__file__).resolve().parents[1] / "packaging/mobile/turbosparx-mobile-bridge.js"
    with _playwright_browser() as browser:
        page = browser.new_page()
        page.route("**/*", lambda route: route.fulfill(content_type="text/html", body="<main></main>"))
        page.goto("https://example.org")
        page.evaluate("""() => {
            window.commands = [];
            window.TurboSparxMobile = {getPlatform: () => 'android', session: op => commands.push(op)};
            localStorage.setItem('ts_mobile_store_v1', JSON.stringify({profiles:{}, onboarding_complete:true}));
        }""")
        page.add_script_tag(path=str(bridge))
        page.evaluate("TurboSparxMobileApi.startSession()")
        assert page.evaluate("commands") == ["open"]
        page.evaluate("tsSessionResult('closed')")
        page.wait_for_timeout(1500)
        assert page.evaluate("commands") == ["open"]
