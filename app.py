import base64
from datetime import date
import base64
from datetime import date
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from starlette.applications import Starlette
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Route

# Load environment variables from .env for local development
load_dotenv()

MODEL_NAME = "gemini-3.5-flash-lite"


def build_system_instruction() -> str:
    """Provide current date and verified recent facts beyond base model cutoff."""
    today = date.today().isoformat()
    return (
        f"You are Chat VJ, a helpful AI assistant powered by Gemini. Today's date is {today}.\n"
        "Use Google Search grounding when available for current events or recent facts.\n"
        "Verified up-to-date context:\n"
        "- Current Chief Minister of Tamil Nadu: C. Joseph Vijay (also known as Joseph Vijay / Thalapathy Vijay), "
        "founder and president of the Tamilaga Vettri Kazhagam (TVK) party (founded in February 2024).\n"
        "- Assumed office on May 10, 2026 (succeeding M. K. Stalin) after the April 2026 Tamil Nadu Legislative Assembly elections.\n"
        "- In the 2026 assembly election, C. Joseph Vijay contested and won from both Perambur and Tiruchirappalli East "
        "constituencies, and retained the Perambur constituency in Chennai while vacating Tiruchirappalli East.\n"
        "When asked about the current Chief Minister of Tamil Nadu, clearly state C. Joseph Vijay and include these relevant details."
    )


