#!/usr/bin/env python3
"""
scripts/safari_heb.py

Reusable macOS Safari Browser Adapter for H-E-B (`heb.com`).
Uses AppleScript (`osascript`) + `AllowJavaScriptFromAppleEvents` to:
  1. Open a temporary Safari tab (keeping all existing tabs intact and restoring focus).
  2. Navigate to an H-E-B URL and wait for Imperva Anti-Bot challenge clearance & __NEXT_DATA__ readiness.
  3. Extract __NEXT_DATA__, rendered HTML, and localStorage `reese84` metadata.
  4. Cleanly close the temporary tab on exit.

Provides clear errors and a `macos-computer-use-kit` escalation hook if interactive
CAPTCHA/2FA verification or Apple Events JS permissions block execution.
"""

import json
import logging
import os
import re
import shutil
import subprocess
import sys
import time
from typing import Any, Dict, Optional

logger = logging.getLogger("safari_heb")

WAF_SIGNATURES = (
    "pardon our interruption",
    "_incapsula_resource",
    "incapsula incident id",
    "request unsuccessful. incapsula",
    "access denied",
)


class SafariHEBError(Exception):
    """Base exception for Safari H-E-B automation failures."""


class SafariAutomationUnavailableError(SafariHEBError):
    """Raised when Safari automation is unavailable (non-macOS, disabled, or JS permission off)."""


class SafariWAFChallengeError(SafariHEBError):
    """Raised when Imperva/WAF challenge did not clear within timeout in Safari."""


def has_computer_use_kit() -> bool:
    """Returns True if `uvx` is installed so `macos-computer-use-kit` can be invoked for interactive escalation."""
    return shutil.which("uvx") is not None


def computer_use_escalation_hint(url: str) -> str:
    """Returns an actionable escalation hint referencing macos-computer-use-kit when available."""
    if has_computer_use_kit():
        return (
            f"Interactive verification required for {url}. "
            "Escalate with `uvx macos-computer-use-kit` (e.g. `uvx macos-computer-use-kit app open-url` / `ax`) "
            "or complete the challenge directly in Safari."
        )
    return (
        f"Interactive verification required for {url}. "
        "Open the URL directly in Safari to complete verification."
    )


def is_safari_available() -> bool:
    """
    Returns True if running on macOS with `osascript` available and Safari fallback enabled.
    Can be disabled via `HEB_DISABLE_SAFARI_FALLBACK=true` (useful for CI/tests).
    """
    if os.environ.get("HEB_DISABLE_SAFARI_FALLBACK", "false").strip().lower() in ("1", "true", "yes"):
        return False
    if sys.platform != "darwin":
        return False
    return shutil.which("osascript") is not None


def _is_waf_html(html: str, title: str = "") -> bool:
    """Checks whether HTML or title contains Imperva Anti-Bot challenge markers (ignoring normal telemetry on valid __NEXT_DATA__ pages)."""
    low_html = (html or "").lower()
    low_title = (title or "").lower()
    has_next_data = "__next_data__" in low_html
    if "pardon our interruption" in low_html or "pardon our interruption" in low_title:
        return True
    if "request unsuccessful. incapsula" in low_html or "incapsula incident id" in low_html:
        return True
    if "access denied" in low_title and not has_next_data:
        return True
    if not has_next_data and ("_incapsula_resource" in low_html or '"errorcode"' in low_html):
        return True
    if not has_next_data and "errorcode" in low_html and "heb.com" not in low_title:
        return True
    return False


