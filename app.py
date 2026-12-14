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

      --sidebar-width: 260px;
      --content-max: 768px;
    }

    html[data-theme="dark"] {
      color-scheme: dark;
      --bg: #212121;
      --surface: #171717;
      --surface-elevated: #2F2F2F;
      --surface-hover: #2A2A2A;
      --border: rgba(255, 255, 255, 0.10);
      --border-subtle: rgba(255, 255, 255, 0.06);
      --text-primary: #ECECEC;
      --text-secondary: #B4B4B4;
      --text-muted: #8E8E8E;
      --accent: #7C9CFF;
      --accent-solid: #2563EB;
      --accent-solid-hover: #1D4ED8;
      --accent-soft: rgba(124, 156, 255, 0.14);
      --accent-glow: 0 0 36px rgba(124, 156, 255, 0.14);
      --send-bg: #FFFFFF;
      --send-fg: #0D0D0D;
      --user-bubble-bg: #2F2F2F;
      --user-bubble-fg: #ECECEC;
      --success: #34D399;
      --error: #F87171;
      --error-bg: rgba(248, 113, 113, 0.12);
      --error-border: rgba(248, 113, 113, 0.35);
      --code-bg: #141414;
      --code-header: #1E1E1E;
      --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.25);
      --shadow-md: 0 6px 20px rgba(0, 0, 0, 0.30), 0 2px 6px rgba(0, 0, 0, 0.20);
      --shadow-lg: 0 14px 38px rgba(0, 0, 0, 0.36), 0 4px 12px rgba(0, 0, 0, 0.22);
    }

    html[data-theme="light"] {
      color-scheme: light;
      --bg: #FFFFFF;
      --surface: #F9F9F9;
      --surface-elevated: #F4F4F4;
      --surface-hover: #ECECEC;
      --border: rgba(0, 0, 0, 0.10);
      --border-subtle: rgba(0, 0, 0, 0.06);
      --text-primary: #0D0D0D;
      --text-secondary: #5D5D5D;
      --text-muted: #8F8F8F;
      --accent: #2563EB;
      --accent-solid: #2563EB;
      --accent-solid-hover: #1D4ED8;
      --accent-soft: rgba(37, 99, 235, 0.10);
      --accent-glow: 0 0 36px rgba(37, 99, 235, 0.10);
      --send-bg: #0D0D0D;
      --send-fg: #FFFFFF;
      --user-bubble-bg: #F4F4F4;
      --user-bubble-fg: #0D0D0D;
      --success: #059669;
      --error: #DC2626;
      --error-bg: rgba(220, 38, 38, 0.08);
      --error-border: rgba(220, 38, 38, 0.28);
      --code-bg: #F8F8F8;
      --code-header: #EEEEEE;
      --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.05);
      --shadow-md: 0 6px 20px rgba(0, 0, 0, 0.07), 0 2px 6px rgba(0, 0, 0, 0.04);
      --shadow-lg: 0 12px 32px rgba(0, 0, 0, 0.09), 0 2px 8px rgba(0, 0, 0, 0.04);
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
      background: var(--bg);
    }

    /* Subtle Scrollbars */
    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb {
      background: color-mix(in srgb, var(--text-muted) 28%, transparent);
      border-radius: 999px;
    }
    ::-webkit-scrollbar-thumb:hover {
      background: color-mix(in srgb, var(--text-muted) 48%, transparent);
    }

    /* ==========================================================================
       3. COLLAPSIBLE SIDEBAR (In-session thread history)
       ========================================================================== */
    .sidebar {
      position: fixed;
      inset: 0 auto 0 0;
      width: var(--sidebar-width);
      background: var(--surface);
      border-right: 1px solid var(--border-subtle);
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
      background: rgba(0, 0, 0, 0.55);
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
      height: 56px;
      padding: 0 var(--space-3);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--space-2);
    }

    .sidebar-new-btn {
      flex: 1;
      height: 36px;
      display: inline-flex;
      align-items: center;
      gap: var(--space-2);
      padding: 0 10px;
      border-radius: var(--radius-sm);
      font-size: var(--text-sm);
      font-weight: 500;
      color: var(--text-primary);
    }

    .sidebar-new-btn:hover { background: var(--surface-hover); }

    .sidebar-search-wrap {
      padding: var(--space-1) var(--space-3) 0;
      position: relative;
    }

    .sidebar-search-icon {
      position: absolute;
      left: 22px;
      top: 50%;
      transform: translateY(-38%);
      width: 14px;
      height: 14px;
      color: var(--text-muted);
      pointer-events: none;
    }

    .sidebar-search {
      width: 100%;
      height: 34px;
      padding: 0 12px 0 32px;
      border-radius: 10px;
      border: 1px solid var(--border-subtle);
      background: var(--surface-elevated);
      color: var(--text-primary);
      font-family: inherit;
      font-size: var(--text-xs);
      outline: none;
    }

    .sidebar-search::placeholder { color: var(--text-muted); }
    .sidebar-search:focus { border-color: var(--border); }

    .sidebar-tabs {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 4px;
      margin: var(--space-2) var(--space-3) 0;
      padding: 3px;
      border-radius: 10px;
      background: var(--surface-elevated);
    }

    .sidebar-tab-btn {
      height: 28px;
      border-radius: 7px;
      font-size: var(--text-xs);
      font-weight: 500;
      color: var(--text-muted);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 4px;
    }

    .sidebar-tab-btn.is-active {
      background: var(--bg);
      color: var(--text-primary);
      box-shadow: var(--shadow-sm);
    }

    .sidebar-body {
      flex: 1;
      overflow-y: auto;
      padding: var(--space-3) var(--space-2);
    }

    .sidebar-group-label {
      font-size: 11px;
      font-weight: 600;
      color: var(--text-muted);
      letter-spacing: 0.02em;
      padding: var(--space-2) 10px var(--space-1);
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
      gap: 2px;
      border-radius: 10px;
      padding-right: 4px;
    }

    .history-row:hover,
    .history-row:focus-within {
      background: var(--surface-hover);
    }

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
      padding: 8px 8px 8px 10px;
      border-radius: 10px;
      font-size: 13.5px;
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
      gap: 1px;
      opacity: 0;
      transition: opacity var(--duration-fast) var(--ease-out);
    }

    .history-row:hover .history-actions,
    .history-row:focus-within .history-actions {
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
      background: linear-gradient(135deg, var(--accent-solid), #7C3AED);
      color: #FFFFFF;
      font-size: var(--text-xs);
      font-weight: 600;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      overflow: hidden;
    }

    .user-avatar-badge img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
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

    .modal-backdrop {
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

    /* Full-screen ChatGPT-style Auth Page */
    .auth-overlay {
      position: fixed;
      inset: 0;
      background:
        radial-gradient(640px 360px at 50% 8%, color-mix(in srgb, var(--accent) 18%, transparent), transparent 72%),
        var(--bg);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: var(--space-6) var(--space-4);
      overflow-y: auto;
      z-index: 70;
    }

    .auth-shell {
      width: 100%;
      max-width: 392px;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: var(--space-6);
      animation: fadeSlideIn var(--duration-base) var(--ease-out);
    }

    .auth-brand-head {
      display: flex;
      align-items: center;
      gap: var(--space-3);
    }

    .auth-brand-mark {
      width: 40px;
      height: 40px;
      border-radius: 12px;
      background: var(--accent-soft);
      border: 1px solid color-mix(in srgb, var(--accent) 35%, transparent);
      color: var(--accent);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      box-shadow: var(--accent-glow);
    }

    .auth-brand-name {
      font-size: var(--text-lg);
      font-weight: 700;
      letter-spacing: -0.02em;
      color: var(--text-primary);
    }

    .auth-card {
      width: 100%;
      padding: 28px 26px;
      border-radius: 20px;
      background: var(--surface);
      border: 1px solid var(--border);
      box-shadow: var(--shadow-lg);
      display: flex;
      flex-direction: column;
      gap: var(--space-4);
    }

    .auth-header {
      text-align: center;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }

    .auth-title {
      margin: 0;
      font-size: 24px;
      font-weight: 700;
      letter-spacing: -0.02em;
      color: var(--text-primary);
    }

    .auth-subtitle {
      margin: 0;
      font-size: var(--text-sm);
      color: var(--text-secondary);
      line-height: 1.45;
    }

    .auth-form-stack {
      display: flex;
      flex-direction: column;
      gap: var(--space-3);
    }

    .auth-field-group {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }

    .auth-field-label {
      font-size: var(--text-xs);
      font-weight: 500;
      color: var(--text-secondary);
      padding-left: 2px;
    }

    .auth-input-wrap {
      position: relative;
      display: flex;
      align-items: center;
    }

    .auth-input {
      width: 100%;
      height: 46px;
      padding: 0 14px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--text-primary);
      font-family: inherit;
      font-size: var(--text-sm);
      outline: none;
      transition: border-color var(--duration-fast) var(--ease-out), box-shadow var(--duration-fast) var(--ease-out);
    }

    .auth-input.has-trailing {
      padding-right: 44px;
    }

    .auth-input:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px var(--accent-soft);
    }

    .auth-eye-btn {
      position: absolute;
      right: 6px;
      width: 34px;
      height: 34px;
      border-radius: 8px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      color: var(--text-muted);
    }

    .auth-eye-btn:hover {
      color: var(--text-primary);
      background: var(--surface-elevated);
    }

    .auth-email-chip {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--space-2);
      padding: 10px 14px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--surface-elevated);
      font-size: var(--text-sm);
      color: var(--text-primary);
    }

    .auth-email-text {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      font-weight: 500;
    }

    .auth-link-btn {
      color: var(--accent);
      font-size: var(--text-xs);
      font-weight: 600;
      padding: 2px 4px;
      border-radius: 6px;
      flex-shrink: 0;
    }

    .auth-link-btn:hover {
      text-decoration: underline;
    }

    .auth-signup-profile {
      display: flex;
      align-items: center;
      gap: var(--space-3);
      padding: 10px 12px;
      border-radius: 12px;
      border: 1px solid var(--border-subtle);
      background: color-mix(in srgb, var(--accent) 6%, var(--surface-elevated));
    }

    .auth-avatar-preview {
      width: 38px;
      height: 38px;
      border-radius: 50%;
      background: linear-gradient(135deg, var(--accent-solid), #7C3AED);
      color: #FFFFFF;
      font-size: var(--text-sm);
      font-weight: 700;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }

    .auth-pill-btn {
      width: 100%;
      height: 46px;
      border-radius: var(--radius-pill);
      background: var(--accent-solid);
      color: #FFFFFF;
      font-size: var(--text-sm);
      font-weight: 600;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: var(--space-2);
      transition: background var(--duration-fast) var(--ease-out), transform var(--duration-fast) var(--ease-out);
    }

    .auth-pill-btn:hover:not(:disabled) {
      background: var(--accent-solid-hover);
    }

    .auth-pill-btn:disabled {
      opacity: 0.6;
      cursor: not-allowed;
    }

    .auth-switch-row {
      text-align: center;
      font-size: var(--text-xs);
      color: var(--text-secondary);
    }

    .auth-divider {
      display: flex;
      align-items: center;
      gap: var(--space-3);
      color: var(--text-muted);
      font-size: 11px;
      font-weight: 600;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }

    .auth-divider::before,
    .auth-divider::after {
      content: "";
      flex: 1;
      height: 1px;
      background: var(--border);
    }

    .auth-oauth-stack {
      display: flex;
      flex-direction: column;
      gap: var(--space-2);
    }

    .auth-oauth-btn {
      width: 100%;
      height: 44px;
      padding: 0 var(--space-4);
      border-radius: var(--radius-pill);
      border: 1px solid var(--border);
      background: var(--surface-elevated);
      color: var(--text-primary);
      font-size: var(--text-sm);
      font-weight: 500;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 10px;
      transition: border-color var(--duration-fast) var(--ease-out), background var(--duration-fast) var(--ease-out);
    }

    .auth-oauth-btn:hover:not(:disabled) {
      border-color: var(--accent);
      background: color-mix(in srgb, var(--accent) 8%, var(--surface-elevated));
    }

    .auth-oauth-btn:disabled {
      opacity: 0.6;
      cursor: not-allowed;
    }

    .auth-status-msg {
      min-height: 16px;
      font-size: var(--text-xs);
      color: var(--error);
      text-align: center;
      line-height: 1.4;
    }

    .auth-status-msg.is-success {
      color: var(--success);
    }

    .auth-legal {
      font-size: 11px;
      color: var(--text-muted);
      text-align: center;
      line-height: 1.5;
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
      height: 56px;
      flex-shrink: 0;
      background: transparent;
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
      gap: 4px;
      min-width: 0;
    }

    .icon-btn {
      width: 36px;
      height: 36px;
      border-radius: 10px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      color: var(--text-secondary);
      border: 1px solid transparent;
    }

    .icon-btn:hover {
      background: var(--surface-hover);
      color: var(--text-primary);
    }

    .brand-selector {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      height: 36px;
      padding: 0 10px;
      border-radius: 10px;
      min-width: 0;
      transition: background-color var(--duration-fast) var(--ease-out);
    }

    .brand-selector:hover {
      background: var(--surface-hover);
    }

    .brand-mark {
      width: 24px;
      height: 24px;
      border-radius: 7px;
      background: var(--accent-soft);
      color: var(--accent);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }

    .brand-mark .icon {
      width: 14px;
      height: 14px;
    }

    .brand-title {
      margin: 0;
      font-size: 16px;
      font-weight: 600;
      letter-spacing: -0.015em;
      color: var(--text-primary);
      white-space: nowrap;
    }

    .model-version-tag {
      font-size: 13px;
      font-weight: 500;
      color: var(--text-muted);
      white-space: nowrap;
    }

    .clear-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      height: 34px;
      padding: 0 10px;
      border-radius: 10px;
      color: var(--text-secondary);
      font-size: var(--text-xs);
      font-weight: 500;
    }

    .clear-btn[hidden] { display: none; }

    .clear-btn:hover {
      color: var(--text-primary);
      background: var(--surface-hover);
    }

    .clear-btn.is-confirm {
      background: var(--error-bg);
      color: var(--error);
    }

    .clear-btn-label { display: none; }
    .clear-btn.is-confirm .clear-btn-label { display: inline; }

    .temp-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      height: 34px;
      padding: 0 10px;
      border-radius: 10px;
      border: 1px solid transparent;
      color: var(--text-secondary);
      font-size: var(--text-xs);
      font-weight: 500;
    }

    .temp-btn:hover {
      background: var(--surface-hover);
      color: var(--text-primary);
    }

    .temp-btn.is-active {
      border-color: color-mix(in srgb, var(--accent) 45%, var(--border));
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
       5. CHAT VIEWPORT, CENTERED FRONT PAGE & MESSAGES
       ========================================================================== */
    .chat-scroll {
      flex: 1;
      overflow-y: auto;
      scroll-behavior: smooth;
      padding: var(--space-4) var(--space-4) var(--space-8);
      display: flex;
      flex-direction: column;
    }

    .main-column.is-empty .chat-scroll {
      flex: 0 0 auto;
      margin-top: auto;
      overflow: visible;
      padding: var(--space-4) var(--space-4) 24px;
    }

    .main-column.is-empty .composer-dock {
      margin-bottom: auto;
      background: none;
      padding-top: 0;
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
      padding: 0;
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      animation: fadeSlideIn var(--duration-base) var(--ease-out);
    }

    .welcome-emblem {
      width: 44px;
      height: 44px;
      border-radius: 50%;
      background: var(--surface-elevated);
      border: 1px solid var(--border);
      color: var(--text-primary);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      margin-bottom: 16px;
      box-shadow: var(--shadow-sm);
    }

    .welcome-title {
      margin: 0;
      font-size: 26px;
      font-weight: 600;
      line-height: 1.25;
      letter-spacing: -0.025em;
      color: var(--text-primary);
    }

    .front-suggestions {
      display: none;
      flex-wrap: wrap;
      justify-content: center;
      gap: 8px;
      max-width: var(--content-max);
      margin: 16px auto 0;
      animation: fadeSlideIn var(--duration-base) var(--ease-out);
    }

    .main-column.is-empty .front-suggestions {
      display: flex;
    }

    .main-column.is-empty .composer-disclaimer {
      display: none;
    }

    .suggestion-card {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      height: 38px;
      padding: 0 14px;
      border-radius: var(--radius-pill);
      background: transparent;
      border: 1px solid var(--border);
      color: var(--text-secondary);
      font-size: 13.5px;
      font-weight: 500;
      white-space: nowrap;
      transition: background-color var(--duration-fast) var(--ease-out),
                  border-color var(--duration-fast) var(--ease-out),
                  color var(--duration-fast) var(--ease-out);
    }

    .suggestion-card:hover {
      background: var(--surface-elevated);
      border-color: color-mix(in srgb, var(--text-muted) 45%, transparent);
      color: var(--text-primary);
    }

    .suggestion-card .icon { width: 16px; height: 16px; }
    .sug-blue { color: #60A5FA; }
    .sug-green { color: #34D399; }
    .sug-amber { color: #FBBF24; }
    .sug-violet { color: #A78BFA; }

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
      max-width: min(80%, 66ch);
      padding: 11px 16px;
      border-radius: 22px;
      background: var(--user-bubble-bg);
      color: var(--user-bubble-fg);
      font-size: 15.5px;
      line-height: 1.55;
      white-space: pre-wrap;
      word-break: break-word;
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
      gap: 6px;
      padding: 12px 12px 10px 18px;
      border-radius: 26px;
      background: var(--surface-elevated);
      border: 1px solid var(--border);
      box-shadow: var(--shadow-md);
      transition: border-color var(--duration-fast) var(--ease-out),
                  box-shadow var(--duration-fast) var(--ease-out);
    }

    .composer-box:focus-within,
    .composer-box.is-dragover {
      border-color: color-mix(in srgb, var(--text-muted) 45%, transparent);
      box-shadow: var(--shadow-lg);
    }

    .attachment-strip {
      display: none;
      flex-wrap: wrap;
      gap: var(--space-2);
      padding: var(--space-1) var(--space-1) 4px;
    }

    .attachment-strip.has-items { display: flex; }

    .attachment-chip {
      position: relative;
      width: 60px;
      height: 60px;
      border-radius: var(--radius-sm);
      overflow: hidden;
      border: 1px solid var(--border);
      background: var(--surface);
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
      background: rgba(0, 0, 0, 0.8);
      color: #FFFFFF;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }

    .attachment-remove .icon { width: 12px; height: 12px; }

    .composer-textarea {
      width: 100%;
      resize: none;
      border: none;
      background: transparent;
      color: var(--text-primary);
      font-family: inherit;
      font-size: 15.5px;
      line-height: 1.5;
      padding: 2px 6px 2px 0;
      min-height: 28px;
      max-height: 168px;
      overflow-y: auto;
      outline: none;
    }

    .composer-textarea::placeholder { color: var(--text-muted); }

    .composer-toolbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--space-2);
      padding-top: 2px;
    }

    .composer-tools-left,
    .composer-tools-right {
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .composer-tool-btn {
      height: 34px;
      padding: 0 10px;
      border-radius: var(--radius-pill);
      display: inline-flex;
      align-items: center;
      gap: 6px;
      color: var(--text-secondary);
      font-size: var(--text-xs);
      font-weight: 500;
      border: 1px solid transparent;
    }

    .composer-tool-btn:hover {
      background: color-mix(in srgb, var(--text-primary) 8%, transparent);
      color: var(--text-primary);
    }

    .composer-tool-btn .icon { width: 17px; height: 17px; }

    .composer-search-badge {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      height: 28px;
      padding: 0 10px;
      border-radius: var(--radius-pill);
      background: color-mix(in srgb, var(--accent) 12%, transparent);
      color: var(--accent);
      font-size: 12px;
      font-weight: 500;
      user-select: none;
    }

    .composer-search-badge .icon { width: 13px; height: 13px; }

    .send-btn {
      width: 34px;
      height: 34px;
      border-radius: var(--radius-pill);
      background: var(--send-bg);
      color: var(--send-fg);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }

    .send-btn:hover:not(:disabled) { opacity: 0.88; }
    .send-btn:disabled { opacity: 0.25; cursor: not-allowed; }

    .composer-footer {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: var(--space-3);
      padding: 8px var(--space-3) 0;
      font-size: 12px;
      color: var(--text-muted);
      min-height: 24px;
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
      .clear-btn-label { display: inline; }
    }

    @media (min-width: 768px) {
      .app-header { padding: 0 var(--space-5); }
      .chat-scroll { padding: var(--space-6) var(--space-6) var(--space-8); }
      .welcome-title { font-size: 30px; }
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
      :root { --content-max: 780px; }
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
  <script defer src="https://cdn.vercel-insights.com/v1/script.js"></script>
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
        <svg class="sidebar-search-icon" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="11" cy="11" r="7" />
          <path d="M21 21l-4.35-4.35" />
        </svg>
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
            <span id="user-status-label" class="user-status">Signed in</span>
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

    <div id="main-column" class="main-column is-empty">
      <header class="app-header">
        <div class="header-left">
          <button
            id="sidebar-toggle-btn"
            class="icon-btn"
            type="button"
            aria-label="Toggle history sidebar"
            aria-expanded="false"
            aria-controls="sidebar"
            title="Toggle sidebar"
          >
            <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
              <rect x="3" y="4" width="18" height="16" rx="2" />
              <path d="M9 4v16" />
            </svg>
          </button>

          <button
            id="header-new-btn"
            class="icon-btn"
            type="button"
            aria-label="New chat"
            title="New chat"
          >
            <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 20h9M16.5 3.5a2.1 2.1 0 013 3L7 19l-4 1 1-4 12.5-12.5z" />
            </svg>
          </button>

          <div class="brand-selector" title="Chat VJ powered by Gemini">
            <span class="brand-mark" aria-hidden="true">
              <svg class="icon" viewBox="0 0 24 24">
                <path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z" />
              </svg>
            </span>
            <h1 class="brand-title">Chat VJ</h1>
            <span class="model-version-tag">Gemini</span>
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

          <button id="clear-chat-btn" class="clear-btn" type="button" aria-label="Clear chat">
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
            <h2 id="welcome-title" class="welcome-title">What can I help with?</h2>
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
            <textarea
              id="composer-input"
              class="composer-textarea"
              rows="1"
              placeholder="Ask anything"
              aria-label="Message input"
            ></textarea>
            <div class="composer-toolbar">
              <div class="composer-tools-left">
                <button
                  id="attach-btn"
                  class="composer-tool-btn"
                  type="button"
                  aria-label="Upload image"
                  title="Attach image"
                >
                  <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M12 5v14M5 12h14" />
                  </svg>
                  <span>Attach</span>
                </button>
                <span class="composer-search-badge" title="Google Search grounding is active">
                  <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
                    <circle cx="12" cy="12" r="9" />
                    <path d="M3.6 9h16.8M3.6 15h16.8M12 3a14 14 0 010 18M12 3a14 14 0 000 18" />
                  </svg>
                  Search
                </span>
              </div>
              <div class="composer-tools-right">
                <button
                  id="send-btn"
                  class="send-btn"
                  type="submit"
                  aria-label="Send message"
                  disabled
                ></button>
              </div>
            </div>
          </div>

          <div class="front-suggestions" aria-label="Suggested prompts">
            <button class="suggestion-card" type="button" data-prompt="Explain how HTTPS and TLS handshakes work in simple terms.">
              <svg class="icon sug-blue" viewBox="0 0 24 24" aria-hidden="true">
                <circle cx="12" cy="12" r="9" />
                <path d="M9.5 9a2.5 2.5 0 015 0c0 1.5-2.5 2-2.5 3.5M12 16.5h.01" />
              </svg>
              Explain a concept
            </button>
            <button class="suggestion-card" type="button" data-prompt="Write a clean Python function to debounce async calls with an example.">
              <svg class="icon sug-green" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M16 18l6-6-6-6M8 6l-6 6 6 6" />
              </svg>
              Write code
            </button>
            <button class="suggestion-card" type="button" data-prompt="Summarize the key trade-offs between REST, GraphQL, and gRPC in a table.">
              <svg class="icon sug-amber" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M4 6h16M4 12h12M4 18h8" />
              </svg>
              Summarize &amp; compare
            </button>
            <button class="suggestion-card" type="button" data-prompt="Brainstorm 5 lightweight micro-SaaS ideas for developer productivity.">
              <svg class="icon sug-violet" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M9 18h6M10 22h4M12 2a7 7 0 00-4 12.7c.7.6 1 1.4 1 2.3h6c0-.9.3-1.7 1-2.3A7 7 0 0012 2z" />
              </svg>
              Brainstorm ideas
            </button>
          </div>

          <div class="composer-footer">
            <span class="composer-disclaimer">Chat VJ can make mistakes. Check important info.</span>
            <span id="composer-toast" class="toast" role="status" aria-live="polite"></span>
          </div>
        </form>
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

  <!-- ChatGPT-style Firebase Login / Sign-up Page -->
  <div id="auth-overlay" class="auth-overlay" role="dialog" aria-modal="true" aria-labelledby="auth-title" hidden>
    <div class="auth-shell">
      <div class="auth-brand-head">
        <span class="auth-brand-mark" aria-hidden="true">
          <svg class="icon" style="width:20px;height:20px" viewBox="0 0 24 24">
            <path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z" />
          </svg>
        </span>
        <span class="auth-brand-name">Chat VJ</span>
      </div>

      <div class="auth-card">
        <div class="auth-header">
          <h2 id="auth-title" class="auth-title">Welcome back</h2>
          <p id="auth-subtitle" class="auth-subtitle">Sign in to sync your chats securely with Firebase.</p>
        </div>

        <form id="auth-form" class="auth-form-stack" novalidate>
          <!-- Step 1: Email identifier -->
          <div id="auth-step-1" class="auth-form-stack">
            <div class="auth-field-group">
              <label class="auth-field-label" for="auth-email-input">Email address</label>
              <input
                id="auth-email-input"
                class="auth-input"
                type="email"
                autocomplete="email"
                placeholder="name@example.com"
              />
            </div>
            <button id="auth-continue-btn" class="auth-pill-btn" type="submit">Continue</button>
          </div>

          <!-- Step 2: Password (+ Display Name when creating an account) -->
          <div id="auth-step-2" class="auth-form-stack" hidden>
            <div class="auth-email-chip">
              <span id="auth-email-display" class="auth-email-text"></span>
              <button id="auth-edit-email-btn" class="auth-link-btn" type="button">Edit</button>
            </div>

            <div id="auth-signup-extra" class="auth-form-stack" hidden>
              <div class="auth-signup-profile">
                <span id="auth-avatar-preview" class="auth-avatar-preview" aria-hidden="true">VJ</span>
                <div style="min-width:0;flex:1">
                  <div style="font-size:12px;font-weight:600;color:var(--text-primary)">Your Chat VJ profile</div>
                  <div style="font-size:11px;color:var(--text-muted)">Unique private cloud history</div>
                </div>
              </div>
              <div class="auth-field-group">
                <label class="auth-field-label" for="auth-name-input">Full name</label>
                <input
                  id="auth-name-input"
                  class="auth-input"
                  type="text"
                  autocomplete="name"
                  placeholder="Your name (e.g. Vijay)"
                />
              </div>
            </div>

            <div id="auth-password-group" class="auth-field-group">
              <div style="display:flex;align-items:center;justify-content:space-between">
                <label class="auth-field-label" for="auth-password-input">Password</label>
                <button id="auth-forgot-btn" class="auth-link-btn" type="button">Forgot password?</button>
              </div>
              <div class="auth-input-wrap">
                <input
                  id="auth-password-input"
                  class="auth-input has-trailing"
                  type="password"
                  autocomplete="current-password"
                  placeholder="Enter your password"
                />
                <button id="auth-toggle-pw-btn" class="auth-eye-btn" type="button" aria-label="Show password">
                  <svg id="auth-eye-icon" class="icon" viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z" />
                    <circle cx="12" cy="12" r="3" />
                  </svg>
                </button>
              </div>
            </div>

            <button id="auth-submit-btn" class="auth-pill-btn" type="submit">Log in</button>
          </div>

          <div id="auth-error" class="auth-status-msg" role="alert"></div>
        </form>

        <div class="auth-switch-row">
          <span id="auth-switch-prefix">Don't have an account?</span>
          <button id="auth-switch-mode-btn" class="auth-link-btn" type="button">Sign up</button>
        </div>

        <div id="auth-social-section" class="auth-form-stack">
          <div class="auth-divider"><span>or</span></div>
          <div class="auth-oauth-stack">
            <button id="auth-google-btn" class="auth-oauth-btn" type="button">
              <svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true">
                <path fill="#FFC107" d="M43.6 20.1H42V20H24v8h11.3C33.6 32.7 29.2 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 8 3l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.6-.4-3.9z"/>
                <path fill="#FF3D00" d="M6.3 14.7l6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 8 3l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/>
                <path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.2 0-9.6-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/>
                <path fill="#1976D2" d="M43.6 20.1H42V20H24v8h11.3c-.8 2.3-2.3 4.3-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.6-.4-3.9z"/>
              </svg>
              Continue with Google
            </button>

            <button id="auth-guest-btn" class="auth-oauth-btn" type="button">
              <svg class="icon" viewBox="0 0 24 24" aria-hidden="true">
                <circle cx="12" cy="8" r="4" />
                <path d="M5 20a7 7 0 0114 0" />
              </svg>
              Continue as Guest
            </button>
          </div>
        </div>
      </div>

      <p class="auth-legal">
        Each account keeps an isolated private workspace in Firebase Firestore (<code>chat-vj</code>).
      </p>
    </div>
  </div>

  <script type="module">
    /* ========================================================================
       0. FIREBASE INITIALIZATION (Project: chat-vj)
       ======================================================================== */
    const FIREBASE_SDK_BASE = "https://www.gstatic.com/firebasejs/11.10.0";
    const firebaseConfig = {
      apiKey: "AIzaSyB3J7_OlritI_VN0jjpUmcaAt93N6kZTsE",
      authDomain: "chat-vj.firebaseapp.com",
      projectId: "chat-vj",
      storageBucket: "chat-vj.firebasestorage.app",
      messagingSenderId: "513111658849",
      appId: "1:513111658849:web:aee0bc342443806376f520",
      measurementId: "G-EX5DJEBHCT"
    };

    const LAST_UID_KEY = "chat_vj_last_uid";
    const GUEST_STORAGE_KEY = "chat_vj_state_v1";
    const FIRESTORE_GUEST_COLLECTION = "chat_vj_data";
    const FIRESTORE_GUEST_DOC_ID = "app";
    const FIRESTORE_USERS_COLLECTION = "chat_vj_users";

    const cloud = {
      ready: false,
      initStarted: false,
      hydrated: false,
      hasLocalMutations: false,
      isSyncing: false,
      syncPending: false,
      syncTimer: null,
      status: "local",
      statusReason: "",
      app: null,
      analytics: null,
      auth: null,
      authMod: null,
      db: null,
      fs: null,
      scopeUid: "guest",
      syncedThreadHashes: new Map(),
      syncedImageIds: new Set(),
      imageCache: new Map(),
    };

    const authUi = {
      mode: "login", // "login" | "signup" | "reset"
      step: 1,       // 1 = email, 2 = password/profile
      email: "",
      busy: false,
      showPassword: false,
    };

    /* ========================================================================
       1. STATE & PERSISTENCE (Firebase Firestore + per-account localStorage)
       ======================================================================== */
    function getActiveStorageKey() {
      return cloud.scopeUid && cloud.scopeUid !== "guest"
        ? `chat_vj_state_v2_${cloud.scopeUid}`
        : GUEST_STORAGE_KEY;
    }

    function getAppDocRef() {
      const { doc } = cloud.fs;
      if (cloud.scopeUid && cloud.scopeUid !== "guest") {
        return doc(cloud.db, FIRESTORE_USERS_COLLECTION, cloud.scopeUid);
      }
      return doc(cloud.db, FIRESTORE_GUEST_COLLECTION, FIRESTORE_GUEST_DOC_ID);
    }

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
      user: { name: "VJ User", email: "", photoURL: "", uid: "guest", provider: "guest" },
      loggedOut: false,
      modalContext: null,
      threads: [initialThread],
      activeThreadId: initialThread.id,
      messages: initialThread.messages,
      attachments: [],
    };

    function serializeMessage(m, threadId, msgIdx) {
      return {
        role: m.role === "user" ? "user" : "assistant",
        content: m.content || "",
        status: m.status || "done",
        error: m.error || "",
        time: (m.time instanceof Date ? m.time : new Date(m.time || Date.now())).toISOString(),
        images: (m.images || []).slice(0, 4).map((img, imgIdx) => {
          const id = img.id || `img_${threadId}_${msgIdx}_${imgIdx}`;
          if (!img.id) img.id = id;
          return {
            id,
            name: img.name || "image",
            mimeType: img.mimeType || "image/jpeg",
            data: img.data || "",
            previewUrl: img.previewUrl || "",
          };
        }),
      };
    }

    function serializeThreads(includeImages = true) {
      return state.threads.map((t) => ({
        id: t.id,
        group: t.group,
        title: t.title,
        archived: Boolean(t.archived),
        locked: Boolean(t.locked),
        messages: (t.messages || [])
          .filter((m) => m.status !== "loading")
          .map((m, idx) => {
            const sm = serializeMessage(m, t.id, idx);
            if (!includeImages) sm.images = [];
            return sm;
          }),
      }));
    }

    function updateSyncStatusLabel() {
      const label = document.getElementById("user-status-label");
      if (!label) return;
      if (state.loggedOut) {
        label.textContent = "Signed out";
        label.removeAttribute("title");
        return;
      }
      const identity = state.user?.email ? state.user.email : "Guest";
      if (cloud.status === "syncing") {
        label.textContent = `${identity} • Syncing…`;
        label.removeAttribute("title");
      } else if (cloud.status === "synced") {
        label.textContent = `${identity} • Cloud synced`;
        label.title = "All chats and settings are stored in Firebase (chat-vj)";
      } else if (cloud.status === "error") {
        label.textContent = `${identity} • Local only`;
        label.title = cloud.statusReason || "Firebase sync unavailable; using local cache";
      } else {
        label.textContent = state.user?.email ? state.user.email : "Signed in";
        label.removeAttribute("title");
      }
    }

    function saveLocalState() {
      const key = getActiveStorageKey();
      try {
        localStorage.setItem(LAST_UID_KEY, cloud.scopeUid || "guest");
        localStorage.setItem(
          key,
          JSON.stringify({
            theme: state.theme,
            lockPin: state.lockPin,
            user: state.user,
            sidebarTab: state.sidebarTab,
            loggedOut: Boolean(state.loggedOut),
            activeThreadId: state.activeThreadId,
            threads: serializeThreads(true),
          })
        );
      } catch {
        // Fallback: save metadata & text without large image blobs if storage quota is tight
        try {
          localStorage.setItem(
            key,
            JSON.stringify({
              theme: state.theme,
              lockPin: state.lockPin,
              user: state.user,
              sidebarTab: state.sidebarTab,
              loggedOut: Boolean(state.loggedOut),
              activeThreadId: state.activeThreadId,
              threads: serializeThreads(false),
            })
          );
        } catch {
          // Ignore if storage is disabled
        }
      }
    }

    function scheduleCloudSync(immediate = false) {
      if (!cloud.ready) return;
      clearTimeout(cloud.syncTimer);
      if (immediate) {
        void syncToFirestore();
        return;
      }
      cloud.syncTimer = setTimeout(() => {
        void syncToFirestore();
      }, 150);
    }

    function saveState(options = {}) {
      cloud.hasLocalMutations = true;
      saveLocalState();
      scheduleCloudSync(Boolean(options.immediate));
    }

    function applyHydratedState(parsed, preserveUnlockedIds = new Set()) {
      if (!parsed || typeof parsed !== "object") return;
      if (parsed.theme === "light" || parsed.theme === "dark") state.theme = parsed.theme;
      if (parsed.lockPin !== undefined) {
        state.lockPin = parsed.lockPin ? String(parsed.lockPin) : null;
      }
      if (parsed.user?.name) {
        state.user = {
          name: String(parsed.user.name),
          email: String(parsed.user.email || ""),
          photoURL: String(parsed.user.photoURL || ""),
          uid: String(parsed.user.uid || cloud.scopeUid || "guest"),
          provider: String(parsed.user.provider || (parsed.user.email ? "password" : "guest")),
        };
      }
      if (parsed.sidebarTab === "chats" || parsed.sidebarTab === "saved") {
        state.sidebarTab = parsed.sidebarTab;
      }
      if (typeof parsed.loggedOut === "boolean") {
        state.loggedOut = parsed.loggedOut;
      }
      if (Array.isArray(parsed.threads) && parsed.threads.length) {
        state.threads = parsed.threads.map((t) => {
          const locked = Boolean(t.locked);
          return {
            id: String(t.id),
            group: String(t.group || "Today"),
            title: String(t.title || "New conversation"),
            archived: Boolean(t.archived),
            locked,
            unlocked: !locked || preserveUnlockedIds.has(String(t.id)),
            messages: Array.isArray(t.messages)
              ? t.messages.map((m, mIdx) => ({
                  role: m.role === "user" ? "user" : "assistant",
                  content: String(m.content || ""),
                  status: m.status || "done",
                  error: m.error || "",
                  time: m.time ? new Date(m.time) : new Date(),
                  images: Array.isArray(m.images)
                    ? m.images.map((img, iIdx) => {
                        const imgId = img.id || `img_${t.id}_${mIdx}_${iIdx}`;
                        const cached = cloud.imageCache.get(imgId);
                        const data = img.data || cached?.data || "";
                        const mimeType = img.mimeType || cached?.mimeType || "image/jpeg";
                        const previewUrl =
                          img.previewUrl ||
                          cached?.previewUrl ||
                          (data ? `data:${mimeType};base64,${data}` : "");
                        if (data && !cached) {
                          cloud.imageCache.set(imgId, { id: imgId, name: img.name || "image", mimeType, data, previewUrl });
                        }
                        return {
                          id: imgId,
                          name: img.name || "image",
                          mimeType,
                          data,
                          previewUrl,
                        };
                      })
                    : [],
                }))
              : [],
          };
        });
        const activeExists = state.threads.some((t) => t.id === parsed.activeThreadId);
        state.activeThreadId = activeExists ? parsed.activeThreadId : state.threads[0].id;
        if (!state.isTempChat) {
          const active = state.threads.find((t) => t.id === state.activeThreadId) || state.threads[0];
          state.messages = active.messages;
        }
      }
    }

    function loadState() {
      try {
        const lastUid = localStorage.getItem(LAST_UID_KEY);
        if (lastUid) cloud.scopeUid = lastUid;
        const raw = localStorage.getItem(getActiveStorageKey());
        if (!raw) {
          // Show ChatGPT-style login/signup page on brand-new visit
          state.loggedOut = true;
          return;
        }
        const parsed = JSON.parse(raw);
        applyHydratedState(parsed);
      } catch {
        // Ignore corrupted saved state
      }
    }

    function hasMeaningfulLocalData() {
      if (state.threads.length > 1) return true;
      if (state.threads.some((t) => (t.messages || []).length > 0 || t.archived || t.locked || t.title !== "New conversation")) {
        return true;
      }
      if (state.theme !== "dark" || state.lockPin || (state.user?.name && state.user.name !== "VJ User")) {
        return true;
      }
      return false;
    }

    async function syncToFirestore() {
      if (!cloud.ready || !cloud.db || !cloud.fs) return;
      if (cloud.isSyncing) {
        cloud.syncPending = true;
        return;
      }

      cloud.isSyncing = true;
      cloud.status = "syncing";
      cloud.statusReason = "";
      updateSyncStatusLabel();

      try {
        const { collection, doc, setDoc, deleteDoc } = cloud.fs;
        const appDocRef = getAppDocRef();
        const threadsColRef = collection(appDocRef, "threads");
        const imagesColRef = collection(appDocRef, "images");
        const nowIso = new Date().toISOString();

        const currentThreadIds = new Set();
        const currentImageIds = new Set();

        for (let order = 0; order < state.threads.length; order += 1) {
          const t = state.threads[order];
          currentThreadIds.add(t.id);
          const threadImageIds = [];

          const cleanMessages = (t.messages || [])
            .filter((m) => m.status !== "loading")
            .map((m, mIdx) => {
              const sm = serializeMessage(m, t.id, mIdx);
              const imageRefs = [];

              for (const img of sm.images) {
                currentImageIds.add(img.id);
                threadImageIds.push(img.id);
                imageRefs.push({
                  id: img.id,
                  name: img.name,
                  mimeType: img.mimeType,
                });

                if (img.data || img.previewUrl) {
                  cloud.imageCache.set(img.id, img);
                }
              }

              return {
                role: sm.role,
                content: sm.content,
                status: sm.status,
                error: sm.error,
                time: sm.time,
                images: imageRefs,
              };
            });

          // Upload any images in this thread not yet stored in Firestore
          for (const imgId of threadImageIds) {
            if (cloud.syncedImageIds.has(imgId)) continue;
            const cachedImg = cloud.imageCache.get(imgId);
            if (!cachedImg || (!cachedImg.data && !cachedImg.previewUrl)) continue;
            await setDoc(doc(imagesColRef, imgId), {
              id: imgId,
              threadId: t.id,
              name: cachedImg.name || "image",
              mimeType: cachedImg.mimeType || "image/jpeg",
              data: cachedImg.data || "",
              previewUrl: cachedImg.previewUrl || "",
              createdAt: nowIso,
            });
            cloud.syncedImageIds.add(imgId);
          }

          const threadPayload = {
            id: t.id,
            group: String(t.group || "Today"),
            title: String(t.title || "New conversation"),
            archived: Boolean(t.archived),
            locked: Boolean(t.locked),
            order,
            messages: cleanMessages,
          };

          const hash = JSON.stringify(threadPayload);
          if (cloud.syncedThreadHashes.get(t.id) !== hash) {
            await setDoc(doc(threadsColRef, t.id), {
              ...threadPayload,
              updatedAt: nowIso,
            });
            cloud.syncedThreadHashes.set(t.id, hash);
          }
        }

        // Delete threads removed locally
        for (const prevThreadId of Array.from(cloud.syncedThreadHashes.keys())) {
          if (!currentThreadIds.has(prevThreadId)) {
            await deleteDoc(doc(threadsColRef, prevThreadId));
            cloud.syncedThreadHashes.delete(prevThreadId);
          }
        }

        // Delete orphan images no longer referenced by any thread
        for (const prevImgId of Array.from(cloud.syncedImageIds)) {
          if (!currentImageIds.has(prevImgId)) {
            await deleteDoc(doc(imagesColRef, prevImgId));
            cloud.syncedImageIds.delete(prevImgId);
            cloud.imageCache.delete(prevImgId);
          }
        }

        // Persist top-level app metadata
        await setDoc(appDocRef, {
          theme: state.theme,
          lockPin: state.lockPin || null,
          user: {
            name: state.user?.name || "VJ User",
            email: state.user?.email || "",
            photoURL: state.user?.photoURL || "",
            uid: cloud.scopeUid || "guest",
            provider: state.user?.provider || "guest",
          },
          activeThreadId: state.activeThreadId,
          sidebarTab: state.sidebarTab,
          loggedOut: Boolean(state.loggedOut),
          threadOrder: state.threads.map((t) => t.id),
          updatedAt: nowIso,
        });

        cloud.status = "synced";
        cloud.statusReason = "";
      } catch (err) {
        cloud.status = "error";
        cloud.statusReason = err?.code || err?.message || "Firebase sync failed";
        console.warn("Firebase sync error:", err);
      } finally {
        cloud.isSyncing = false;
        updateSyncStatusLabel();
        if (cloud.syncPending) {
          cloud.syncPending = false;
          void syncToFirestore();
        }
      }
    }

    async function loadStateFromCloud() {
      if (!cloud.ready || !cloud.db || !cloud.fs) return;
      const { collection, getDoc, getDocs } = cloud.fs;

      const appDocRef = getAppDocRef();
      const appSnap = await getDoc(appDocRef);

      if (!appSnap.exists()) {
        // First time setup: push any existing localStorage data into Firestore
        if (hasMeaningfulLocalData() || state.threads.length > 0) {
          await syncToFirestore();
        }
        cloud.hydrated = true;
        return;
      }

      const appData = appSnap.data() || {};
      const threadsSnap = await getDocs(collection(appDocRef, "threads"));
      const imagesSnap = await getDocs(collection(appDocRef, "images"));

      cloud.syncedImageIds.clear();
      imagesSnap.forEach((imgDoc) => {
        const d = imgDoc.data();
        if (d && d.id) {
          cloud.syncedImageIds.add(d.id);
          cloud.imageCache.set(d.id, {
            id: d.id,
            name: d.name || "image",
            mimeType: d.mimeType || "image/jpeg",
            data: d.data || "",
            previewUrl: d.previewUrl || (d.data ? `data:${d.mimeType || "image/jpeg"};base64,${d.data}` : ""),
          });
        }
      });

      const loadedThreads = [];
      cloud.syncedThreadHashes.clear();
      threadsSnap.forEach((tDoc) => {
        const d = tDoc.data();
        if (!d || !d.id) return;
        const threadPayload = {
          id: String(d.id),
          group: String(d.group || "Today"),
          title: String(d.title || "New conversation"),
          archived: Boolean(d.archived),
          locked: Boolean(d.locked),
          order: typeof d.order === "number" ? d.order : 9999,
          messages: Array.isArray(d.messages) ? d.messages : [],
        };
        const hashPayload = {
          id: threadPayload.id,
          group: threadPayload.group,
          title: threadPayload.title,
          archived: threadPayload.archived,
          locked: threadPayload.locked,
          order: threadPayload.order,
          messages: threadPayload.messages,
        };
        cloud.syncedThreadHashes.set(threadPayload.id, JSON.stringify(hashPayload));
        loadedThreads.push(threadPayload);
      });

      const orderMap = new Map();
      if (Array.isArray(appData.threadOrder)) {
        appData.threadOrder.forEach((id, idx) => orderMap.set(String(id), idx));
      }

      loadedThreads.sort((a, b) => {
        const oa = orderMap.has(a.id) ? orderMap.get(a.id) : a.order;
        const ob = orderMap.has(b.id) ? orderMap.get(b.id) : b.order;
        return oa - ob;
      });

      // Hydrate image payloads onto messages
      for (const t of loadedThreads) {
        t.messages = t.messages.map((m) => ({
          ...m,
          images: (m.images || []).map((imgRef) => {
            const cached = cloud.imageCache.get(imgRef.id);
            return cached || imgRef;
          }),
        }));
      }

      if (cloud.hasLocalMutations || state.isGenerating) {
        // User already interacted before cloud load finished; merge by syncing current state
        await syncToFirestore();
        cloud.hydrated = true;
        return;
      }

      const unlockedIds = new Set(
        state.threads.filter((t) => t.unlocked).map((t) => t.id)
      );

      applyHydratedState(
        {
          theme: appData.theme,
          lockPin: appData.lockPin,
          user: appData.user,
          sidebarTab: appData.sidebarTab,
          loggedOut: state.loggedOut ? true : appData.loggedOut,
          activeThreadId: appData.activeThreadId,
          threads: loadedThreads,
        },
        unlockedIds
      );

      saveLocalState();
      applyTheme(state.theme);
      renderUserFooter();
      renderSidebar();
      renderMessages();
      updateComposerControls();

      cloud.hydrated = true;
      cloud.status = "synced";
      cloud.statusReason = "";
      updateSyncStatusLabel();
    }

    function resetWorkspaceToEmpty() {
      const fresh = createEmptyThread();
      state.isTempChat = false;
      state.threads = [fresh];
      state.activeThreadId = fresh.id;
      state.messages = fresh.messages;
      state.attachments = [];
      state.lockPin = null;
      state.user = { name: "VJ User", email: "", photoURL: "", uid: "guest", provider: "guest" };
      cloud.syncedThreadHashes.clear();
      cloud.syncedImageIds.clear();
      cloud.imageCache.clear();
      cloud.hasLocalMutations = false;
      cloud.hydrated = false;
    }

    async function activateUserScope(fbUser, overrideName = "") {
      const nextUid = fbUser && !fbUser.isAnonymous ? fbUser.uid : "guest";
      const scopeChanged = cloud.scopeUid !== nextUid;
      cloud.scopeUid = nextUid;

      if (scopeChanged) {
        resetWorkspaceToEmpty();
        try {
          const raw = localStorage.getItem(getActiveStorageKey());
          if (raw) applyHydratedState(JSON.parse(raw));
        } catch {
          // Ignore local cache parse failure
        }
      }

      if (fbUser && !fbUser.isAnonymous) {
        const email = fbUser.email || "";
        const fallbackName = email ? email.split("@")[0] : "VJ User";
        state.user = {
          name: overrideName || fbUser.displayName || state.user?.name || fallbackName,
          email,
          photoURL: fbUser.photoURL || "",
          uid: fbUser.uid,
          provider: fbUser.providerData?.[0]?.providerId || "password",
        };
        state.loggedOut = false;
      } else {
        state.user = {
          name: overrideName || state.user?.name || "VJ User",
          email: "",
          photoURL: "",
          uid: "guest",
          provider: "guest",
        };
      }

      saveLocalState();
      applyTheme(state.theme);
      updateTempBanner();
      renderUserFooter();
      renderSidebar();
      renderMessages();
      updateComposerControls();

      if (cloud.ready && !state.loggedOut) {
        try {
          await loadStateFromCloud();
        } catch (err) {
          cloud.status = "error";
          cloud.statusReason = err?.code || err?.message || "Failed to load user workspace";
          updateSyncStatusLabel();
        }
      }
    }

    async function initFirebase() {
      if (cloud.initStarted) return;
      cloud.initStarted = true;

      try {
        const [appMod, analyticsMod, authMod, fsMod] = await Promise.all([
          import(`${FIREBASE_SDK_BASE}/firebase-app.js`),
          import(`${FIREBASE_SDK_BASE}/firebase-analytics.js`),
          import(`${FIREBASE_SDK_BASE}/firebase-auth.js`),
          import(`${FIREBASE_SDK_BASE}/firebase-firestore.js`),
        ]);

        cloud.app = appMod.initializeApp(firebaseConfig);
        cloud.db = fsMod.getFirestore(cloud.app);
        cloud.fs = fsMod;
        cloud.auth = authMod.getAuth(cloud.app);
        cloud.authMod = authMod;

        try {
          if (await analyticsMod.isSupported()) {
            cloud.analytics = analyticsMod.getAnalytics(cloud.app);
          }
        } catch {
          // Analytics may be blocked by browser privacy settings
        }

        if (typeof cloud.auth.authStateReady === "function") {
          await cloud.auth.authStateReady();
        }

        cloud.ready = true;

        const currentUser = cloud.auth.currentUser;
        if (currentUser && !currentUser.isAnonymous) {
          await activateUserScope(currentUser);
        } else {
          // Try anonymous auth silently for Guest Firestore access if enabled
          try {
            if (!currentUser) {
              await authMod.signInAnonymously(cloud.auth);
            }
          } catch {
            // Anonymous auth is optional; proceed with Firestore rules as configured
          }
          if (!state.loggedOut && cloud.scopeUid === "guest") {
            await loadStateFromCloud();
          }
        }
      } catch (err) {
        cloud.status = "error";
        cloud.statusReason = err?.code || err?.message || "Firebase initialization failed";
        updateSyncStatusLabel();
        console.warn("Firebase initialization error:", err);
      }
    }

    /* ========================================================================
       2. DOM REFERENCES & INLINE SVG TEMPLATES
       ======================================================================== */
    const el = {
      html: document.documentElement,
      mainColumn: document.getElementById("main-column"),
      headerNewBtn: document.getElementById("header-new-btn"),
      welcomeTitle: document.getElementById("welcome-title"),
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
      authTitle: document.getElementById("auth-title"),
      authSubtitle: document.getElementById("auth-subtitle"),
      authStep1: document.getElementById("auth-step-1"),
      authStep2: document.getElementById("auth-step-2"),
      authEmailInput: document.getElementById("auth-email-input"),
      authContinueBtn: document.getElementById("auth-continue-btn"),
      authEmailDisplay: document.getElementById("auth-email-display"),
      authEditEmailBtn: document.getElementById("auth-edit-email-btn"),
      authSignupExtra: document.getElementById("auth-signup-extra"),
      authAvatarPreview: document.getElementById("auth-avatar-preview"),
      authNameInput: document.getElementById("auth-name-input"),
      authPasswordGroup: document.getElementById("auth-password-group"),
      authPasswordInput: document.getElementById("auth-password-input"),
      authForgotBtn: document.getElementById("auth-forgot-btn"),
      authTogglePwBtn: document.getElementById("auth-toggle-pw-btn"),
      authEyeIcon: document.getElementById("auth-eye-icon"),
      authSubmitBtn: document.getElementById("auth-submit-btn"),
      authError: document.getElementById("auth-error"),
      authSwitchPrefix: document.getElementById("auth-switch-prefix"),
      authSwitchModeBtn: document.getElementById("auth-switch-mode-btn"),
      authSocialSection: document.getElementById("auth-social-section"),
      authGoogleBtn: document.getElementById("auth-google-btn"),
      authGuestBtn: document.getElementById("auth-guest-btn"),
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
      if (el.headerNewBtn) {
        el.headerNewBtn.style.display = open && window.innerWidth >= 1024 ? "none" : "inline-flex";
      }
      const isOverlay = window.innerWidth < 1024;
      el.sidebarBackdrop.classList.toggle("is-visible", open && isOverlay);
    }

    function getNameInitials(rawName) {
      const name = (rawName || "VJ User").trim();
      const parts = name.split(/\s+/).filter(Boolean);
      return parts.length >= 2
        ? (parts[0][0] + parts[1][0]).toUpperCase()
        : (name.slice(0, 2).toUpperCase() || "VJ");
    }

    function renderUserFooter() {
      const name = (state.user.name || "VJ User").trim();
      const initials = getNameInitials(name);
      if (state.user.photoURL) {
        el.userAvatarBadge.innerHTML = `<img src="${escapeHtml(state.user.photoURL)}" alt="${escapeHtml(name)}" referrerpolicy="no-referrer" />`;
      } else {
        el.userAvatarBadge.textContent = initials;
      }
      el.userNameLabel.textContent = name;
      if (el.welcomeTitle) {
        const first = name.split(/\s+/)[0];
        el.welcomeTitle.textContent =
          name && name !== "VJ User" && !state.loggedOut
            ? `What can I help with, ${first}?`
            : "What can I help with?";
      }
      el.authOverlay.hidden = !state.loggedOut;
      if (state.loggedOut) renderAuthScreen();
      updateSyncStatusLabel();
    }

    function setAuthMessage(msg = "", isSuccess = false) {
      el.authError.textContent = msg;
      el.authError.classList.toggle("is-success", Boolean(isSuccess));
    }

    function setAuthBusy(busy, label = null) {
      authUi.busy = busy;
      el.authContinueBtn.disabled = busy;
      el.authSubmitBtn.disabled = busy;
      el.authGoogleBtn.disabled = busy;
      el.authGuestBtn.disabled = busy;
      if (busy && label) {
        if (authUi.step === 1) el.authContinueBtn.textContent = label;
        else el.authSubmitBtn.textContent = label;
      } else {
        el.authContinueBtn.textContent = "Continue";
        if (authUi.mode === "signup") el.authSubmitBtn.textContent = "Create account";
        else if (authUi.mode === "reset") el.authSubmitBtn.textContent = "Send reset link";
        else el.authSubmitBtn.textContent = "Log in";
      }
    }

    function formatFirebaseAuthError(err) {
      const code = err?.code || "";
      if (code === "auth/invalid-email") return "Please enter a valid email address.";
      if (code === "auth/invalid-credential" || code === "auth/wrong-password" || code === "auth/user-not-found") {
        return "Incorrect email or password. Please try again.";
      }
      if (code === "auth/email-already-in-use") {
        return "An account with this email already exists. Switch to Log in.";
      }
      if (code === "auth/weak-password") {
        return "Password must be at least 6 characters long.";
      }
      if (code === "auth/too-many-requests") {
        return "Too many attempts. Please wait a moment and try again.";
      }
      if (code === "auth/popup-closed-by-user" || code === "auth/cancelled-popup-request") {
        return "Sign-in popup was closed before completing.";
      }
      if (code === "auth/operation-not-allowed") {
        return "Enable this sign-in method in Firebase Console (Authentication → Sign-in method), or use Continue as Guest.";
      }
      if (code === "auth/unauthorized-domain") {
        return "Add this domain to Firebase Console → Authentication → Settings → Authorized domains.";
      }
      if (code === "auth/network-request-failed") {
        return "Network error. Check your internet connection and try again.";
      }
      return err?.message || "Authentication failed. Please try again.";
    }

    function renderAuthScreen() {
      const isStep1 = authUi.step === 1;
      el.authStep1.hidden = !isStep1;
      el.authStep2.hidden = isStep1;
      el.authSocialSection.hidden = !isStep1;

      if (authUi.mode === "signup") {
        el.authTitle.textContent = isStep1 ? "Create your account" : "Set up your account";
        el.authSubtitle.textContent = isStep1
          ? "Start a unique private Chat VJ workspace synced across devices."
          : "Choose your display name and a secure password.";
        el.authSwitchPrefix.textContent = "Already have an account?";
        el.authSwitchModeBtn.textContent = "Log in";
      } else if (authUi.mode === "reset") {
        el.authTitle.textContent = "Reset your password";
        el.authSubtitle.textContent = "We'll send a password reset email to your address.";
        el.authSwitchPrefix.textContent = "Remember your password?";
        el.authSwitchModeBtn.textContent = "Back to Log in";
      } else {
        el.authTitle.textContent = isStep1 ? "Welcome back" : "Enter your password";
        el.authSubtitle.textContent = isStep1
          ? "Log in to your Chat VJ account or continue as a guest."
          : "Sign in to restore your synced conversations.";
        el.authSwitchPrefix.textContent = "Don't have an account?";
        el.authSwitchModeBtn.textContent = "Sign up";
      }

      if (!isStep1) {
        el.authEmailDisplay.textContent = authUi.email;
        el.authSignupExtra.hidden = authUi.mode !== "signup";
        el.authPasswordGroup.hidden = authUi.mode === "reset";
        el.authForgotBtn.hidden = authUi.mode !== "login";
        el.authPasswordInput.autocomplete = authUi.mode === "signup" ? "new-password" : "current-password";
        el.authPasswordInput.placeholder = authUi.mode === "signup" ? "Create a password (6+ chars)" : "Enter your password";
        el.authAvatarPreview.textContent = getNameInitials(el.authNameInput.value || authUi.email.split("@")[0] || "VJ");
      }

      if (!authUi.busy) setAuthBusy(false);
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
            ? "No saved chats yet. Use the Archive button on any chat."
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

    function compressImageDataUrl(dataUrl, mimeType, maxSide = 1280) {
      return new Promise((resolve) => {
        const img = new Image();
        img.onload = () => {
          const scale = Math.min(1, maxSide / Math.max(img.width, img.height));
          if (scale === 1 && dataUrl.length < 550_000) {
            resolve({ dataUrl, mimeType });
            return;
          }
          const canvas = document.createElement("canvas");
          canvas.width = Math.max(1, Math.round(img.width * scale));
          canvas.height = Math.max(1, Math.round(img.height * scale));
          const ctx = canvas.getContext("2d");
          ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
          const outMime = mimeType === "image/png" && dataUrl.length < 550_000 ? "image/png" : "image/jpeg";
          let resultUrl = canvas.toDataURL(outMime, 0.82);
          if (resultUrl.length > 650_000) {
            resultUrl = canvas.toDataURL("image/jpeg", 0.68);
          }
          resolve({ dataUrl: resultUrl, mimeType: resultUrl.startsWith("data:image/png") ? "image/png" : "image/jpeg" });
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
        el.mainColumn.classList.remove("is-empty");
        el.clearBtn.hidden = true;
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
      el.mainColumn.classList.toggle("is-empty", !hasMessages);
      el.clearBtn.hidden = !hasMessages;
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

    function clearConversation(skipConfirm = false) {
      const thread = getActiveThread();
      if (!thread || !thread.messages.length) {
        showToast("Chat is already empty");
        return;
      }
      if (state.isGenerating) return;
      if (!skipConfirm && !state.clearConfirming) {
        state.clearConfirming = true;
        el.clearBtn.classList.add("is-confirm");
        el.clearLabel.textContent = "Confirm?";
        el.clearBtn.setAttribute("aria-label", "Confirm clear chat");
        state.clearConfirmTimer = setTimeout(resetClearConfirm, 3000);
        return;
      }

      resetClearConfirm();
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
      showToast("Chat cleared");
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
        clearConversation(true);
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
    el.clearBtn.addEventListener("click", () => clearConversation(false));

    el.sidebarNew.addEventListener("click", startNewThread);
    el.headerNewBtn.addEventListener("click", startNewThread);
    el.lockNewChatBtn.addEventListener("click", startNewThread);

    el.tabChats.addEventListener("click", () => {
      state.sidebarTab = "chats";
      saveState();
      renderSidebar();
    });
    el.tabSaved.addEventListener("click", () => {
      state.sidebarTab = "saved";
      saveState();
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

    el.logoutBtn.addEventListener("click", async () => {
      state.loggedOut = true;
      state.threads.forEach((t) => {
        if (t.locked) t.unlocked = false;
      });
      saveState({ immediate: true });
      if (cloud.ready && cloud.auth && cloud.authMod && cloud.auth.currentUser && !cloud.auth.currentUser.isAnonymous) {
        try {
          await cloud.authMod.signOut(cloud.auth);
        } catch {
          // Ignore signOut error
        }
      }
      authUi.mode = "login";
      authUi.step = 1;
      authUi.email = state.user?.email || "";
      el.authEmailInput.value = authUi.email;
      el.authPasswordInput.value = "";
      el.authNameInput.value = "";
      setAuthMessage("");
      renderSidebar();
      renderMessages();
      renderUserFooter();
      setTimeout(() => el.authEmailInput.focus(), 20);
    });

    el.authSwitchModeBtn.addEventListener("click", () => {
      if (authUi.busy) return;
      if (authUi.mode === "reset") {
        authUi.mode = "login";
        authUi.step = 2;
      } else {
        authUi.mode = authUi.mode === "login" ? "signup" : "login";
      }
      setAuthMessage("");
      renderAuthScreen();
      setTimeout(() => {
        (authUi.step === 1 ? el.authEmailInput : (authUi.mode === "signup" ? el.authNameInput : el.authPasswordInput)).focus();
      }, 20);
    });

    el.authEditEmailBtn.addEventListener("click", () => {
      if (authUi.busy) return;
      if (authUi.mode === "reset") authUi.mode = "login";
      authUi.step = 1;
      el.authPasswordInput.value = "";
      setAuthMessage("");
      renderAuthScreen();
      setTimeout(() => el.authEmailInput.focus(), 20);
    });

    el.authForgotBtn.addEventListener("click", () => {
      if (authUi.busy) return;
      authUi.mode = "reset";
      authUi.step = 2;
      setAuthMessage("");
      renderAuthScreen();
    });

    el.authTogglePwBtn.addEventListener("click", () => {
      authUi.showPassword = !authUi.showPassword;
      el.authPasswordInput.type = authUi.showPassword ? "text" : "password";
      el.authTogglePwBtn.setAttribute("aria-label", authUi.showPassword ? "Hide password" : "Show password");
      el.authEyeIcon.innerHTML = authUi.showPassword
        ? '<path d="M17.94 17.94A10.9 10.9 0 0112 19c-7 0-11-7-11-7a21.8 21.8 0 015.06-5.94M9.9 4.24A10.9 10.9 0 0112 4c7 0 11 7 11 7a21.8 21.8 0 01-3.17 4.49M1 1l22 22"/>'
        : '<path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z"/><circle cx="12" cy="12" r="3"/>';
    });

    el.authNameInput.addEventListener("input", () => {
      el.authAvatarPreview.textContent = getNameInitials(el.authNameInput.value || authUi.email.split("@")[0] || "VJ");
    });

    el.authForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (authUi.busy) return;
      setAuthMessage("");

      if (authUi.step === 1) {
        const email = el.authEmailInput.value.trim();
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
          setAuthMessage("Please enter a valid email address.");
          el.authEmailInput.focus();
          return;
        }
        authUi.email = email;
        authUi.step = 2;
        renderAuthScreen();
        setTimeout(() => {
          (authUi.mode === "signup" ? el.authNameInput : el.authPasswordInput).focus();
        }, 20);
        return;
      }

      if (!cloud.ready || !cloud.auth || !cloud.authMod) {
        setAuthMessage("Firebase Auth is still connecting. Please try again or Continue as Guest.");
        return;
      }

      if (authUi.mode === "reset") {
        setAuthBusy(true, "Sending…");
        try {
          await cloud.authMod.sendPasswordResetEmail(cloud.auth, authUi.email);
          setAuthMessage(`Password reset email sent to ${authUi.email}.`, true);
        } catch (err) {
          setAuthMessage(formatFirebaseAuthError(err));
        } finally {
          setAuthBusy(false);
        }
        return;
      }

      const password = el.authPasswordInput.value;
      if (authUi.mode === "signup") {
        const fullName = el.authNameInput.value.trim();
        if (!fullName) {
          setAuthMessage("Please enter your name.");
          el.authNameInput.focus();
          return;
        }
        if (password.length < 6) {
          setAuthMessage("Password must be at least 6 characters.");
          el.authPasswordInput.focus();
          return;
        }
        setAuthBusy(true, "Creating account…");
        try {
          const cred = await cloud.authMod.createUserWithEmailAndPassword(cloud.auth, authUi.email, password);
          await cloud.authMod.updateProfile(cred.user, { displayName: fullName });
          await activateUserScope(cred.user, fullName);
          saveState({ immediate: true });
          showToast(`Welcome, ${fullName}!`);
          el.composerInput.focus();
        } catch (err) {
          setAuthMessage(formatFirebaseAuthError(err));
        } finally {
          setAuthBusy(false);
        }
        return;
      }

      if (!password) {
        setAuthMessage("Please enter your password.");
        el.authPasswordInput.focus();
        return;
      }

      setAuthBusy(true, "Signing in…");
      try {
        const cred = await cloud.authMod.signInWithEmailAndPassword(cloud.auth, authUi.email, password);
        await activateUserScope(cred.user);
        showToast(`Signed in as ${state.user.name}`);
        el.composerInput.focus();
      } catch (err) {
        setAuthMessage(formatFirebaseAuthError(err));
      } finally {
        setAuthBusy(false);
      }
    });

    el.authGoogleBtn.addEventListener("click", async () => {
      if (authUi.busy) return;
      setAuthMessage("");
      if (!cloud.ready || !cloud.auth || !cloud.authMod) {
        setAuthMessage("Firebase Auth is still connecting. Please try again.");
        return;
      }
      setAuthBusy(true);
      try {
        const provider = new cloud.authMod.GoogleAuthProvider();
        provider.setCustomParameters({ prompt: "select_account" });
        const result = await cloud.authMod.signInWithPopup(cloud.auth, provider);
        await activateUserScope(result.user);
        showToast(`Signed in as ${state.user.name}`);
        el.composerInput.focus();
      } catch (err) {
        setAuthMessage(formatFirebaseAuthError(err));
      } finally {
        setAuthBusy(false);
      }
    });

    el.authGuestBtn.addEventListener("click", async () => {
      if (authUi.busy) return;
      setAuthMessage("");
      state.loggedOut = false;
      await activateUserScope(null);
      saveState({ immediate: true });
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
        closeModal();
        resetClearConfirm();
        if (window.innerWidth < 1024 && state.sidebarOpen) setSidebarOpen(false);
      }
    });

    window.addEventListener("online", () => {
      state.isOffline = false;
      updateComposerControls();
      if (cloud.ready) {
        void syncToFirestore();
      } else {
        void initFirebase();
      }
    });

    window.addEventListener("offline", () => {
      state.isOffline = true;
      updateComposerControls();
    });

    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "hidden" && cloud.ready && cloud.syncTimer) {
        clearTimeout(cloud.syncTimer);
        cloud.syncTimer = null;
        void syncToFirestore();
      }
    });

    loadState();
    applyTheme(state.theme);
    setSidebarOpen(state.sidebarOpen);
    updateTempBanner();
    renderUserFooter();
    renderSidebar();
    renderMessages();
    updateComposerControls();
    void initFirebase();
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