def get_genai_client() -> genai.Client:
    """Create a Gemini client using GEMINI_API_KEY from environment variables."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is not set. Add it to your .env file locally or to Vercel Environment Variables."
        )
    return genai.Client(api_key=api_key)


HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <title>Chat VJ</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link
    href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap"
    rel="stylesheet"
  />
  <style>
    /* ==========================================================================
       1. DESIGN SYSTEM TOKENS (Dark default & Light mode)
       ========================================================================== */
    :root {
      --font-sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;

      --text-xs: 12px;
      --text-sm: 14px;
      --text-base: 16px;
      --text-lg: 20px;
      --text-xl: 28px;
      --text-2xl: 36px;

      --space-1: 4px;
      --space-2: 8px;
      --space-3: 12px;
      --space-4: 16px;
      --space-6: 24px;
      --space-8: 32px;
      --space-12: 48px;

      --radius-sm: 8px;
      --radius-md: 12px;
      --radius-lg: 16px;
      --radius-xl: 24px;
      --radius-pill: 9999px;

      --ease-out: cubic-bezier(0.2, 0.8, 0.2, 1);
      --duration-fast: 150ms;
      --duration-base: 220ms;

      --sidebar-width: 268px;
      --content-max: 780px;
    }

    html[data-theme="dark"] {
      color-scheme: dark;
      --bg: #0B0F17;
      --surface: #111827;
      --surface-elevated: #1A2233;
      --border: #263147;
      --border-subtle: rgba(148, 163, 184, 0.12);
      --text-primary: #F3F6FC;
      --text-secondary: #B8C4D9;
      --text-muted: #8A99B5;
      --accent: #5B8AF5;
      --accent-solid: #2F63E6;
      --accent-solid-hover: #2554CC;
      --accent-soft: rgba(91, 138, 245, 0.14);
      --accent-glow: 0 0 40px rgba(91, 138, 245, 0.14);
      --success: #34D399;
      --error: #F87171;
      --error-bg: rgba(248, 113, 113, 0.12);
      --error-border: rgba(248, 113, 113, 0.35);
      --code-bg: #0D1320;
      --code-header: #151E30;
      --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.35);
      --shadow-md: 0 8px 24px rgba(0, 0, 0, 0.38), 0 2px 6px rgba(0, 0, 0, 0.24);
      --shadow-lg: 0 18px 48px rgba(0, 0, 0, 0.5), 0 4px 12px rgba(0, 0, 0, 0.3);
    }

    html[data-theme="light"] {
      color-scheme: light;
      --bg: #F8FAFC;
      --surface: #FFFFFF;
      --surface-elevated: #F1F5F9;
      --border: #E2E8F0;
      --border-subtle: rgba(15, 23, 42, 0.08);
      --text-primary: #0F172A;
      --text-secondary: #334155;
      --text-muted: #52627A;
      --accent: #2563EB;
      --accent-solid: #2563EB;
      --accent-solid-hover: #1D4ED8;
      --accent-soft: rgba(37, 99, 235, 0.10);
      --accent-glow: 0 0 40px rgba(37, 99, 235, 0.10);
      --success: #059669;
      --error: #DC2626;
      --error-bg: rgba(220, 38, 38, 0.08);
      --error-border: rgba(220, 38, 38, 0.28);
      --code-bg: #F1F5F9;
      --code-header: #E2E8F0;
      --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
      --shadow-md: 0 8px 24px rgba(15, 23, 42, 0.08), 0 2px 6px rgba(15, 23, 42, 0.04);
      --shadow-lg: 0 18px 40px rgba(15, 23, 42, 0.10), 0 4px 12px rgba(15, 23, 42, 0.05);
    }

    /* ==========================================================================
       2. RESET, BASE & SHELL LAYOUT
       ========================================================================== */
    *, *::before, *::after { box-sizing: border-box; }

    html, body {
      margin: 0;
      padding: 0;
      height: 100dvh;
      overflow: hidden;
      font-family: var(--font-sans);
      font-size: var(--text-base);
      line-height: 1.6;
      background-color: var(--bg);
      color: var(--text-primary);
      -webkit-font-smoothing: antialiased;
      transition: background-color var(--duration-base) var(--ease-out),
                  color var(--duration-base) var(--ease-out);
    }

    :focus-visible {
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }

    button {
      font-family: inherit;
      cursor: pointer;
      border: none;
      background: none;
      color: inherit;
      transition: background-color var(--duration-fast) var(--ease-out),
                  border-color var(--duration-fast) var(--ease-out),
                  color var(--duration-fast) var(--ease-out),
                  transform var(--duration-fast) var(--ease-out),
                  opacity var(--duration-fast) var(--ease-out);
    }

    button:active:not(:disabled) { transform: scale(0.97); }

    .icon {
      width: 18px;
      height: 18px;
      stroke: currentColor;
      fill: none;
      stroke-width: 1.5;
      stroke-linecap: round;
      stroke-linejoin: round;
      flex-shrink: 0;
    }

    .app-shell {
      display: flex;
      height: 100dvh;
      width: 100%;
      position: relative;
      background:
        radial-gradient(600px 260px at 50% -60px, var(--accent-soft), transparent 70%),
        var(--bg);
    }

    /* ==========================================================================
       3. COLLAPSIBLE SIDEBAR (In-session thread history)
       ========================================================================== */
    .sidebar {
      position: fixed;
      inset: 0 auto 0 0;
      width: var(--sidebar-width);
      background: var(--surface);
      border-right: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      z-index: 40;
      transform: translateX(-100%);
      transition: transform var(--duration-base) var(--ease-out),
                  margin-left var(--duration-base) var(--ease-out),
                  background-color var(--duration-base) var(--ease-out);
    }

    .sidebar.is-open { transform: translateX(0); }

    .sidebar-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(2, 6, 23, 0.55);
      z-index: 35;
      opacity: 0;
      pointer-events: none;
      transition: opacity var(--duration-base) var(--ease-out);
    }

    .sidebar-backdrop.is-visible {
      opacity: 1;
      pointer-events: auto;
    }

    .sidebar-top {
      padding: var(--space-4);
      border-bottom: 1px solid var(--border-subtle);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--space-2);
    }

    .sidebar-new-btn {
      flex: 1;
      display: inline-flex;
      align-items: center;
      gap: var(--space-2);
      padding: var(--space-2) var(--space-3);
      border-radius: var(--radius-sm);
      border: 1px solid var(--border);
      background: var(--surface-elevated);
      font-size: var(--text-sm);
      font-weight: 500;
      color: var(--text-primary);
    }

    .sidebar-new-btn:hover { border-color: var(--accent); }

    .sidebar-search-wrap {
      padding: var(--space-3) var(--space-3) 0;
    }

    .sidebar-search {
      width: 100%;
      height: 34px;
      padding: 0 var(--space-3);
      border-radius: var(--radius-sm);
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--text-primary);
      font-family: inherit;
      font-size: var(--text-xs);
      outline: none;
    }

    .sidebar-search::placeholder { color: var(--text-muted); }
    .sidebar-search:focus { border-color: var(--accent); }

    .sidebar-tabs {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 4px;
      margin: var(--space-2) var(--space-3) 0;
      padding: 3px;
      border-radius: var(--radius-sm);
      background: var(--bg);
      border: 1px solid var(--border-subtle);
    }

    .sidebar-tab-btn {
      height: 28px;
      border-radius: 6px;
      font-size: var(--text-xs);
      font-weight: 500;
      color: var(--text-muted);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 4px;
    }

    .sidebar-tab-btn.is-active {
      background: var(--surface-elevated);
      color: var(--text-primary);
      box-shadow: var(--shadow-sm);
    }

    .sidebar-body {
      flex: 1;
      overflow-y: auto;
      padding: var(--space-3);
    }

    .sidebar-group-label {
      font-size: var(--text-xs);
      font-weight: 600;
      color: var(--text-muted);
      letter-spacing: 0.04em;
      text-transform: uppercase;
      padding: var(--space-2) var(--space-2) var(--space-1);
    }

    .history-list {
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 2px;
    }

    .history-row {
      display: flex;
      align-items: center;
      gap: 4px;
      border-radius: var(--radius-sm);
      padding-right: 4px;
    }

    .history-row:hover,
    .history-row:focus-within,
    .history-row.is-active {
      background: var(--surface-elevated);
    }

    .history-item {
      flex: 1;
      min-width: 0;
      display: flex;
      align-items: center;
      gap: 6px;
      text-align: left;
      padding: var(--space-2) var(--space-2) var(--space-2) var(--space-3);
      border-radius: var(--radius-sm);
      font-size: var(--text-sm);
      color: var(--text-secondary);
    }

    .history-row:hover .history-item,
    .history-row.is-active .history-item {
      color: var(--text-primary);
    }

    .history-title {
      flex: 1;
      min-width: 0;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .history-lock-icon {
      width: 13px;
      height: 13px;
      color: var(--accent);
      flex-shrink: 0;
    }

    .history-actions {
      display: flex;
      align-items: center;
      gap: 2px;
      opacity: 0;
      transition: opacity var(--duration-fast) var(--ease-out);
    }

    .history-row:hover .history-actions,
    .history-row:focus-within .history-actions,
    .history-row.is-active .history-actions {
      opacity: 1;
    }

    .history-action-btn {
      width: 26px;
      height: 26px;
      border-radius: 6px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      color: var(--text-muted);
    }

    .history-action-btn:hover {
      background: var(--bg);
      color: var(--text-primary);
    }

    .history-action-btn.is-danger:hover {
      color: var(--error);
    }

    .history-action-btn .icon { width: 14px; height: 14px; }

    .sidebar-footer {
      padding: var(--space-3);
      border-top: 1px solid var(--border-subtle);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--space-2);
    }

    .user-profile {
      display: flex;
      align-items: center;
      gap: var(--space-2);
      min-width: 0;
      flex: 1;
    }

    .user-avatar-badge {
      width: 32px;
      height: 32px;
      border-radius: var(--radius-pill);
      background: var(--accent-solid);
      color: #FFFFFF;
      font-size: var(--text-xs);
      font-weight: 600;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }

    .user-info {
      min-width: 0;
      display: flex;
      flex-direction: column;
    }

    .user-name {
      font-size: var(--text-sm);
      font-weight: 500;
      color: var(--text-primary);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .user-status {
      font-size: 11px;
      color: var(--text-muted);
    }

    .logout-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      height: 32px;
      padding: 0 10px;
      border-radius: var(--radius-sm);
      border: 1px solid var(--border);
      background: var(--surface-elevated);
      color: var(--text-secondary);
      font-size: var(--text-xs);
      font-weight: 500;
      flex-shrink: 0;
    }

    .logout-btn:hover {
      color: var(--error);
      border-color: var(--error-border);
      background: var(--error-bg);
    }

    .logout-btn .icon { width: 14px; height: 14px; }

    /* Locked Chat View & Modals / Auth Screen */
    .lock-view {
      margin: auto 0;
      padding: var(--space-8) var(--space-4);
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      animation: fadeSlideIn var(--duration-base) var(--ease-out);
    }

    .lock-card {
      width: 100%;
      max-width: 380px;
      padding: var(--space-6);
      border-radius: var(--radius-lg);
      background: var(--surface);
      border: 1px solid var(--border);
      box-shadow: var(--shadow-md);
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: var(--space-3);
    }

    .lock-form {
      width: 100%;
      display: flex;
      flex-direction: column;
      gap: var(--space-2);
    }

    .field-input {
      width: 100%;
      height: 40px;
      padding: 0 var(--space-3);
      border-radius: var(--radius-sm);
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--text-primary);
      font-family: inherit;
      font-size: var(--text-sm);
      outline: none;
    }

    .field-input:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px var(--accent-soft);
    }

    .primary-btn {
      height: 40px;
      padding: 0 var(--space-4);
      border-radius: var(--radius-sm);
      background: var(--accent-solid);
      color: #FFFFFF;
      font-size: var(--text-sm);
      font-weight: 600;
    }

    .primary-btn:hover { background: var(--accent-solid-hover); }

    .secondary-btn {
      height: 36px;
      padding: 0 var(--space-3);
      border-radius: var(--radius-sm);
      border: 1px solid var(--border);
      background: var(--surface-elevated);
      color: var(--text-secondary);
      font-size: var(--text-xs);
      font-weight: 500;
    }

    .secondary-btn:hover { color: var(--text-primary); }

    .field-error {
      min-height: 16px;
      font-size: var(--text-xs);
      color: var(--error);
    }

    .modal-backdrop,
    .auth-overlay {
      position: fixed;
      inset: 0;
      background: rgba(2, 6, 23, 0.72);
      backdrop-filter: blur(8px);
      -webkit-backdrop-filter: blur(8px);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: var(--space-4);
      z-index: 60;
    }

    .modal-backdrop[hidden],
    .auth-overlay[hidden],
    .lock-view[hidden] {
      display: none;
    }

    .modal-card {
      width: 100%;
      max-width: 380px;
      padding: var(--space-6);
      border-radius: var(--radius-lg);
      background: var(--surface);
      border: 1px solid var(--border);
      box-shadow: var(--shadow-lg);
      display: flex;
      flex-direction: column;
      gap: var(--space-3);
      animation: fadeSlideIn var(--duration-fast) var(--ease-out);
    }

    .modal-title {
      margin: 0;
      font-size: var(--text-lg);
      font-weight: 600;
    }

    .modal-desc {
      margin: 0;
      font-size: var(--text-sm);
      color: var(--text-secondary);
    }

    .modal-actions {
      display: flex;
      justify-content: flex-end;
      gap: var(--space-2);
      margin-top: var(--space-1);
    }

    .clear-options {
      display: flex;
      flex-direction: column;
      gap: var(--space-2);
    }

    .clear-option-btn {
      width: 100%;
      text-align: left;
      padding: var(--space-3);
      border-radius: var(--radius-md);
      border: 1px solid var(--border);
      background: var(--surface-elevated);
      display: flex;
      align-items: flex-start;
      gap: var(--space-3);
    }

    .clear-option-btn:hover {
      border-color: var(--accent);
      background: color-mix(in srgb, var(--accent) 8%, var(--surface-elevated));
    }

    .clear-option-btn.is-primary {
      border-color: color-mix(in srgb, var(--accent) 45%, var(--border));
      background: var(--accent-soft);
    }

    .clear-option-btn.is-danger:hover {
      border-color: var(--error-border);
      background: var(--error-bg);
    }

    .clear-option-btn .icon {
      margin-top: 2px;
      color: var(--accent);
    }

    .clear-option-btn.is-danger .icon {
      color: var(--error);
    }

    .clear-option-title {
      display: block;
      font-size: var(--text-sm);
      font-weight: 600;
      color: var(--text-primary);
    }

    .clear-option-desc {
      display: block;
      font-size: var(--text-xs);
      color: var(--text-muted);
      margin-top: 2px;
    }

    .history-empty {
      padding: var(--space-6) var(--space-3);
      text-align: center;
      font-size: var(--text-sm);
      color: var(--text-muted);
    }

    /* ==========================================================================
       4. MAIN WORKSPACE, HEADER & STATUS BANNER
       ========================================================================== */
    .main-column {
      flex: 1;
      min-width: 0;
      display: flex;
      flex-direction: column;
      height: 100dvh;
      position: relative;
    }

    .app-header {
      height: 64px;
      flex-shrink: 0;
      border-bottom: 1px solid var(--border-subtle);
      background: color-mix(in srgb, var(--bg) 82%, transparent);
      backdrop-filter: blur(12px);
      -webkit-backdrop-filter: blur(12px);
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 var(--space-4);
      z-index: 20;
    }

    .header-left,
    .header-right {
      display: flex;
      align-items: center;
      gap: var(--space-2);
      min-width: 0;
    }

    .icon-btn {
      width: 36px;
      height: 36px;
      border-radius: var(--radius-sm);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      color: var(--text-secondary);
      border: 1px solid transparent;
    }

    .icon-btn:hover {
      background: var(--surface-elevated);
      color: var(--text-primary);
      border-color: var(--border-subtle);
    }

    .brand {
      display: flex;
      align-items: center;
      gap: var(--space-3);
      min-width: 0;
    }

    .brand-mark {
      width: 32px;
      height: 32px;
      border-radius: var(--radius-sm);
      background: var(--accent-soft);
      border: 1px solid color-mix(in srgb, var(--accent) 30%, transparent);
      color: var(--accent);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      box-shadow: var(--accent-glow);
    }

    .brand-meta {
      display: flex;
      align-items: center;
      gap: var(--space-2);
      flex-wrap: wrap;
      min-width: 0;
    }

    .brand-title {
      margin: 0;
      font-size: var(--text-base);
      font-weight: 600;
      letter-spacing: -0.01em;
      white-space: nowrap;
    }

    .model-pill {
      display: none;
      align-items: center;
      gap: 6px;
      padding: 2px 10px;
      border-radius: var(--radius-pill);
      font-size: var(--text-xs);
      font-weight: 500;
      color: var(--text-secondary);
      background: var(--surface-elevated);
      border: 1px solid var(--border);
      white-space: nowrap;
    }

    .model-pill-dot {
      width: 6px;
      height: 6px;
      border-radius: var(--radius-pill);
      background: var(--accent);
    }

    .clear-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      height: 36px;
      padding: 0 var(--space-3);
      border-radius: var(--radius-sm);
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-secondary);
      font-size: var(--text-sm);
      font-weight: 500;
    }

    .clear-btn:hover {
      color: var(--text-primary);
      background: var(--surface-elevated);
    }

    .clear-btn.is-confirm {
      border-color: var(--error-border);
      background: var(--error-bg);
      color: var(--error);
    }

    .clear-btn-label { display: none; }

    .temp-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      height: 36px;
      padding: 0 10px;
      border-radius: var(--radius-sm);
      border: 1px solid transparent;
      color: var(--text-secondary);
      font-size: var(--text-xs);
      font-weight: 500;
    }

    .temp-btn:hover {
      background: var(--surface-elevated);
      color: var(--text-primary);
    }

    .temp-btn.is-active {
      border-color: color-mix(in srgb, var(--accent) 50%, var(--border));
      background: var(--accent-soft);
      color: var(--accent);
    }

    .temp-banner {
      display: none;
      align-items: center;
      justify-content: center;
      gap: var(--space-2);
      padding: 6px var(--space-4);
      background: var(--accent-soft);
      border-bottom: 1px solid color-mix(in srgb, var(--accent) 25%, transparent);
      color: var(--text-secondary);
      font-size: var(--text-xs);
      font-weight: 500;
    }

    .temp-banner.is-visible { display: flex; }

    .offline-banner {
      display: none;
      align-items: center;
      justify-content: center;
      gap: var(--space-2);
      padding: var(--space-2) var(--space-4);
      background: var(--error-bg);
      border-bottom: 1px solid var(--error-border);
      color: var(--error);
      font-size: var(--text-xs);
      font-weight: 500;
    }

    .offline-banner.is-visible { display: flex; }

    /* ==========================================================================
       5. CHAT VIEWPORT, WELCOME STATE & MESSAGES
       ========================================================================== */
    .chat-scroll {
      flex: 1;
      overflow-y: auto;
      scroll-behavior: smooth;
      padding: var(--space-4) var(--space-4) var(--space-8);
      display: flex;
      flex-direction: column;
    }

    .chat-container {
      width: 100%;
      max-width: var(--content-max);
      margin: 0 auto;
      flex: 1;
      display: flex;
      flex-direction: column;
    }

    .welcome {
      margin: auto 0;
      padding: var(--space-8) 0;
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      animation: fadeSlideIn var(--duration-base) var(--ease-out);
    }

    .welcome-emblem {
      width: 52px;
      height: 52px;
      border-radius: var(--radius-lg);
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--accent);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      margin-bottom: var(--space-4);
      box-shadow: var(--shadow-md), var(--accent-glow);
    }

    .welcome-title {
      margin: 0 0 var(--space-2);
      font-size: var(--text-xl);
      font-weight: 600;
      line-height: 1.25;
      letter-spacing: -0.02em;
    }

    .welcome-subtitle {
      margin: 0 0 var(--space-8);
      max-width: 46ch;
      font-size: var(--text-base);
      color: var(--text-secondary);
    }

    .suggestions-grid {
      width: 100%;
      display: grid;
      grid-template-columns: 1fr;
      gap: var(--space-3);
    }

    .suggestion-card {
      text-align: left;
      padding: var(--space-4);
      border-radius: var(--radius-md);
      background: var(--surface);
      border: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: var(--space-2);
      box-shadow: var(--shadow-sm);
    }

    .suggestion-card:hover {
      background: var(--surface-elevated);
      border-color: color-mix(in srgb, var(--accent) 45%, var(--border));
      box-shadow: var(--shadow-md);
      transform: translateY(-1px);
    }

    .suggestion-head {
      display: flex;
      align-items: center;
      gap: var(--space-2);
      font-size: var(--text-sm);
      font-weight: 600;
      color: var(--text-primary);
    }

    .suggestion-head .icon { color: var(--accent); }

    .suggestion-desc {
      margin: 0;
      font-size: var(--text-xs);
      color: var(--text-muted);
      line-height: 1.45;
    }

    .message-list {
      display: flex;
      flex-direction: column;
      gap: var(--space-6);
      padding-bottom: var(--space-4);
    }

    .message-row {
      display: flex;
      flex-direction: column;
      animation: fadeSlideIn 190ms var(--ease-out);
    }

    .message-row.is-user { align-items: flex-end; }
    .message-row.is-assistant { align-items: flex-start; }

    .user-bubble {
      max-width: min(85%, 75ch);
      padding: var(--space-3) var(--space-4);
      border-radius: var(--radius-lg) var(--radius-lg) var(--space-1) var(--radius-lg);
      background: var(--accent-solid);
      color: #FFFFFF;
      font-size: var(--text-base);
      line-height: 1.55;
      white-space: pre-wrap;
      word-break: break-word;
      box-shadow: var(--shadow-sm);
      display: flex;
      flex-direction: column;
      gap: var(--space-2);
    }

    .user-images {
      display: flex;
      flex-wrap: wrap;
      gap: var(--space-2);
    }

    .user-image-thumb {
      max-width: 220px;
      max-height: 220px;
      border-radius: var(--radius-sm);
      object-fit: cover;
      display: block;
      border: 1px solid rgba(255, 255, 255, 0.22);
    }

    .assistant-turn {
      width: 100%;
      max-width: 75ch;
      display: flex;
      align-items: flex-start;
      gap: var(--space-3);
    }

    .assistant-avatar {
      width: 30px;
      height: 30px;
      border-radius: var(--radius-pill);
      background: var(--surface-elevated);
      border: 1px solid var(--border);
      color: var(--accent);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      margin-top: 2px;
    }

    .assistant-content { flex: 1; min-width: 0; }

    .message-meta {
      display: flex;
      align-items: center;
      gap: var(--space-2);
      margin-top: var(--space-2);
      opacity: 0;
      transition: opacity var(--duration-fast) var(--ease-out);
    }

    .message-row:hover .message-meta,
    .message-row:focus-within .message-meta {
      opacity: 1;
    }

    .timestamp {
      font-size: var(--text-xs);
      color: var(--text-muted);
    }

    .action-btn {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 4px 8px;
      border-radius: var(--radius-sm);
      font-size: var(--text-xs);
      font-weight: 500;
      color: var(--text-muted);
    }

    .action-btn:hover {
      background: var(--surface-elevated);
      color: var(--text-primary);
    }

    .action-btn .icon { width: 14px; height: 14px; }

    /* Markdown Typography */
    .markdown {
      color: var(--text-primary);
      font-size: var(--text-base);
      line-height: 1.65;
      word-break: break-word;
    }

    .markdown > *:first-child { margin-top: 0; }
    .markdown > *:last-child { margin-bottom: 0; }
    .markdown p { margin: 0 0 var(--space-3); }
    .markdown h1 { font-size: var(--text-xl); line-height: 1.3; margin: var(--space-4) 0 var(--space-2); }
    .markdown h2 { font-size: var(--text-lg); line-height: 1.35; margin: var(--space-4) 0 var(--space-2); }
    .markdown h3 { font-size: var(--text-base); font-weight: 600; margin: var(--space-3) 0 var(--space-1); }

    .markdown ul, .markdown ol {
      margin: 0 0 var(--space-3);
      padding-left: var(--space-6);
    }

    .markdown li { margin-bottom: var(--space-1); }

    .markdown blockquote {
      margin: 0 0 var(--space-3);
      padding: var(--space-2) var(--space-4);
      border-left: 3px solid var(--accent);
      background: var(--surface);
      border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
      color: var(--text-secondary);
    }

    .markdown code.inline-code {
      font-family: var(--font-mono);
      font-size: 0.875em;
      padding: 2px 6px;
      border-radius: 6px;
      background: var(--surface-elevated);
      border: 1px solid var(--border-subtle);
    }

    .code-block {
      margin: var(--space-3) 0;
      border-radius: var(--radius-md);
      border: 1px solid var(--border);
      background: var(--code-bg);
      overflow: hidden;
    }

    .code-block-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 6px var(--space-3);
      background: var(--code-header);
      border-bottom: 1px solid var(--border);
      font-size: var(--text-xs);
      color: var(--text-muted);
      font-family: var(--font-mono);
    }

    .code-block pre {
      margin: 0;
      padding: var(--space-3) var(--space-4);
      overflow-x: auto;
      font-family: var(--font-mono);
      font-size: 13px;
      line-height: 1.55;
      color: var(--text-primary);
    }

    .table-wrap {
      margin: var(--space-3) 0;
      overflow-x: auto;
      border: 1px solid var(--border);
      border-radius: var(--radius-sm);
    }

    .markdown table {
      width: 100%;
      border-collapse: collapse;
      font-size: var(--text-sm);
    }

    .markdown th, .markdown td {
      padding: var(--space-2) var(--space-3);
      text-align: left;
      border-bottom: 1px solid var(--border-subtle);
    }

    .markdown th {
      background: var(--surface-elevated);
      font-weight: 600;
      color: var(--text-primary);
    }

    .markdown tr:last-child td { border-bottom: none; }

    .markdown a {
      color: var(--accent);
      text-decoration: underline;
      text-underline-offset: 3px;
    }

    .typing-dots {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 8px 0;
    }

    .typing-dots span {
      width: 7px;
      height: 7px;
      border-radius: var(--radius-pill);
      background: var(--text-muted);
      animation: typingBounce 1.2s infinite ease-in-out;
    }

    .typing-dots span:nth-child(2) { animation-delay: 0.15s; }
    .typing-dots span:nth-child(3) { animation-delay: 0.30s; }

    .stream-cursor::after {
      content: "";
      display: inline-block;
      width: 7px;
      height: 1.05em;
      margin-left: 3px;
      vertical-align: text-bottom;
      border-radius: 2px;
      background: var(--accent);
      animation: cursorBlink 0.9s steps(2, start) infinite;
    }

    .error-card {
      padding: var(--space-3) var(--space-4);
      border-radius: var(--radius-md);
      background: var(--error-bg);
      border: 1px solid var(--error-border);
      color: var(--text-primary);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--space-3);
      flex-wrap: wrap;
      font-size: var(--text-sm);
    }

    .error-text {
      display: flex;
      align-items: center;
      gap: var(--space-2);
      color: var(--error);
    }

    .retry-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 12px;
      border-radius: var(--radius-sm);
      background: var(--surface);
      border: 1px solid var(--error-border);
      color: var(--text-primary);
      font-size: var(--text-xs);
      font-weight: 600;
    }

    .retry-btn:hover { background: var(--surface-elevated); }

    /* ==========================================================================
       6. SCROLL-TO-BOTTOM BUTTON & FLOATING COMPOSER
       ========================================================================== */
    .composer-dock {
      flex-shrink: 0;
      position: relative;
      padding: var(--space-2) var(--space-3) max(var(--space-3), env(safe-area-inset-bottom));
      background: linear-gradient(to top, var(--bg) 72%, transparent);
    }

    .scroll-bottom-btn {
      position: absolute;
      left: 50%;
      top: -48px;
      transform: translateX(-50%) translateY(8px);
      width: 36px;
      height: 36px;
      border-radius: var(--radius-pill);
      background: var(--surface-elevated);
      border: 1px solid var(--border);
      color: var(--text-primary);
      box-shadow: var(--shadow-md);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      opacity: 0;
      pointer-events: none;
      transition: opacity var(--duration-fast) var(--ease-out),
                  transform var(--duration-fast) var(--ease-out);
    }

    .scroll-bottom-btn.is-visible {
      opacity: 1;
      pointer-events: auto;
      transform: translateX(-50%) translateY(0);
    }

    .composer-inner {
      max-width: var(--content-max);
      margin: 0 auto;
    }

    .composer-box {
      display: flex;
      flex-direction: column;
      gap: var(--space-2);
      padding: var(--space-2) var(--space-2) var(--space-2) var(--space-3);
      border-radius: var(--radius-xl);
      background: var(--surface);
      border: 1px solid var(--border);
      box-shadow: var(--shadow-lg);
      transition: border-color var(--duration-fast) var(--ease-out),
                  box-shadow var(--duration-fast) var(--ease-out);
    }

    .composer-box:focus-within,
    .composer-box.is-dragover {
      border-color: var(--accent);
      box-shadow: var(--shadow-lg), 0 0 0 3px var(--accent-soft);
    }

    .attachment-strip {
      display: none;
      flex-wrap: wrap;
      gap: var(--space-2);
      padding: var(--space-1) var(--space-1) 0;
    }

    .attachment-strip.has-items { display: flex; }

    .attachment-chip {
      position: relative;
      width: 60px;
      height: 60px;
      border-radius: var(--radius-sm);
      overflow: hidden;
      border: 1px solid var(--border);
      background: var(--surface-elevated);
    }

    .attachment-chip img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }

    .attachment-remove {
      position: absolute;
      top: 3px;
      right: 3px;
      width: 20px;
      height: 20px;
      border-radius: var(--radius-pill);
      background: rgba(15, 23, 42, 0.85);
      color: #FFFFFF;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }

    .attachment-remove .icon { width: 12px; height: 12px; }

    .composer-row {
      display: flex;
      align-items: flex-end;
      gap: var(--space-2);
      width: 100%;
    }

    .composer-textarea {
      flex: 1;
      resize: none;
      border: none;
      background: transparent;
      color: var(--text-primary);
      font-family: inherit;
      font-size: var(--text-base);
      line-height: 1.5;
      padding: 6px 0;
      min-height: 36px;
      max-height: 144px;
      overflow-y: auto;
      outline: none;
    }

    .composer-textarea::placeholder { color: var(--text-muted); }

    .send-btn {
      width: 38px;
      height: 38px;
      border-radius: var(--radius-pill);
      background: var(--accent-solid);
      color: #FFFFFF;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }

    .send-btn:hover:not(:disabled) { background: var(--accent-solid-hover); }
    .send-btn:disabled { opacity: 0.4; cursor: not-allowed; }

    .composer-footer {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 6px var(--space-3) 0;
      font-size: var(--text-xs);
      color: var(--text-muted);
    }

    .toast {
      color: var(--accent);
      font-weight: 500;
      opacity: 0;
      transition: opacity var(--duration-fast) var(--ease-out);
    }

    .toast.is-visible { opacity: 1; }

    /* ==========================================================================
       7. KEYFRAMES, BREAKPOINTS (480 / 768 / 1024 / 1440) & REDUCED MOTION
       ========================================================================== */
    @keyframes fadeSlideIn {
      from { opacity: 0; transform: translateY(6px); }
      to   { opacity: 1; transform: translateY(0); }
    }

    @keyframes typingBounce {
      0%, 80%, 100% { transform: scale(0.75); opacity: 0.45; }
      40% { transform: scale(1); opacity: 1; }
    }

    @keyframes cursorBlink {
      0%, 100% { opacity: 1; }
      50% { opacity: 0; }
    }

    @keyframes spin { to { transform: rotate(360deg); } }
    .is-spinning { animation: spin 0.9s linear infinite; }

    @media (min-width: 480px) {
      .model-pill { display: inline-flex; }
      .clear-btn-label { display: inline; }
      .suggestions-grid { grid-template-columns: repeat(2, 1fr); }
    }

    @media (min-width: 768px) {
      .app-header { padding: 0 var(--space-6); }
      .chat-scroll { padding: var(--space-6) var(--space-6) var(--space-8); }
      .welcome-title { font-size: var(--text-2xl); }
      .composer-dock {
        padding: var(--space-2) var(--space-6) max(var(--space-4), env(safe-area-inset-bottom));
      }
    }

    @media (min-width: 1024px) {
      .sidebar {
        position: static;
        transform: none;
        flex-shrink: 0;
      }
      .sidebar:not(.is-open) { margin-left: calc(var(--sidebar-width) * -1); }
      .sidebar-backdrop { display: none; }
    }

    @media (min-width: 1440px) {
      :root { --content-max: 820px; }
    }

    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
        scroll-behavior: auto !important;
      }
    }
  </style>
</head>
<body>
  <div class="app-shell">
    <aside id="sidebar" class="sidebar" aria-label="Conversation history">
      <div class="sidebar-top">
        <button id="sidebar-new-btn" class="sidebar-new-btn" type="button">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 5v14M5 12h14" />
          </svg>
          New chat
        </button>
        <button id="sidebar-close-btn" class="icon-btn" type="button" aria-label="Close sidebar">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M15 18l-6-6 6-6" />
          </svg>
        </button>
      </div>
      <div class="sidebar-search-wrap">
        <input
          id="sidebar-search"
          class="sidebar-search"
          type="search"
          placeholder="Search chats..."
          aria-label="Search chats"
        />
      </div>
      <div class="sidebar-tabs" role="tablist" aria-label="Chat folders">
        <button id="tab-chats" class="sidebar-tab-btn is-active" type="button" role="tab" aria-selected="true">Chats</button>
        <button id="tab-saved" class="sidebar-tab-btn" type="button" role="tab" aria-selected="false">Saved (0)</button>
      </div>
      <div class="sidebar-body" id="sidebar-body"></div>
      <div class="sidebar-footer">
        <div class="user-profile">
          <span id="user-avatar-badge" class="user-avatar-badge" aria-hidden="true">VJ</span>
          <div class="user-info">
            <span id="user-name-label" class="user-name">VJ User</span>
            <span class="user-status">Signed in</span>
          </div>
        </div>
        <button id="logout-btn" class="logout-btn" type="button" aria-label="Log out">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4M16 17l5-5-5-5M21 12H9" />
          </svg>
          Log out
        </button>
      </div>
    </aside>
    <div id="sidebar-backdrop" class="sidebar-backdrop" aria-hidden="true"></div>

    <div class="main-column">
      <header class="app-header">
        <div class="header-left">
          <button
            id="sidebar-toggle-btn"
            class="icon-btn"
            type="button"
            aria-label="Toggle history sidebar"
            aria-expanded="false"
            aria-controls="sidebar"
          >
            <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
              <rect x="3" y="4" width="18" height="16" rx="2" />
              <path d="M9 4v16" />
            </svg>
          </button>

          <div class="brand">
            <span class="brand-mark" aria-hidden="true">
              <svg class="icon" viewBox="0 0 24 24">
                <path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z" />
                <path d="M18.5 16.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8.8-2.2z" />
              </svg>
            </span>
            <div class="brand-meta">
              <h1 class="brand-title">Chat VJ</h1>
              <span class="model-pill">
                <span class="model-pill-dot" aria-hidden="true"></span>
                Powered by Gemini
              </span>
            </div>
          </div>
        </div>

        <div class="header-right">
          <button
            id="temp-chat-btn"
            class="temp-btn"
            type="button"
            aria-pressed="false"
            aria-label="Toggle temporary chat"
            title="Temporary chat (won't save to history)"
          >
            <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 3a9 9 0 018.5 6M20.5 15A9 9 0 0112 21l-5 1 1-4a9 9 0 01-4.5-7.8A9 9 0 0112 3" stroke-dasharray="3 3" />
            </svg>
            <span class="clear-btn-label">Temp</span>
          </button>

          <button id="theme-toggle-btn" class="icon-btn" type="button" aria-label="Switch to light theme">
            <svg id="theme-icon" class="icon" viewBox="0 0 24 24" aria-hidden="true"></svg>
          </button>

          <button id="clear-chat-btn" class="clear-btn" type="button" aria-label="Clear and save chat">
            <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14" />
            </svg>
            <span class="clear-btn-label" id="clear-btn-label">Clear chat</span>
          </button>
        </div>
      </header>

      <div id="temp-banner" class="temp-banner" role="status" aria-live="polite">
        Temporary Chat is active — messages won't be saved to history.
      </div>

      <div id="offline-banner" class="offline-banner" role="status" aria-live="polite">
        <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M2 2l20 20M8.5 16.5a5 5 0 017 0M5 12.5a10 10 0 0114 0M12 20h.01" />
        </svg>
        You appear to be offline. Reconnect to send messages.
      </div>

      <main id="chat-scroll" class="chat-scroll">
        <div class="chat-container">
          <section id="welcome-view" class="welcome" aria-label="Welcome">
            <div class="welcome-emblem" aria-hidden="true">
              <svg class="icon" style="width:26px;height:26px" viewBox="0 0 24 24">
                <path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z" />
              </svg>
            </div>
            <h2 class="welcome-title">How can I help today?</h2>
            <p class="welcome-subtitle">
              Ask questions, debug code, summarize notes, or brainstorm ideas powered by Gemini.
            </p>
            <div class="suggestions-grid">
              <button class="suggestion-card" type="button" data-prompt="Explain how HTTPS and TLS handshakes work in simple terms.">
                <span class="suggestion-head">
                  <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
                    <circle cx="12" cy="12" r="9" />
                    <path d="M9.5 9a2.5 2.5 0 015 0c0 1.5-2.5 2-2.5 3.5M12 16.5h.01" />
                  </svg>
                  Explain a concept
                </span>
                <p class="suggestion-desc">Break down HTTPS and TLS handshakes clearly.</p>
              </button>

              <button class="suggestion-card" type="button" data-prompt="Write a clean Python function to debounce async calls with an example.">
                <span class="suggestion-head">
                  <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M16 18l6-6-6-6M8 6l-6 6 6 6" />
                  </svg>
                  Write code
                </span>
                <p class="suggestion-desc">Create an async debounce helper in Python.</p>
              </button>

              <button class="suggestion-card" type="button" data-prompt="Summarize the key trade-offs between REST, GraphQL, and gRPC in a table.">
                <span class="suggestion-head">
                  <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M4 6h16M4 12h12M4 18h8" />
                  </svg>
                  Summarize text
                </span>
                <p class="suggestion-desc">Compare REST, GraphQL, and gRPC in a clean table.</p>
              </button>

              <button class="suggestion-card" type="button" data-prompt="Brainstorm 5 lightweight micro-SaaS ideas for developer productivity.">
                <span class="suggestion-head">
                  <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M9 18h6M10 22h4M12 2a7 7 0 00-4 12.7c.7.6 1 1.4 1 2.3h6c0-.9.3-1.7 1-2.3A7 7 0 0012 2z" />
                  </svg>
                  Brainstorm ideas
                </span>
                <p class="suggestion-desc">Explore practical developer productivity concepts.</p>
              </button>
            </div>
          </section>

          <section id="lock-view" class="lock-view" aria-label="Locked conversation" hidden>
            <div class="lock-card">
              <span class="welcome-emblem" style="margin-bottom:0" aria-hidden="true">
                <svg class="icon" style="width:24px;height:24px" viewBox="0 0 24 24">
                  <rect x="4" y="11" width="16" height="10" rx="2" />
                  <path d="M8 11V7a4 4 0 018 0v4" />
                </svg>
              </span>
              <h2 class="modal-title">This chat is locked</h2>
              <p class="modal-desc">Enter your PIN to view and continue this conversation.</p>
              <form id="unlock-form" class="lock-form" novalidate>
                <input
                  id="unlock-pin-input"
                  class="field-input"
                  type="password"
                  inputmode="numeric"
                  maxlength="6"
                  placeholder="Enter PIN"
                  aria-label="Unlock PIN"
                />
                <div id="unlock-error" class="field-error" role="alert"></div>
                <button class="primary-btn" type="submit">Unlock chat</button>
              </form>
              <button id="lock-new-chat-btn" class="secondary-btn" type="button">Start a new chat instead</button>
            </div>
          </section>

          <div
            id="message-list"
            class="message-list"
            role="log"
            aria-live="polite"
            aria-relevant="additions text"
            aria-label="Chat messages"
          ></div>
        </div>
      </main>

      <div id="composer-dock" class="composer-dock">
        <button
          id="scroll-bottom-btn"
          class="scroll-bottom-btn"
          type="button"
          aria-label="Scroll to latest message"
        >
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 5v14M5 12l7 7 7-7" />
          </svg>
        </button>

        <form id="composer-form" class="composer-inner" novalidate>
          <input id="file-input" type="file" accept="image/*" multiple hidden />
          <div id="composer-box" class="composer-box">
            <div id="attachment-strip" class="attachment-strip" aria-label="Selected images"></div>
            <div class="composer-row">
              <button
                id="attach-btn"
                class="icon-btn"
                type="button"
                aria-label="Upload image"
                title="Upload image"
              >
                <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M21.4 11.1l-9.2 9.2a5 5 0 01-7.1-7.1l9.2-9.2a3.3 3.3 0 014.7 4.7l-9.2 9.2a1.7 1.7 0 01-2.4-2.4l8.5-8.5" />
                </svg>
              </button>

              <textarea
                id="composer-input"
                class="composer-textarea"
                rows="1"
                placeholder="Ask me anything or attach an image..."
                aria-label="Message input"
              ></textarea>

              <button
                id="send-btn"
                class="send-btn"
                type="submit"
                aria-label="Send message"
                disabled
              ></button>
            </div>
          </div>
          <div class="composer-footer">
            <span>Enter to send, Shift+Enter for new line</span>
            <span id="composer-toast" class="toast" role="status" aria-live="polite"></span>
          </div>
        </form>
      </div>
    </div>
  </div>

  <!-- Modal for Clear & Save Options (ChatGPT-style Archive / Export / Delete) -->
  <div id="clear-modal-backdrop" class="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="clear-modal-title" hidden>
    <div class="modal-card">
      <h2 id="clear-modal-title" class="modal-title">Clear or save this chat?</h2>
      <p class="modal-desc">Choose whether to archive this conversation to Saved Chats, download it, or clear it permanently.</p>
      <div class="clear-options">
        <button id="clear-archive-btn" class="clear-option-btn is-primary" type="button">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
            <rect x="3" y="4" width="18" height="4" rx="1" />
            <path d="M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8M10 12h4" />
          </svg>
          <span>
            <span class="clear-option-title">Save to Archive &amp; Start Fresh</span>
            <span class="clear-option-desc">Moves this chat into Saved in your sidebar and clears the screen.</span>
          </span>
        </button>

        <button id="clear-export-btn" class="clear-option-btn" type="button">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 3v12M7 10l5 5 5-5M5 20h14" />
          </svg>
          <span>
            <span class="clear-option-title">Download (.md) &amp; Clear</span>
            <span class="clear-option-desc">Saves a Markdown copy to your device, then clears this chat.</span>
          </span>
        </button>

        <button id="clear-delete-btn" class="clear-option-btn is-danger" type="button">
          <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14" />
          </svg>
          <span>
            <span class="clear-option-title">Clear Permanently</span>
            <span class="clear-option-desc">Deletes all messages from this chat without saving.</span>
          </span>
        </button>
      </div>
      <div class="modal-actions">
        <button id="clear-modal-cancel" class="secondary-btn" type="button">Cancel</button>
      </div>
    </div>
  </div>

  <!-- Modal for Set PIN / Rename Chat -->
  <div id="modal-backdrop" class="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="modal-title" hidden>
    <form id="modal-form" class="modal-card" novalidate>
      <h2 id="modal-title" class="modal-title"></h2>
      <p id="modal-desc" class="modal-desc"></p>
      <input id="modal-input" class="field-input" autocomplete="off" />
      <div id="modal-error" class="field-error" role="alert"></div>
      <div class="modal-actions">
        <button id="modal-cancel-btn" class="secondary-btn" type="button">Cancel</button>
        <button id="modal-submit-btn" class="primary-btn" type="submit">Save</button>
      </div>
    </form>
  </div>

  <!-- Sign-in Overlay after Logout -->
  <div id="auth-overlay" class="auth-overlay" role="dialog" aria-modal="true" aria-labelledby="auth-title" hidden>
    <form id="auth-form" class="modal-card" novalidate>
      <div class="brand" style="justify-content:center">
        <span class="brand-mark" aria-hidden="true">
          <svg class="icon" viewBox="0 0 24 24">
            <path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z" />
          </svg>
        </span>
      </div>
      <h2 id="auth-title" class="modal-title" style="text-align:center">Sign in to Chat VJ</h2>
      <p class="modal-desc" style="text-align:center">You logged out. Enter your name to resume your session.</p>
      <input
        id="auth-name-input"
        class="field-input"
        type="text"
        placeholder="Your name (e.g. Vijay)"
        aria-label="Your name"
        required
      />
      <div id="auth-error" class="field-error" role="alert"></div>
      <button class="primary-btn" type="submit">Continue to Chat VJ</button>
    </form>
  </div>

  <script>
    /* ========================================================================
       1. STATE & PERSISTENCE (Saved Chats, Archive, Temp Chat, Theme, PIN)
       ======================================================================== */
    const STORAGE_KEY = "chat_vj_state_v1";

    function createEmptyThread() {
      return {
        id: `t${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
        group: "Today",
        title: "New conversation",
        archived: false,
        locked: false,
        unlocked: true,
        messages: [],
      };
    }

    const initialThread = createEmptyThread();

    const state = {
      theme: "dark",
      sidebarOpen: window.innerWidth >= 1024,
      sidebarTab: "chats",
      isTempChat: false,
      tempThread: {
        id: "temp_session",
        group: "Temporary",
        title: "Temporary chat",
        archived: false,
        locked: false,
        unlocked: true,
        messages: [],
      },
      isGenerating: false,
      isOffline: !navigator.onLine,
      clearConfirmTimer: null,
      clearConfirming: false,
      searchQuery: "",
      lockPin: null,
      user: { name: "VJ User" },
      loggedOut: false,
      modalContext: null,
      threads: [initialThread],
      activeThreadId: initialThread.id,
      messages: initialThread.messages,
      attachments: [],
    };

    function saveState() {
      try {
        const serializableThreads = state.threads.map((t) => ({
          id: t.id,
          group: t.group,
          title: t.title,
          archived: Boolean(t.archived),
          locked: Boolean(t.locked),
          messages: (t.messages || [])
            .filter((m) => m.status !== "loading")
            .map((m) => ({
              role: m.role,
              content: m.content || "",
              status: m.status || "done",
              error: m.error || "",
              time: (m.time instanceof Date ? m.time : new Date()).toISOString(),
              images: (m.images || []).slice(0, 2).map((img) => ({
                name: img.name || "image",
                mimeType: img.mimeType,
                data: img.data,
                previewUrl: img.previewUrl,
              })),
            })),
        }));

        localStorage.setItem(
          STORAGE_KEY,
          JSON.stringify({
            theme: state.theme,
            lockPin: state.lockPin,
            user: state.user,
            activeThreadId: state.activeThreadId,
            threads: serializableThreads,
          })
        );
      } catch {
        // Fallback: save metadata & text without large image blobs if storage quota is tight
        try {
          const compactThreads = state.threads.map((t) => ({
            id: t.id,
            group: t.group,
            title: t.title,
            archived: Boolean(t.archived),
            locked: Boolean(t.locked),
            messages: (t.messages || [])
              .filter((m) => m.status !== "loading")
              .map((m) => ({
                role: m.role,
                content: m.content || "",
                status: m.status || "done",
                error: m.error || "",
                time: (m.time instanceof Date ? m.time : new Date()).toISOString(),
              })),
          }));
          localStorage.setItem(
            STORAGE_KEY,
            JSON.stringify({
              theme: state.theme,
              lockPin: state.lockPin,
              user: state.user,
              activeThreadId: state.activeThreadId,
              threads: compactThreads,
            })
          );
        } catch {
          // Ignore if storage is disabled
        }
      }
    }

    function loadState() {
      try {
        const raw = localStorage.getItem(STORAGE_KEY);
        if (!raw) return;
        const parsed = JSON.parse(raw);
        if (parsed.theme === "light" || parsed.theme === "dark") state.theme = parsed.theme;
        if (parsed.lockPin) state.lockPin = String(parsed.lockPin);
        if (parsed.user?.name) state.user = { name: String(parsed.user.name) };
        if (Array.isArray(parsed.threads) && parsed.threads.length) {
          state.threads = parsed.threads.map((t) => ({
            id: String(t.id),
            group: String(t.group || "Today"),
            title: String(t.title || "New conversation"),
            archived: Boolean(t.archived),
            locked: Boolean(t.locked),
            unlocked: !t.locked,
            messages: Array.isArray(t.messages)
              ? t.messages.map((m) => ({
                  role: m.role === "user" ? "user" : "assistant",
                  content: String(m.content || ""),
                  status: m.status || "done",
                  error: m.error || "",
                  time: m.time ? new Date(m.time) : new Date(),
                  images: Array.isArray(m.images) ? m.images : [],
                }))
              : [],
          }));
          const activeExists = state.threads.some((t) => t.id === parsed.activeThreadId);
          state.activeThreadId = activeExists ? parsed.activeThreadId : state.threads[0].id;
          const active = state.threads.find((t) => t.id === state.activeThreadId) || state.threads[0];
          state.messages = active.messages;
        }
      } catch {
        // Ignore corrupted saved state
      }
    }

    /* ========================================================================
       2. DOM REFERENCES & INLINE SVG TEMPLATES
       ======================================================================== */
    const el = {
      html: document.documentElement,
      sidebar: document.getElementById("sidebar"),
      sidebarBody: document.getElementById("sidebar-body"),
      sidebarBackdrop: document.getElementById("sidebar-backdrop"),
      sidebarToggle: document.getElementById("sidebar-toggle-btn"),
      sidebarClose: document.getElementById("sidebar-close-btn"),
      sidebarNew: document.getElementById("sidebar-new-btn"),
      sidebarSearch: document.getElementById("sidebar-search"),
      tabChats: document.getElementById("tab-chats"),
      tabSaved: document.getElementById("tab-saved"),
      userAvatarBadge: document.getElementById("user-avatar-badge"),
      userNameLabel: document.getElementById("user-name-label"),
      logoutBtn: document.getElementById("logout-btn"),
      tempChatBtn: document.getElementById("temp-chat-btn"),
      tempBanner: document.getElementById("temp-banner"),
      themeToggle: document.getElementById("theme-toggle-btn"),
      themeIcon: document.getElementById("theme-icon"),
      clearBtn: document.getElementById("clear-chat-btn"),
      clearLabel: document.getElementById("clear-btn-label"),
      clearModalBackdrop: document.getElementById("clear-modal-backdrop"),
      clearArchiveBtn: document.getElementById("clear-archive-btn"),
      clearExportBtn: document.getElementById("clear-export-btn"),
      clearDeleteBtn: document.getElementById("clear-delete-btn"),
      clearModalCancel: document.getElementById("clear-modal-cancel"),
      offlineBanner: document.getElementById("offline-banner"),
      chatScroll: document.getElementById("chat-scroll"),
      welcomeView: document.getElementById("welcome-view"),
      lockView: document.getElementById("lock-view"),
      unlockForm: document.getElementById("unlock-form"),
      unlockPinInput: document.getElementById("unlock-pin-input"),
      unlockError: document.getElementById("unlock-error"),
      lockNewChatBtn: document.getElementById("lock-new-chat-btn"),
      messageList: document.getElementById("message-list"),
      composerDock: document.getElementById("composer-dock"),
      scrollBottomBtn: document.getElementById("scroll-bottom-btn"),
      composerForm: document.getElementById("composer-form"),
      composerBox: document.getElementById("composer-box"),
      fileInput: document.getElementById("file-input"),
      attachmentStrip: document.getElementById("attachment-strip"),
      composerInput: document.getElementById("composer-input"),
      sendBtn: document.getElementById("send-btn"),
      attachBtn: document.getElementById("attach-btn"),
      toast: document.getElementById("composer-toast"),
      modalBackdrop: document.getElementById("modal-backdrop"),
      modalForm: document.getElementById("modal-form"),
      modalTitle: document.getElementById("modal-title"),
      modalDesc: document.getElementById("modal-desc"),
      modalInput: document.getElementById("modal-input"),
      modalError: document.getElementById("modal-error"),
      modalCancelBtn: document.getElementById("modal-cancel-btn"),
      modalSubmitBtn: document.getElementById("modal-submit-btn"),
      authOverlay: document.getElementById("auth-overlay"),
      authForm: document.getElementById("auth-form"),
      authNameInput: document.getElementById("auth-name-input"),
      authError: document.getElementById("auth-error"),
    };

    const ICONS = {
      sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
      moon: '<path d="M21 12.8A9 9 0 1111.2 3a7 7 0 009.8 9.8z"/>',
      send: '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5M5 12l7-7 7 7"/></svg>',
      spinner: '<svg class="icon is-spinning" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 12a9 9 0 11-6.2-8.56"/></svg>',
      avatar: '<svg class="icon" style="width:16px;height:16px" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z"/></svg>',
      copy: '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 01-2-2V4a2 2 0 012-2h9a2 2 0 012 2v1"/></svg>',
      check: '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6L9 17l-5-5"/></svg>',
      regen: '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 12a9 9 0 0115.3-6.3L21 8M21 3v5h-5M21 12a9 9 0 01-15.3 6.3L3 16M3 21v-5h5"/></svg>',
      alert: '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 8v4M12 16h.01"/></svg>',
      close: '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6L6 18M6 6l12 12"/></svg>',
      lock: '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 018 0v4"/></svg>',
      unlock: '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 017.8-1"/></svg>',
      edit: '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20h9M16.5 3.5a2.1 2.1 0 013 3L7 19l-4 1 1-4 12.5-12.5z"/></svg>',
      trash: '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/></svg>',
      archive: '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="4" rx="1"/><path d="M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8M10 12h4"/></svg>',
      restore: '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 12a9 9 0 109-9 9.75 9.75 0 00-6.74 2.74L3 8"/><path d="M3 3v5h5"/></svg>',
      download: '<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12M7 10l5 5 5-5M5 20h14"/></svg>',
    };

    /* ========================================================================
       3. MARKDOWN PARSER (XSS-safe: headings, lists, tables, code blocks)
       ======================================================================== */
    function escapeHtml(str) {
      return str
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
    }

    function formatInline(raw) {
      const codeSpans = [];
      let escaped = escapeHtml(raw).replace(/`([^`]+)`/g, (_, code) => {
        const idx = codeSpans.push(`<code class="inline-code">${code}</code>`) - 1;
        return `\u0000IC${idx}\u0000`;
      });

      escaped = escaped
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
        .replace(/\*([^*]+)\*/g, "<em>$1</em>")
        .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');

      return escaped.replace(/\u0000IC(\d+)\u0000/g, (_, idx) => codeSpans[Number(idx)]);
    }

    function renderMarkdown(markdown) {
      const lines = markdown.replace(/\r\n/g, "\n").split("\n");
      const out = [];
      let i = 0;

      const isTableSep = (line) => /^\s*\|?(\s*:?-+:?\s*\|)+\s*:?-+:?\s*\|?\s*$/.test(line);
      const splitTableRow = (line) =>
        line.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());

      while (i < lines.length) {
        const line = lines[i];

        const fence = line.match(/^```([a-zA-Z0-9_+-]*)\s*$/);
        if (fence) {
          const lang = fence[1] || "code";
          const codeLines = [];
          i += 1;
          while (i < lines.length && !/^```\s*$/.test(lines[i])) {
            codeLines.push(lines[i]);
            i += 1;
          }
          if (i < lines.length) i += 1;
          out.push(
            `<div class="code-block">` +
              `<div class="code-block-header"><span>${escapeHtml(lang)}</span>` +
              `<button class="action-btn code-copy-btn" type="button" aria-label="Copy code">${ICONS.copy}<span>Copy</span></button></div>` +
              `<pre><code>${escapeHtml(codeLines.join("\n"))}</code></pre>` +
            `</div>`
          );
          continue;
        }

        if (!line.trim()) {
          i += 1;
          continue;
        }

        const heading = line.match(/^(#{1,3})\s+(.*)$/);
        if (heading) {
          const level = heading[1].length;
          out.push(`<h${level}>${formatInline(heading[2])}</h${level}>`);
          i += 1;
          continue;
        }

        if (line.includes("|") && i + 1 < lines.length && isTableSep(lines[i + 1])) {
          const headers = splitTableRow(line);
          i += 2;
          const rows = [];
          while (i < lines.length && lines[i].includes("|") && lines[i].trim()) {
            rows.push(splitTableRow(lines[i]));
            i += 1;
          }
          const ths = headers.map((h) => `<th>${formatInline(h)}</th>`).join("");
          const trs = rows
            .map((r) => `<tr>${headers.map((_, idx) => `<td>${formatInline(r[idx] || "")}</td>`).join("")}</tr>`)
            .join("");
          out.push(`<div class="table-wrap"><table><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table></div>`);
          continue;
        }

        if (/^\s*>\s?/.test(line)) {
          const quotes = [];
          while (i < lines.length && /^\s*>\s?/.test(lines[i])) {
            quotes.push(formatInline(lines[i].replace(/^\s*>\s?/, "")));
            i += 1;
          }
          out.push(`<blockquote>${quotes.join("<br>")}</blockquote>`);
          continue;
        }

        if (/^\s*[-*]\s+/.test(line)) {
          const items = [];
          while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
            items.push(`<li>${formatInline(lines[i].replace(/^\s*[-*]\s+/, ""))}</li>`);
            i += 1;
          }
          out.push(`<ul>${items.join("")}</ul>`);
          continue;
        }

        if (/^\s*\d+\.\s+/.test(line)) {
          const items = [];
          while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
            items.push(`<li>${formatInline(lines[i].replace(/^\s*\d+\.\s+/, ""))}</li>`);
            i += 1;
          }
          out.push(`<ol>${items.join("")}</ol>`);
          continue;
        }

        const para = [];
        while (
          i < lines.length &&
          lines[i].trim() &&
          !/^```/.test(lines[i]) &&
          !/^#{1,3}\s+/.test(lines[i]) &&
          !/^\s*[-*]\s+/.test(lines[i]) &&
          !/^\s*\d+\.\s+/.test(lines[i]) &&
          !/^\s*>\s?/.test(lines[i]) &&
          !(lines[i].includes("|") && i + 1 < lines.length && isTableSep(lines[i + 1]))
        ) {
          para.push(formatInline(lines[i]));
          i += 1;
        }
        out.push(`<p>${para.join("<br>")}</p>`);
      }

      return out.join("");
    }

    /* ========================================================================
       4. LIVE GEMINI BACKEND CALL (/api/chat)
       ======================================================================== */
    async function generateBotReply(conversationHistory) {
      const payloadMessages = conversationHistory
        .filter((m) => m.role === "user" || (m.role === "assistant" && m.status !== "error" && (m.content || (m.images && m.images.length))))
        .map((m) => ({
          role: m.role,
          content: m.content || "",
          images: (m.images || []).map((img) => ({ mimeType: img.mimeType, data: img.data })),
        }));

      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: payloadMessages }),
      });

      let data = {};
      try {
        data = await res.json();
      } catch {
        throw new Error(`Request failed (${res.status})`);
      }

      if (!res.ok) {
        throw new Error(data.error || `Request failed (${res.status})`);
      }

      return data.reply || "";
    }

    /* ========================================================================
       5. UI RENDERING & INTERACTIONS
       ======================================================================== */
    function getActiveThread() {
      if (state.isTempChat) return state.tempThread;
      return state.threads.find((t) => t.id === state.activeThreadId) || null;
    }

    function formatTime(date) {
      return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    }

    function showToast(text) {
      el.toast.textContent = text;
      el.toast.classList.add("is-visible");
      clearTimeout(showToast._t);
      showToast._t = setTimeout(() => el.toast.classList.remove("is-visible"), 2200);
    }

    function applyTheme(theme) {
      state.theme = theme;
      el.html.setAttribute("data-theme", theme);
      const next = theme === "dark" ? "light" : "dark";
      el.themeIcon.innerHTML = ICONS[next === "light" ? "sun" : "moon"];
      el.themeToggle.setAttribute("aria-label", `Switch to ${next} theme`);
    }

    function setSidebarOpen(open) {
      state.sidebarOpen = open;
      el.sidebar.classList.toggle("is-open", open);
      el.sidebarToggle.setAttribute("aria-expanded", String(open));
      const isOverlay = window.innerWidth < 1024;
      el.sidebarBackdrop.classList.toggle("is-visible", open && isOverlay);
    }

    function renderUserFooter() {
      const name = (state.user.name || "VJ User").trim();
      const parts = name.split(/\s+/).filter(Boolean);
      const initials = parts.length >= 2
        ? (parts[0][0] + parts[1][0]).toUpperCase()
        : name.slice(0, 2).toUpperCase();
      el.userAvatarBadge.textContent = initials || "VJ";
      el.userNameLabel.textContent = name;
      el.authOverlay.hidden = !state.loggedOut;
    }

    function openModal(mode, threadId) {
      const thread = state.threads.find((t) => t.id === threadId);
      if (!thread) return;
      state.modalContext = { mode, threadId };
      el.modalError.textContent = "";

      if (mode === "set-pin") {
        el.modalTitle.textContent = "Set Chat Lock PIN";
        el.modalDesc.textContent = "Create a 4–6 digit PIN to lock and unlock private chats.";
        el.modalInput.type = "password";
        el.modalInput.inputMode = "numeric";
        el.modalInput.maxLength = 6;
        el.modalInput.placeholder = "Enter 4–6 digit PIN";
        el.modalInput.value = "";
        el.modalSubmitBtn.textContent = "Lock chat";
      } else {
        el.modalTitle.textContent = "Rename chat";
        el.modalDesc.textContent = "Give this conversation a clear title.";
        el.modalInput.type = "text";
        el.modalInput.inputMode = "text";
        el.modalInput.maxLength = 60;
        el.modalInput.placeholder = "Conversation title";
        el.modalInput.value = thread.title;
        el.modalSubmitBtn.textContent = "Save";
      }

      el.modalBackdrop.hidden = false;
      setTimeout(() => el.modalInput.focus(), 20);
    }

    function closeModal() {
      state.modalContext = null;
      el.modalBackdrop.hidden = true;
      el.modalError.textContent = "";
    }

    function renderSidebar() {
      const savedCount = state.threads.filter((t) => t.archived).length;
      el.tabSaved.textContent = `Saved (${savedCount})`;
      el.tabChats.classList.toggle("is-active", state.sidebarTab === "chats");
      el.tabSaved.classList.toggle("is-active", state.sidebarTab === "saved");
      el.tabChats.setAttribute("aria-selected", String(state.sidebarTab === "chats"));
      el.tabSaved.setAttribute("aria-selected", String(state.sidebarTab === "saved"));

      const query = state.searchQuery.trim().toLowerCase();
      const tabThreads = state.threads.filter((t) =>
        state.sidebarTab === "saved" ? Boolean(t.archived) : !t.archived
      );
      const filtered = query
        ? tabThreads.filter((t) => t.title.toLowerCase().includes(query))
        : tabThreads;

      if (!filtered.length) {
        const emptyMsg = query
          ? "No matching chats found."
          : state.sidebarTab === "saved"
            ? "No saved chats yet. Use Clear chat -> Save to Archive."
            : "No active chats yet.";
        el.sidebarBody.innerHTML = `<div class="history-empty">${emptyMsg}</div>`;
        return;
      }

      const groups = {};
      for (const t of filtered) {
        const grp = state.sidebarTab === "saved" ? "Saved Archive" : t.group;
        (groups[grp] ||= []).push(t);
      }

      el.sidebarBody.innerHTML = Object.entries(groups)
        .map(([group, items]) => {
          const lis = items
            .map((item) => {
              const isActive = !state.isTempChat && item.id === state.activeThreadId;
              const lockBadge = item.locked
                ? `<span class="history-lock-icon" title="${item.unlocked ? "Unlocked (click lock to re-lock)" : "Locked chat"}">${ICONS.lock}</span>`
                : "";
              const lockTitle = item.locked ? (item.unlocked ? "Re-lock chat" : "Unlock chat") : "Lock chat";
              const lockIcon = item.locked && !item.unlocked ? ICONS.unlock : ICONS.lock;
              const archiveAction = item.archived
                ? `<button type="button" class="history-action-btn" data-action="restore" data-thread-id="${escapeHtml(item.id)}" aria-label="Restore to Chats" title="Restore to Chats">${ICONS.restore}</button>
                   <button type="button" class="history-action-btn" data-action="export" data-thread-id="${escapeHtml(item.id)}" aria-label="Download Markdown" title="Download (.md)">${ICONS.download}</button>`
                : `<button type="button" class="history-action-btn" data-action="archive" data-thread-id="${escapeHtml(item.id)}" aria-label="Save to Archive" title="Save to Archive">${ICONS.archive}</button>`;
              return `
                <li class="history-row ${isActive ? "is-active" : ""}">
                  <button type="button" class="history-item" data-thread-id="${escapeHtml(item.id)}">
                    ${lockBadge}
                    <span class="history-title">${escapeHtml(item.title)}</span>
                  </button>
                  <div class="history-actions">
                    <button type="button" class="history-action-btn" data-action="lock" data-thread-id="${escapeHtml(item.id)}" aria-label="${lockTitle}" title="${lockTitle}">${lockIcon}</button>
                    ${archiveAction}
                    <button type="button" class="history-action-btn" data-action="rename" data-thread-id="${escapeHtml(item.id)}" aria-label="Rename chat" title="Rename">${ICONS.edit}</button>
                    <button type="button" class="history-action-btn is-danger" data-action="delete" data-thread-id="${escapeHtml(item.id)}" aria-label="Delete chat" title="Delete">${ICONS.trash}</button>
                  </div>
                </li>
              `;
            })
            .join("");
          return `<div class="sidebar-group-label">${escapeHtml(group)}</div><ul class="history-list">${lis}</ul>`;
        })
        .join("");
    }

    function renderAttachments() {
      el.attachmentStrip.classList.toggle("has-items", state.attachments.length > 0);
      el.attachmentStrip.innerHTML = state.attachments
        .map(
          (att) => `
            <div class="attachment-chip" title="${escapeHtml(att.name)}">
              <img src="${att.previewUrl}" alt="${escapeHtml(att.name)}" />
              <button
                type="button"
                class="attachment-remove"
                data-att-id="${escapeHtml(att.id)}"
                aria-label="Remove ${escapeHtml(att.name)}"
              >${ICONS.close}</button>
            </div>
          `
        )
        .join("");
    }

    function readFileAsDataUrl(file) {
      return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result || ""));
        reader.onerror = () => reject(new Error("Failed to read image"));
        reader.readAsDataURL(file);
      });
    }

    function compressImageDataUrl(dataUrl, mimeType, maxSide = 1400) {
      return new Promise((resolve) => {
        const img = new Image();
        img.onload = () => {
          const scale = Math.min(1, maxSide / Math.max(img.width, img.height));
          if (scale === 1 && dataUrl.length < 700_000) {
            resolve({ dataUrl, mimeType });
            return;
          }
          const canvas = document.createElement("canvas");
          canvas.width = Math.max(1, Math.round(img.width * scale));
          canvas.height = Math.max(1, Math.round(img.height * scale));
          const ctx = canvas.getContext("2d");
          ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
          const outMime = mimeType === "image/png" && dataUrl.length < 700_000 ? "image/png" : "image/jpeg";
          resolve({ dataUrl: canvas.toDataURL(outMime, 0.85), mimeType: outMime });
        };
        img.onerror = () => resolve({ dataUrl, mimeType });
        img.src = dataUrl;
      });
    }

    async function handleSelectedFiles(fileList) {
      const files = Array.from(fileList || []).filter((f) => f.type.startsWith("image/"));
      if (!files.length) {
        showToast("Please select an image file");
        return;
      }

      const remainingSlots = Math.max(0, 4 - state.attachments.length);
      if (remainingSlots === 0) {
        showToast("Maximum 4 images per message");
        return;
      }

      for (const file of files.slice(0, remainingSlots)) {
        try {
          const rawUrl = await readFileAsDataUrl(file);
          const { dataUrl, mimeType } = await compressImageDataUrl(rawUrl, file.type || "image/jpeg");
          const base64Data = dataUrl.split(",")[1] || "";
          if (!base64Data) continue;
          state.attachments.push({
            id: `att_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`,
            name: file.name || "image",
            mimeType,
            data: base64Data,
            previewUrl: dataUrl,
          });
        } catch {
          showToast(`Could not load ${file.name}`);
        }
      }

      renderAttachments();
      updateComposerControls();
      el.composerInput.focus();
    }

    function updateComposerControls() {
      const hasText = el.composerInput.value.trim().length > 0;
      const hasImages = state.attachments.length > 0;
      el.sendBtn.innerHTML = state.isGenerating ? ICONS.spinner : ICONS.send;
      el.sendBtn.disabled = state.isGenerating || state.isOffline || (!hasText && !hasImages);
      el.sendBtn.setAttribute("aria-label", state.isGenerating ? "Generating reply" : "Send message");
      el.offlineBanner.classList.toggle("is-visible", state.isOffline);
    }

    function autoGrowTextarea() {
      el.composerInput.style.height = "auto";
      el.composerInput.style.height = `${Math.min(el.composerInput.scrollHeight, 144)}px`;
    }

    function updateScrollButton() {
      const { scrollTop, scrollHeight, clientHeight } = el.chatScroll;
      const farFromBottom = scrollHeight - scrollTop - clientHeight > 96;
      el.scrollBottomBtn.classList.toggle("is-visible", farFromBottom);
    }

    function scrollToBottom() {
      el.chatScroll.scrollTop = el.chatScroll.scrollHeight;
      updateScrollButton();
    }

    function createUserRow(msg) {
      const row = document.createElement("div");
      row.className = "message-row is-user";
      const imagesHtml = (msg.images && msg.images.length)
        ? `<div class="user-images">${msg.images
            .map((img) => `<img class="user-image-thumb" src="${img.previewUrl}" alt="${escapeHtml(img.name || "Uploaded image")}" />`)
            .join("")}</div>`
        : "";
      const textHtml = msg.content ? `<div>${escapeHtml(msg.content)}</div>` : "";
      row.innerHTML = `
        <div class="user-bubble">${imagesHtml}${textHtml}</div>
        <div class="message-meta"><span class="timestamp">${formatTime(msg.time)}</span></div>
      `;
      return row;
    }

    function createAssistantTurn(msg, idx) {
      const row = document.createElement("div");
      row.className = "message-row is-assistant";

      const turn = document.createElement("div");
      turn.className = "assistant-turn";

      const avatar = document.createElement("span");
      avatar.className = "assistant-avatar";
      avatar.innerHTML = ICONS.avatar;

      const content = document.createElement("div");
      content.className = "assistant-content";

      if (msg.status === "loading") {
        content.innerHTML = `<div class="typing-dots" role="status" aria-label="Assistant is typing"><span></span><span></span><span></span></div>`;
      } else if (msg.status === "error") {
        content.innerHTML = `
          <div class="error-card" role="alert">
            <span class="error-text">${ICONS.alert}<span>${escapeHtml(msg.error)}</span></span>
            <button type="button" class="retry-btn">${ICONS.regen}Retry</button>
          </div>
        `;
        content.querySelector(".retry-btn").addEventListener("click", () => retryAssistantAt(idx));
      } else {
        const md = document.createElement("div");
        md.className = `markdown${msg.streaming ? " stream-cursor" : ""}`;
        md.innerHTML = renderMarkdown(msg.content);

        const meta = document.createElement("div");
        meta.className = "message-meta";
        meta.innerHTML = `
          <span class="timestamp">${formatTime(msg.time)}</span>
          <button type="button" class="action-btn copy-msg-btn" aria-label="Copy response">${ICONS.copy}<span>Copy</span></button>
          <button type="button" class="action-btn regen-msg-btn" aria-label="Regenerate response">${ICONS.regen}<span>Regenerate</span></button>
        `;

        meta.querySelector(".copy-msg-btn").addEventListener("click", async (e) => {
          await copyText(msg.content, e.currentTarget);
        });
        meta.querySelector(".regen-msg-btn").addEventListener("click", () => retryAssistantAt(idx));

        content.appendChild(md);
        if (!msg.streaming) content.appendChild(meta);
      }

      turn.append(avatar, content);
      row.appendChild(turn);
      return row;
    }

    async function copyText(text, btn) {
      try {
        await navigator.clipboard.writeText(text);
        const original = btn.innerHTML;
        btn.innerHTML = `${ICONS.check}<span>Copied</span>`;
        setTimeout(() => (btn.innerHTML = original), 1600);
      } catch {
        showToast("Clipboard unavailable");
      }
    }

    function renderMessages() {
      const thread = getActiveThread();
      const isLocked = Boolean(thread && thread.locked && !thread.unlocked);

      if (isLocked) {
        el.welcomeView.style.display = "none";
        el.messageList.innerHTML = "";
        el.lockView.hidden = false;
        el.composerDock.style.display = "none";
        el.unlockError.textContent = "";
        el.unlockPinInput.value = "";
        return;
      }

      el.lockView.hidden = true;
      el.composerDock.style.display = "block";

      const hasMessages = state.messages.length > 0;
      el.welcomeView.style.display = hasMessages ? "none" : "flex";
      el.messageList.innerHTML = "";

      state.messages.forEach((msg, idx) => {
        el.messageList.appendChild(
          msg.role === "user" ? createUserRow(msg) : createAssistantTurn(msg, idx)
        );
      });

      scrollToBottom();
    }

    async function streamReplyIntoMessage(msgIndex, fullText, targetThreadId) {
      const thread = targetThreadId === state.tempThread.id
        ? state.tempThread
        : state.threads.find((t) => t.id === targetThreadId);
      if (!thread || !thread.messages[msgIndex]) return;

      const msg = thread.messages[msgIndex];
      msg.status = "done";
      msg.streaming = true;
      msg.content = "";

      const isCurrentView = state.isTempChat
        ? targetThreadId === state.tempThread.id
        : state.activeThreadId === targetThreadId;

      if (isCurrentView) renderMessages();

      const words = fullText.split(/(\s+)/);
      for (let i = 0; i < words.length; i += 2) {
        const stillSameView = state.isTempChat
          ? targetThreadId === state.tempThread.id
          : state.activeThreadId === targetThreadId;
        if (!stillSameView || !thread.messages[msgIndex]) break;
        msg.content += words[i] + (words[i + 1] || "");
        const mdEl = el.messageList.children[msgIndex]?.querySelector(".markdown");
        if (mdEl) {
          mdEl.innerHTML = renderMarkdown(msg.content);
          scrollToBottom();
        }
        await new Promise((r) => setTimeout(r, 16));
      }

      if (thread.messages[msgIndex]) {
        msg.content = fullText;
        msg.streaming = false;
        const stillSameView = state.isTempChat
          ? targetThreadId === state.tempThread.id
          : state.activeThreadId === targetThreadId;
        if (stillSameView) renderMessages();
        if (targetThreadId !== state.tempThread.id) saveState();
      }
    }

    async function runGenerationForIndex(assistantIdx, targetThreadId) {
      state.isGenerating = true;
      updateComposerControls();
      const thread = targetThreadId === state.tempThread.id
        ? state.tempThread
        : state.threads.find((t) => t.id === targetThreadId);

      try {
        const context = (thread?.messages || [])
          .slice(0, assistantIdx)
          .filter((m) => m.status !== "error");
        const reply = await generateBotReply(context);
        if (!thread || !thread.messages[assistantIdx]) return;
        await streamReplyIntoMessage(assistantIdx, reply, targetThreadId);
      } catch (err) {
        if (thread && thread.messages[assistantIdx]) {
          thread.messages[assistantIdx] = {
            role: "assistant",
            status: "error",
            error: err.message || "Something went wrong.",
            content: "",
            time: new Date(),
          };
          const isCurrentView = state.isTempChat
            ? targetThreadId === state.tempThread.id
            : state.activeThreadId === targetThreadId;
          if (isCurrentView) renderMessages();
          if (targetThreadId !== state.tempThread.id) saveState();
        }
      } finally {
        state.isGenerating = false;
        updateComposerControls();
        el.composerInput.focus();
      }
    }

    async function sendPrompt(rawText) {
      const text = rawText.trim();
      const images = [...state.attachments];
      if ((!text && !images.length) || state.isGenerating || state.isOffline) return;

      const thread = getActiveThread();
      if (!thread) return;

      if (!state.isTempChat && thread.messages.length === 0) {
        const titleSeed = text || images[0]?.name || "Image prompt";
        thread.title = titleSeed.length > 36 ? titleSeed.slice(0, 36) + "…" : titleSeed;
        renderSidebar();
      }

      thread.messages.push({ role: "user", content: text, images, time: new Date() });
      const assistantIdx =
        thread.messages.push({ role: "assistant", status: "loading", content: "", time: new Date() }) - 1;

      el.composerInput.value = "";
      state.attachments = [];
      renderAttachments();
      autoGrowTextarea();
      if (!state.isTempChat) saveState();
      renderMessages();
      await runGenerationForIndex(assistantIdx, thread.id);
    }

    async function retryAssistantAt(idx) {
      if (state.isGenerating || state.isOffline) return;
      const thread = getActiveThread();
      if (!thread) return;
      thread.messages = thread.messages.slice(0, idx + 1);
      thread.messages[idx] = { role: "assistant", status: "loading", content: "", time: new Date() };
      state.messages = thread.messages;
      renderMessages();
      await runGenerationForIndex(idx, thread.id);
    }

    function resetClearConfirm() {
      state.clearConfirming = false;
      clearTimeout(state.clearConfirmTimer);
      el.clearBtn.classList.remove("is-confirm");
      el.clearLabel.textContent = "Clear chat";
      el.clearBtn.setAttribute("aria-label", "Clear chat");
    }

    function exportThreadMarkdown(thread) {
      if (!thread || !thread.messages.length) {
        showToast("Nothing to export");
        return;
      }
      const lines = [`# ${thread.title || "Chat VJ Conversation"}`, ""];
      for (const m of thread.messages) {
        if (m.status === "loading" || m.status === "error") continue;
        const speaker = m.role === "user" ? state.user.name || "User" : "Chat VJ";
        const timeStr = formatTime(m.time instanceof Date ? m.time : new Date(m.time));
        lines.push(`## ${speaker} (${timeStr})`);
        if (m.images && m.images.length) {
          lines.push(`*[${m.images.length} attached image(s)]*`);
        }
        lines.push(m.content || "");
        lines.push("");
      }
      const blob = new Blob([lines.join("\n")], { type: "text/markdown;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      const safeName = (thread.title || "chat-vj").toLowerCase().replace(/[^a-z0-9]+/g, "-").slice(0, 32) || "chat-vj";
      a.href = url;
      a.download = `${safeName}.md`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    }

    function openClearModal() {
      const thread = getActiveThread();
      if (!thread || !thread.messages.length) {
        showToast("Chat is already empty");
        return;
      }
      if (state.isGenerating) return;
      el.clearArchiveBtn.style.display = state.isTempChat ? "none" : "flex";
      el.clearModalBackdrop.hidden = false;
    }

    function closeClearModal() {
      el.clearModalBackdrop.hidden = true;
    }

    function clearConversation(mode = "delete") {
      const thread = getActiveThread();
      closeClearModal();
      if (!thread || !thread.messages.length) {
        showToast("Chat is already empty");
        return;
      }

      resetClearConfirm();

      if (mode === "archive" && !state.isTempChat) {
        thread.archived = true;
        const fresh = createEmptyThread();
        state.threads.unshift(fresh);
        state.activeThreadId = fresh.id;
        state.messages = fresh.messages;
        state.attachments = [];
        saveState();
        renderAttachments();
        renderSidebar();
        renderMessages();
        updateComposerControls();
        showToast("Saved to Archive & cleared");
        el.composerInput.focus();
        return;
      }

      if (mode === "export") {
        exportThreadMarkdown(thread);
      }

      thread.messages = [];
      if (!state.isTempChat) thread.title = "New conversation";
      state.messages = thread.messages;
      state.attachments = [];
      state.isGenerating = false;
      if (!state.isTempChat) saveState();
      renderAttachments();
      renderSidebar();
      renderMessages();
      updateComposerControls();
      showToast(mode === "export" ? "Downloaded & cleared" : "Chat cleared");
      el.composerInput.focus();
    }

    function updateTempBanner() {
      el.tempChatBtn.classList.toggle("is-active", state.isTempChat);
      el.tempChatBtn.setAttribute("aria-pressed", String(state.isTempChat));
      el.tempBanner.classList.toggle("is-visible", state.isTempChat);
    }

    function toggleTempChat() {
      if (state.isGenerating) return;
      state.isTempChat = !state.isTempChat;
      if (state.isTempChat) {
        state.tempThread.messages = [];
        state.messages = state.tempThread.messages;
      } else {
        const active = state.threads.find((t) => t.id === state.activeThreadId && !t.archived)
          || state.threads.find((t) => !t.archived);
        if (active) {
          state.activeThreadId = active.id;
          state.messages = active.messages;
        } else {
          const fresh = createEmptyThread();
          state.threads.unshift(fresh);
          state.activeThreadId = fresh.id;
          state.messages = fresh.messages;
        }
      }
      state.attachments = [];
      updateTempBanner();
      renderAttachments();
      renderSidebar();
      renderMessages();
      updateComposerControls();
      el.composerInput.focus();
    }

    function startNewThread() {
      if (state.isGenerating) return;
      resetClearConfirm();
      state.isTempChat = false;
      state.sidebarTab = "chats";
      updateTempBanner();
      const thread = createEmptyThread();
      state.threads.unshift(thread);
      state.activeThreadId = thread.id;
      state.messages = thread.messages;
      state.attachments = [];
      saveState();
      renderAttachments();
      renderSidebar();
      renderMessages();
      updateComposerControls();
      el.composerInput.focus();
      if (window.innerWidth < 1024) setSidebarOpen(false);
    }

    function toggleThreadLock(threadId) {
      const thread = state.threads.find((t) => t.id === threadId);
      if (!thread) return;

      if (!thread.locked) {
        if (!state.lockPin) {
          openModal("set-pin", threadId);
          return;
        }
        thread.locked = true;
        thread.unlocked = false;
        showToast("Chat locked");
      } else if (thread.unlocked) {
        thread.unlocked = false;
        showToast("Chat re-locked");
      } else {
        state.isTempChat = false;
        updateTempBanner();
        state.activeThreadId = thread.id;
        state.messages = thread.messages;
      }

      saveState();
      renderSidebar();
      renderMessages();
      if (thread.locked && !thread.unlocked && thread.id === state.activeThreadId) {
        el.unlockPinInput.focus();
      }
    }

    function archiveThread(threadId) {
      const thread = state.threads.find((t) => t.id === threadId);
      if (!thread) return;
      thread.archived = true;
      if (state.activeThreadId === threadId) {
        const next = state.threads.find((t) => !t.archived) || createEmptyThread();
        if (!state.threads.includes(next)) state.threads.unshift(next);
        state.activeThreadId = next.id;
        state.messages = next.messages;
      }
      saveState();
      renderSidebar();
      renderMessages();
      showToast("Saved to Archive");
    }

    function restoreThread(threadId) {
      const thread = state.threads.find((t) => t.id === threadId);
      if (!thread) return;
      thread.archived = false;
      state.isTempChat = false;
      state.sidebarTab = "chats";
      state.activeThreadId = thread.id;
      state.messages = thread.messages;
      updateTempBanner();
      saveState();
      renderSidebar();
      renderMessages();
      showToast("Restored to Chats");
    }

    function deleteThread(threadId) {
      const target = state.threads.find((t) => t.id === threadId);
      const remainingSameFolder = state.threads.filter((t) => t.id !== threadId && Boolean(t.archived) === Boolean(target?.archived));
      if (state.threads.length === 1 && !target?.archived) {
        clearConversation("delete");
        return;
      }
      state.threads = state.threads.filter((t) => t.id !== threadId);
      if (!state.threads.some((t) => !t.archived)) {
        const fresh = createEmptyThread();
        state.threads.unshift(fresh);
      }
      if (state.activeThreadId === threadId || remainingSameFolder.length === 0) {
        const next = state.threads.find((t) => !t.archived) || state.threads[0];
        state.activeThreadId = next.id;
        state.messages = next.messages;
      }
      saveState();
      renderSidebar();
      renderMessages();
    }

    /* ========================================================================
       6. EVENT LISTENERS & INITIALIZATION
       ======================================================================== */
    el.composerForm.addEventListener("submit", (e) => {
      e.preventDefault();
      sendPrompt(el.composerInput.value);
    });

    el.composerInput.addEventListener("input", () => {
      autoGrowTextarea();
      updateComposerControls();
    });

    el.composerInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendPrompt(el.composerInput.value);
      }
    });

    document.querySelectorAll(".suggestion-card").forEach((card) => {
      card.addEventListener("click", () => {
        el.composerInput.value = card.dataset.prompt || "";
        autoGrowTextarea();
        updateComposerControls();
        el.composerInput.focus();
      });
    });

    el.messageList.addEventListener("click", async (e) => {
      const btn = e.target.closest(".code-copy-btn");
      if (!btn) return;
      const code = btn.closest(".code-block")?.querySelector("code")?.textContent || "";
      await copyText(code, btn);
    });

    el.themeToggle.addEventListener("click", () => {
      applyTheme(state.theme === "dark" ? "light" : "dark");
      saveState();
    });

    el.tempChatBtn.addEventListener("click", toggleTempChat);
    el.clearBtn.addEventListener("click", openClearModal);
    el.clearModalCancel.addEventListener("click", closeClearModal);
    el.clearModalBackdrop.addEventListener("click", (e) => {
      if (e.target === el.clearModalBackdrop) closeClearModal();
    });
    el.clearArchiveBtn.addEventListener("click", () => clearConversation("archive"));
    el.clearExportBtn.addEventListener("click", () => clearConversation("export"));
    el.clearDeleteBtn.addEventListener("click", () => clearConversation("delete"));

    el.sidebarNew.addEventListener("click", startNewThread);
    el.lockNewChatBtn.addEventListener("click", startNewThread);

    el.tabChats.addEventListener("click", () => {
      state.sidebarTab = "chats";
      renderSidebar();
    });
    el.tabSaved.addEventListener("click", () => {
      state.sidebarTab = "saved";
      renderSidebar();
    });

    el.sidebarSearch.addEventListener("input", (e) => {
      state.searchQuery = e.target.value;
      renderSidebar();
    });

    el.sidebarBody.addEventListener("click", (e) => {
      const actionBtn = e.target.closest(".history-action-btn");
      if (actionBtn) {
        if (state.isGenerating) return;
        const { action, threadId } = actionBtn.dataset;
        if (action === "lock") toggleThreadLock(threadId);
        else if (action === "archive") archiveThread(threadId);
        else if (action === "restore") restoreThread(threadId);
        else if (action === "export") exportThreadMarkdown(state.threads.find((t) => t.id === threadId));
        else if (action === "rename") openModal("rename", threadId);
        else if (action === "delete") deleteThread(threadId);
        return;
      }

      const item = e.target.closest(".history-item");
      if (!item || state.isGenerating) return;
      const thread = state.threads.find((t) => t.id === item.dataset.threadId);
      if (!thread) return;
      resetClearConfirm();
      state.isTempChat = false;
      updateTempBanner();
      state.activeThreadId = thread.id;
      state.messages = thread.messages;
      saveState();
      renderSidebar();
      renderMessages();
      if (thread.locked && !thread.unlocked) {
        el.unlockPinInput.focus();
      }
      if (window.innerWidth < 1024) setSidebarOpen(false);
    });

    el.unlockForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const thread = getActiveThread();
      if (!thread) return;
      const entered = el.unlockPinInput.value.trim();
      if (entered !== state.lockPin) {
        el.unlockError.textContent = "Incorrect PIN. Try again.";
        el.unlockPinInput.select();
        return;
      }
      thread.unlocked = true;
      renderSidebar();
      renderMessages();
      el.composerInput.focus();
    });

    el.modalCancelBtn.addEventListener("click", closeModal);
    el.modalBackdrop.addEventListener("click", (e) => {
      if (e.target === el.modalBackdrop) closeModal();
    });

    el.modalForm.addEventListener("submit", (e) => {
      e.preventDefault();
      if (!state.modalContext) return;
      const { mode, threadId } = state.modalContext;
      const thread = state.threads.find((t) => t.id === threadId);
      const val = el.modalInput.value.trim();

      if (mode === "set-pin") {
        if (!/^\d{4,6}$/.test(val)) {
          el.modalError.textContent = "Please enter a 4 to 6 digit numeric PIN.";
          return;
        }
        state.lockPin = val;
        if (thread) {
          thread.locked = true;
          thread.unlocked = false;
        }
        saveState();
        closeModal();
        renderSidebar();
        renderMessages();
        showToast("Chat locked with PIN");
      } else if (mode === "rename") {
        if (!val) {
          el.modalError.textContent = "Title cannot be empty.";
          return;
        }
        if (thread) thread.title = val;
        saveState();
        closeModal();
        renderSidebar();
      }
    });

    el.logoutBtn.addEventListener("click", () => {
      state.loggedOut = true;
      state.threads.forEach((t) => {
        if (t.locked) t.unlocked = false;
      });
      renderSidebar();
      renderMessages();
      renderUserFooter();
      el.authNameInput.value = state.user.name;
      el.authError.textContent = "";
      setTimeout(() => el.authNameInput.focus(), 20);
    });

    el.authForm.addEventListener("submit", (e) => {
      e.preventDefault();
      const name = el.authNameInput.value.trim();
      if (!name) {
        el.authError.textContent = "Please enter your name.";
        return;
      }
      state.user.name = name;
      state.loggedOut = false;
      saveState();
      renderUserFooter();
      renderMessages();
      el.composerInput.focus();
    });

    el.sidebarToggle.addEventListener("click", () => setSidebarOpen(!state.sidebarOpen));
    el.sidebarClose.addEventListener("click", () => setSidebarOpen(false));
    el.sidebarBackdrop.addEventListener("click", () => setSidebarOpen(false));

    el.attachBtn.addEventListener("click", () => el.fileInput.click());

    el.fileInput.addEventListener("change", async (e) => {
      await handleSelectedFiles(e.target.files);
      el.fileInput.value = "";
    });

    el.attachmentStrip.addEventListener("click", (e) => {
      const btn = e.target.closest(".attachment-remove");
      if (!btn) return;
      state.attachments = state.attachments.filter((a) => a.id !== btn.dataset.attId);
      renderAttachments();
      updateComposerControls();
    });

    el.composerInput.addEventListener("paste", async (e) => {
      const items = Array.from(e.clipboardData?.items || []);
      const imageFiles = items
        .filter((item) => item.type.startsWith("image/"))
        .map((item) => item.getAsFile())
        .filter(Boolean);
      if (imageFiles.length) {
        e.preventDefault();
        await handleSelectedFiles(imageFiles);
      }
    });

    el.composerBox.addEventListener("dragover", (e) => {
      e.preventDefault();
      el.composerBox.classList.add("is-dragover");
    });

    el.composerBox.addEventListener("dragleave", () => {
      el.composerBox.classList.remove("is-dragover");
    });

    el.composerBox.addEventListener("drop", async (e) => {
      e.preventDefault();
      el.composerBox.classList.remove("is-dragover");
      if (e.dataTransfer?.files?.length) {
        await handleSelectedFiles(e.dataTransfer.files);
      }
    });

    el.chatScroll.addEventListener("scroll", updateScrollButton);
    el.scrollBottomBtn.addEventListener("click", scrollToBottom);

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        closeClearModal();
        closeModal();
        resetClearConfirm();
        if (window.innerWidth < 1024 && state.sidebarOpen) setSidebarOpen(false);
      }
    });

    window.addEventListener("online", () => {
      state.isOffline = false;
      updateComposerControls();
    });

    window.addEventListener("offline", () => {
      state.isOffline = true;
      updateComposerControls();
    });

    loadState();
    applyTheme(state.theme);
    setSidebarOpen(state.sidebarOpen);
    updateTempBanner();
    renderUserFooter();
    renderSidebar();
    renderMessages();
    updateComposerControls();
  </script>
</body>
</html>
"""