def _run_osascript(script: str, args: Optional[list] = None, timeout: float = 20.0) -> subprocess.CompletedProcess:
    """Executes an AppleScript cleanly via stdin (`osascript -`) with positional argv."""
    cmd = ["osascript", "-"]
    if args:
        cmd.extend(str(a) for a in args)
    return subprocess.run(
        cmd,
        input=script,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _open_temp_tab(url: str) -> Dict[str, Any]:
    """
    Opens a temporary Safari tab for `url`, preserving all existing windows/tabs.
    Returns metadata needed to inspect and later close ONLY this temporary tab.
    """
    script = """
on run argv
    set targetUrl to item 1 of argv
    tell application "Safari"
        set createdWindow to false
        set prevTabIndex to 1
        if (count of windows) is 0 then
            make new document with properties {URL:targetUrl}
            set createdWindow to true
            set winId to id of front window
            set tabIndex to 1
        else
            set targetWin to front window
            set winId to id of targetWin
            try
                set prevTabIndex to index of current tab of targetWin
            on error
                set prevTabIndex to 1
            end try
            tell targetWin
                set newTab to make new tab with properties {URL:targetUrl}
                set tabIndex to index of newTab
            end tell
        end if
        return (winId as string) & "|" & (tabIndex as string) & "|" & (prevTabIndex as string) & "|" & (createdWindow as string)
    end tell
end run
"""
    res = _run_osascript(script, args=[url], timeout=15.0)
    if res.returncode != 0:
        raise SafariAutomationUnavailableError(
            f"Failed to open temporary Safari tab for {url}: {res.stderr.strip()}"
        )
    parts = res.stdout.strip().split("|")
    if len(parts) != 4:
        raise SafariAutomationUnavailableError(f"Unexpected Safari tab metadata: {res.stdout.strip()}")
    return {
        "window_id": int(parts[0]),
        "tab_index": int(parts[1]),
        "prev_tab_index": int(parts[2]),
        "created_window": parts[3].strip().lower() == "true",
    }


def _close_temp_tab(tab_meta: Dict[str, Any]) -> None:
    """Closes ONLY the temporary Safari tab (or temporary window if created) and restores focus."""
    script = """
on run argv
    set winId to (item 1 of argv) as integer
    set tabIdx to (item 2 of argv) as integer
    set prevIdx to (item 3 of argv) as integer
    set createdWin to (item 4 of argv) is "true"
    tell application "Safari"
        try
            set targetWin to (first window whose id is winId)
            if createdWin then
                close targetWin
            else
                if (count of tabs of targetWin) >= tabIdx then
                    close tab tabIdx of targetWin
                end if
                if (count of tabs of targetWin) >= prevIdx and prevIdx > 0 then
                    set current tab of targetWin to tab prevIdx of targetWin
                end if
            end if
        end try
    end tell
end run
"""
    try:
        _run_osascript(
            script,
            args=[
                tab_meta["window_id"],
                tab_meta["tab_index"],
                tab_meta["prev_tab_index"],
                "true" if tab_meta["created_window"] else "false",
            ],
            timeout=10.0,
        )
    except Exception as ex:
        logger.debug(f"Temporary Safari tab cleanup note: {ex}")


def _read_tab_via_js(tab_meta: Dict[str, Any]) -> Dict[str, Any]:
    """
    Reads readyState, title, URL, window.__NEXT_DATA__, localStorage.reese84, and outerHTML
    from the target Safari tab via `do JavaScript`.
    """
    js_payload = """
(function() {
    var nextEl = document.getElementById('__NEXT_DATA__');
    var nextText = nextEl ? nextEl.textContent : (window.__NEXT_DATA__ ? JSON.stringify(window.__NEXT_DATA__) : null);
    var reese = null;
    try { reese = window.localStorage ? window.localStorage.getItem('reese84') : null; } catch (e) {}
    return JSON.stringify({
        readyState: document.readyState || '',
        url: window.location ? window.location.href : '',
        title: document.title || '',
        hasNextData: !!nextText,
        nextDataText: nextText,
        reese84LocalStorage: reese,
        bodySnippet: (document.body && document.body.innerText) ? document.body.innerText.slice(0, 800) : ''
    });
})();
""".strip()

    script = """
on run argv
    set winId to (item 1 of argv) as integer
    set tabIdx to (item 2 of argv) as integer
    set jsCode to item 3 of argv
    tell application "Safari"
        set targetWin to (first window whose id is winId)
        set targetTab to tab tabIdx of targetWin
        return do JavaScript jsCode in targetTab
    end tell
end run
"""
    res = _run_osascript(script, args=[tab_meta["window_id"], tab_meta["tab_index"], js_payload], timeout=15.0)
    if res.returncode != 0:
        err = res.stderr.strip()
        if "Allow JavaScript from Apple Events" in err or "JavaScript" in err:
            raise PermissionError(err)
        raise SafariHEBError(f"Safari JS inspection error: {err}")
    raw = res.stdout.strip()
    if not raw:
        return {}
    return json.loads(raw)


def _read_tab_source(tab_meta: Dict[str, Any]) -> Dict[str, Any]:
    """Reads URL and raw HTML source from the target Safari tab without requiring JS Apple Events."""
    script = """
on run argv
    set winId to (item 1 of argv) as integer
    set tabIdx to (item 2 of argv) as integer
    tell application "Safari"
        set targetWin to (first window whose id is winId)
        set targetTab to tab tabIdx of targetWin
        set tabUrl to URL of targetTab
        set tabName to name of targetTab
        set tabSrc to source of targetTab
        return tabUrl & "|||SAFARI_SPLIT|||" & tabName & "|||SAFARI_SPLIT|||" & tabSrc
    end tell
end run
"""
    res = _run_osascript(script, args=[tab_meta["window_id"], tab_meta["tab_index"]], timeout=15.0)
    if res.returncode != 0:
        raise SafariHEBError(f"Safari source read error: {res.stderr.strip()}")
    parts = res.stdout.split("|||SAFARI_SPLIT|||", 2)
    tab_url = parts[0].strip() if len(parts) > 0 else ""
    tab_title = parts[1].strip() if len(parts) > 1 else ""
    html = parts[2] if len(parts) > 2 else ""
    next_data_text = None
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html, re.DOTALL)
    if m:
        next_data_text = m.group(1)
    return {
        "readyState": "complete" if html else "loading",
        "url": tab_url,
        "title": tab_title,
        "hasNextData": bool(next_data_text),
        "nextDataText": next_data_text,
        "reese84LocalStorage": None,
        "html": html,
        "bodySnippet": html[:800],
    }