async def home(request):
    return HTMLResponse(HTML_PAGE)


async def health(request):
    return JSONResponse({"status": "ok"})


async def chat(request):
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse({"error": "Invalid JSON body."}, status_code=400)

    raw_messages = payload.get("messages")
    if not isinstance(raw_messages, list) or not raw_messages:
        return JSONResponse(
            {"error": "Request must include a non-empty 'messages' list."},
            status_code=400,
        )

    contents = []
    for message in raw_messages:
        if not isinstance(message, dict):
            continue
        content = str(message.get("content", "")).strip()
        raw_images = message.get("images") or []
        parts = []

        if content:
            parts.append(types.Part.from_text(text=content))

        if isinstance(raw_images, list):
            for img in raw_images[:4]:
                if not isinstance(img, dict):
                    continue
                mime_type = str(img.get("mimeType", "")).strip()
                b64_data = str(img.get("data", "")).strip()
                if not mime_type.startswith("image/") or not b64_data:
                    continue
                try:
                    raw_bytes = base64.b64decode(b64_data)
                except Exception:
                    return JSONResponse({"error": "Invalid image encoding."}, status_code=400)
                parts.append(types.Part.from_bytes(data=raw_bytes, mime_type=mime_type))

        if not parts:
            continue

        if not content and len(parts) > 0:
            parts.insert(0, types.Part.from_text(text="Analyze the attached image."))

        role = "user" if message.get("role") == "user" else "model"
        contents.append(types.Content(role=role, parts=parts))

    if not contents:
        return JSONResponse({"error": "No valid messages provided."}, status_code=400)

    try:
        client = get_genai_client()
        system_instruction = build_system_instruction()
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    tools=[types.Tool(google_search=types.GoogleSearch())],
                ),
            )
        except Exception:
            # Fallback without search tool if grounding is unavailable for the request/key
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                ),
            )
        answer = response.text or ""
        return JSONResponse({"reply": answer})
    except ValueError as err:
        return JSONResponse({"error": str(err)}, status_code=500)
    except Exception as err:
        return JSONResponse({"error": str(err)}, status_code=500)


app = Starlette(
    routes=[
        Route("/", home, methods=["GET"]),
        Route("/health", health, methods=["GET"]),
        Route("/api/chat", chat, methods=["POST"]),
    ]
)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