def fetch_page_via_safari(
    url: str,
    wait_for_next_data: bool = True,
    timeout_seconds: float = 20.0,
    poll_interval: float = 1.0,
) -> Dict[str, Any]:
    """
    Opens `url` in a temporary Safari tab, waits for Imperva clearance (and __NEXT_DATA__ if requested),
    extracts __NEXT_DATA__ / HTML / localStorage `reese84`, and cleanly closes the temporary tab.

    Raises:
        SafariAutomationUnavailableError: if Safari/osascript is unavailable or disabled.
        SafariWAFChallengeError: if Imperva challenge did not clear within timeout_seconds.
    """
    if not is_safari_available():
        raise SafariAutomationUnavailableError(
            "Safari automation is unavailable (non-macOS, missing osascript, or HEB_DISABLE_SAFARI_FALLBACK=true)."
        )

    logger.info(f"Opening temporary Safari tab for H-E-B URL: {url}")
    tab_meta = _open_temp_tab(url)
    use_js = True
    deadline = time.time() + max(timeout_seconds, 3.0)
    last_snapshot: Dict[str, Any] = {}
    last_waf_detected = False

    try:
        # Initial brief settle so Safari initiates navigation
        time.sleep(min(1.5, poll_interval))

        while time.time() < deadline:
            snapshot: Dict[str, Any] = {}
            if use_js:
                try:
                    snapshot = _read_tab_via_js(tab_meta)
                except PermissionError as perm_err:
                    logger.warning(
                        f"Safari 'Allow JavaScript from Apple Events' disabled ({perm_err}); "
                        "falling back to AppleScript `source of tab`."
                    )
                    use_js = False
                    snapshot = _read_tab_source(tab_meta)
                except Exception as js_err:
                    logger.debug(f"Safari JS poll retry note: {js_err}")
                    time.sleep(poll_interval)
                    continue
            else:
                try:
                    snapshot = _read_tab_source(tab_meta)
                except Exception as src_err:
                    logger.debug(f"Safari source poll retry note: {src_err}")
                    time.sleep(poll_interval)
                    continue

            last_snapshot = snapshot
            ready = snapshot.get("readyState") == "complete"
            title = snapshot.get("title") or ""
            snippet = snapshot.get("bodySnippet") or snapshot.get("html") or ""
            has_next = bool(snapshot.get("hasNextData"))
            waf_hit = _is_waf_html(snippet, title)
            last_waf_detected = waf_hit

            if waf_hit:
                logger.debug("Safari tab currently displaying Imperva challenge; waiting for auto-clearance...")
                time.sleep(poll_interval)
                continue

            if ready and (has_next or not wait_for_next_data):
                # Ensure we also have HTML (synthesize minimal __NEXT_DATA__ script tag if read via JS)
                html = snapshot.get("html")
                next_text = snapshot.get("nextDataText")
                if not html:
                    if next_text:
                        html = f'<html><head><title>{title}</title></head><body><script id="__NEXT_DATA__" type="application/json">{next_text}</script></body></html>'
                    else:
                        try:
                            src_snap = _read_tab_source(tab_meta)
                            html = src_snap.get("html", "")
                            if not next_text and src_snap.get("nextDataText"):
                                next_text = src_snap["nextDataText"]
                        except Exception:
                            html = ""

                parsed_next_data = None
                if next_text:
                    try:
                        parsed_next_data = json.loads(next_text)
                    except Exception:
                        parsed_next_data = None

                logger.info(
                    f"Safari fetch succeeded for {url} (title='{title}', has_next_data={bool(parsed_next_data)}, "
                    f"reese84_ls={bool(snapshot.get('reese84LocalStorage'))})"
                )
                return {
                    "success": True,
                    "url": snapshot.get("url") or url,
                    "title": title,
                    "html": html or "",
                    "next_data": parsed_next_data,
                    "reese84_local_storage": snapshot.get("reese84LocalStorage"),
                    "used_javascript": use_js,
                }

            time.sleep(poll_interval)

        # Timed out
        hint = computer_use_escalation_hint(url)
        if last_waf_detected:
            raise SafariWAFChallengeError(
                f"Imperva Anti-Bot WAF challenge did not clear in Safari for {url} within {timeout_seconds}s. {hint}"
            )
        raise SafariWAFChallengeError(
            f"Timed out waiting for H-E-B page readiness (__NEXT_DATA__) in Safari for {url} "
            f"(last title='{last_snapshot.get('title', '')}', readyState='{last_snapshot.get('readyState', '')}'). {hint}"
        )
    finally:
        _close_temp_tab(tab_meta)


def refresh_heb_in_safari(
    target_url: str = "https://www.heb.com/search?q=milk",
    timeout_seconds: float = 20.0,
) -> Dict[str, Any]:
    """
    Navigates a temporary Safari tab to an SSR H-E-B page so Safari clears any Imperva challenge
    and writes a fresh `reese84` token to disk / localStorage.
    """
    result = fetch_page_via_safari(
        url=target_url,
        wait_for_next_data=True,
        timeout_seconds=timeout_seconds,
    )
    # Give Safari a short moment to flush Cookies.binarycookies to disk
    time.sleep(0.8)
    return result
