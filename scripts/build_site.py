#!/usr/bin/env python3
# Copyright 2026 Daniel Morris
# SPDX-License-Identifier: Apache-2.0
"""Generate the static documentation portal for rattle-async (`site/`)."""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

from site_kit import (
    SEARCH_AND_PROOF_JS,
    SYNTAX_CSS,
    highlight_rattle,
    load_rejected_bug,
    parse_crate_apis,
    render_code_block,
    trim_compiler_output,
)

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"

CRATE_ORDER = [
    ("rattle_async", "rattle_async"),
    ("core", "rattle_async_core"),
    ("sync", "rattle_async_sync"),
    ("channels", "rattle_async_channels"),
    ("metrics", "rattle_async_metrics"),
    ("executor", "rattle_async_executor"),
    ("sim", "rattle_async_sim"),
    ("sim_net", "rattle_async_sim_net"),
    ("io", "rattle_async_io"),
    ("reactor", "rattle_async_reactor"),
    ("net", "rattle_async_net"),
    ("dns", "rattle_async_dns"),
    ("fs", "rattle_async_fs"),
    ("uring", "rattle_async_uring"),
]

TUTORIAL_CHAPTERS = [
    ("tutorial/index.html", "Overview"),
    ("tutorial/setup.html", "Setup"),
    ("tutorial/hello.html", "Hello Mini-Redis"),
    ("tutorial/spawning.html", "Spawning"),
    ("tutorial/shared-state.html", "Shared State"),
    ("tutorial/channels.html", "Channels"),
    ("tutorial/io.html", "I/O"),
    ("tutorial/framing.html", "Framing"),
    ("tutorial/async-in-depth.html", "Async in Depth"),
    ("tutorial/select-and-streams.html", "Select and Streams"),
]

TOPIC_GUIDES = [
    ("topics/bridging.html", "Bridging with Sync Code"),
    ("topics/shutdown.html", "Graceful Shutdown"),
    ("topics/testing.html", "Deterministic Testing"),
    ("topics/observability.html", "Metrics and Task Dumps"),
    ("topics/glossary.html", "Glossary"),
]

REFERENCE_PAGES = [
    ("api.html", "API Reference"),
    ("from-tokio.html", "Coming from Tokio"),
    ("architecture.html", "Architecture"),
    ("proofs.html", "Formal Proofs"),
    ("benchmarks.html", "Benchmarks"),
]


def rel_prefix(rel_path: str) -> str:
    depth = rel_path.count("/")
    return "../" * depth


def slugify(text: str) -> str:
    s = re.sub(r"<[^>]+>", "", text).lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "section"


def add_heading_ids(body: str) -> tuple[str, list[tuple[str, str]]]:
    toc: list[tuple[str, str]] = []

    def repl(m: re.Match[str]) -> str:
        inner = m.group(1)
        plain = re.sub(r"<[^>]+>", "", inner)
        sid = slugify(plain)
        toc.append((sid, plain))
        return f'<h2 id="{sid}">{inner}</h2>'

    updated = re.sub(r"<h2>(.*?)</h2>", repl, body)
    return updated, toc


def code_block(code: str, lang: str = "rattle", filename: str = "") -> str:
    return render_code_block(code, lang=lang, filename=filename)


def render_header(rel_path: str, active_nav: str) -> str:
    p = rel_prefix(rel_path)
    links = [
        ("tutorial/index.html", "Tutorial", "tutorial"),
        ("topics/bridging.html", "Topics", "topics"),
        ("api.html", "API", "api"),
        ("proofs.html", "Proofs", "proofs"),
        ("benchmarks.html", "Benchmarks", "benchmarks"),
    ]
    nav_html = []
    for href, label, key in links:
        cls = ' class="is-active"' if key == active_nav else ""
        nav_html.append(f'<a href="{p}{href}"{cls}>{label}</a>')
    return f"""<div class="stack-bar" role="navigation" aria-label="Rattle ecosystem">
  <div class="stack-bar-inner">
    <a class="stack-brand" href="https://x.com/danielmorris" target="_blank" rel="noopener noreferrer">@danielmorris</a>
    <nav class="stack-links">
    <a href="https://danieljohnmorris.github.io/rattle-async/" class="is-active">rattle-async</a>
    <a href="https://danieljohnmorris.github.io/rattle-tls/">rattle-tls</a>
    <a href="https://danieljohnmorris.github.io/rattle-pg/">rattle-pg</a>
    <a href="https://danieljohnmorris.github.io/rattle-migrate/">rattle-migrate</a>
    <a href="https://danieljohnmorris.github.io/rattle-jobs/">rattle-jobs</a>
    <a href="https://danieljohnmorris.github.io/rattle-probe/">rattle-probe</a>
    <a href="https://danieljohnmorris.github.io/rattle-prop/">rattle-prop</a>
    <a href="https://danieljohnmorris.github.io/rattle-cli/">rattle-cli</a>
    <a href="https://maraca.dev">maraca.dev</a>
    <a href="https://rattle-lang.org">rattle-lang.org</a>
    </nav>
  </div>
</div>
<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="{p}index.html" aria-label="rattle-async home">
      <img class="brand-logo logo-light" src="{p}assets/logo.svg" alt="rattle-async" height="28">
      <img class="brand-logo logo-dark" src="{p}assets/logo-dark.svg" alt="rattle-async" height="28">
    </a>
    <nav class="top-nav" aria-label="Primary">
      {"".join(nav_html)}
    </nav>
    <div class="header-actions">
      <button type="button" class="search-trigger" id="search-trigger" aria-label="Search documentation and API">
        <span>Search</span><span class="search-kbd">&#8984;K</span>
      </button>
      <a class="icon-link" href="https://danieljohnmorris.github.io/rattle-tls/">rattle-tls</a>
      <a class="icon-link" href="https://github.com/danieljohnmorris/rattle-async">GitHub</a>
      <button type="button" class="theme-toggle" id="theme-toggle" aria-label="Toggle color theme">Theme</button>
      <button type="button" class="menu-toggle" id="menu-toggle" aria-label="Toggle navigation" aria-expanded="false">Menu</button>
    </div>
  </div>
  <div class="mobile-drawer" id="mobile-drawer" hidden>
    <nav class="mobile-nav" aria-label="Mobile navigation">
      {"".join(nav_html)}
      <a href="{p}architecture.html">Architecture</a>
      <a href="{p}from-tokio.html">Coming from Tokio</a>
      <a href="https://danieljohnmorris.github.io/rattle-tls/">rattle-tls</a>
      <a href="https://github.com/danieljohnmorris/rattle-async">GitHub</a>
    </nav>
  </div>
</header>"""


def render_footer(rel_path: str) -> str:
    p = rel_prefix(rel_path)
    return f"""<footer class="site-footer">
  <div class="footer-inner">
    <div class="footer-col">
      <div class="footer-title">rattle-async</div>
      <p class="footer-note">Asynchronous networking runtime for Rattle. Apache-2.0 licensed.</p>
    </div>
    <div class="footer-col">
      <div class="footer-heading">Documentation</div>
      <a href="{p}tutorial/index.html">Mini-Redis Tutorial</a>
      <a href="{p}topics/bridging.html">Topic Guides</a>
      <a href="{p}api.html">API Reference</a>
      <a href="{p}from-tokio.html">Coming from Tokio</a>
      <a href="{p}architecture.html">Architecture</a>
    </div>
    <div class="footer-col">
      <div class="footer-heading">Verification</div>
      <a href="{p}proofs.html">Formal Proofs &amp; Claims</a>
      <a href="{p}benchmarks.html">Benchmarks</a>
      <a href="https://github.com/danieljohnmorris/rattle-async/blob/main/SECURITY.md">Security Policy</a>
      <a href="https://github.com/danieljohnmorris/rattle-async/blob/main/ROADMAP.md">Roadmap</a>
    </div>
    <div class="footer-col">
      <div class="footer-heading">Ecosystem</div>
      <a href="https://danieljohnmorris.github.io/rattle-tls/">rattle-tls (TLS 1.3)</a>
      <a href="https://danieljohnmorris.github.io/rattle-pg/">rattle-pg (PostgreSQL)</a>
      <a href="https://github.com/danieljohnmorris/rattle-jobs">rattle-jobs (Job Queue)</a>
      <a href="https://github.com/danieljohnmorris/rattle-migrate">rattle-migrate (Migrations)</a>
      <a href="https://github.com/danieljohnmorris/rattle-probe">rattle-probe (TLS/PQ CLI)</a>
      <a href="https://maraca.dev">maraca.dev registry</a>
      <a href="https://rattle-lang.org">rattle-lang.org</a>
      <a href="https://github.com/danieljohnmorris/rattle-async">GitHub repository</a>
      <a href="https://github.com/danieljohnmorris/rattle-async/releases">Releases</a>
    </div>
  </div>
</footer>"""


def render_shell(
    rel_path: str,
    title: str,
    description: str,
    active_nav: str,
    main_html: str,
    body_class: str = "",
) -> str:
    p = rel_prefix(rel_path)
    page_title = title if title == "rattle-async" else f"{title} | rattle-async"
    cls_attr = f' class="{body_class}"' if body_class else ""
    return f"""<!DOCTYPE html>
<html lang="en" data-root="{p}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(page_title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <meta property="og:title" content="{html.escape(page_title)}">
  <meta property="og:description" content="{html.escape(description)}">
  <meta property="og:image" content="https://danieljohnmorris.github.io/rattle-async/assets/social-preview.png">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="stylesheet" href="{p}styles.css">
  <script>
    (function () {{
      try {{
        var q = window.location.search;
        var saved = q.indexOf("theme=dark") !== -1 ? "dark" : (q.indexOf("theme=light") !== -1 ? "light" : localStorage.getItem("ra-theme"));
        var dark = saved ? saved === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
        if (dark) document.documentElement.setAttribute("data-theme", "dark");
      }} catch (e) {{}}
    }})();
  </script>
</head>
<body{cls_attr}>
  <a class="skip-link" href="#content">Skip to content</a>
  {render_header(rel_path, active_nav)}
  {main_html}
  {render_footer(rel_path)}
  <div class="search-backdrop" id="search-backdrop" hidden>
    <div class="search-dialog" role="dialog" aria-modal="true" aria-label="Search rattle-async docs">
      <div class="search-input-row">
        <input class="search-input" id="search-input" type="search" placeholder="Search guides, proofs, and public API symbols..." autocomplete="off">
        <button type="button" class="copy-btn" id="search-close">Esc</button>
      </div>
      <div class="search-results" id="search-results"></div>
    </div>
  </div>
  <script src="{p}app.js"></script>
</body>
</html>
"""


def render_sidebar(rel_path: str) -> str:
    p = rel_prefix(rel_path)

    def section(heading: str, items: list[tuple[str, str]]) -> str:
        rows = []
        for href, label in items:
            cls = ' class="is-current"' if href == rel_path else ""
            rows.append(f'<li><a href="{p}{href}"{cls}>{html.escape(label)}</a></li>')
        return f'<div class="side-group"><div class="side-title">{html.escape(heading)}</div><ul>{"".join(rows)}</ul></div>'

    return (
        '<aside class="docs-sidebar" id="docs-sidebar" aria-label="Documentation sections">'
        + section("Tutorial", TUTORIAL_CHAPTERS)
        + section("Topics", TOPIC_GUIDES)
        + section("Reference", REFERENCE_PAGES)
        + "</aside>"
    )


def render_doc_page(
    rel_path: str,
    title: str,
    lead: str,
    active_nav: str,
    body_html: str,
    sequence: list[tuple[str, str]] | None = None,
) -> str:
    p = rel_prefix(rel_path)
    body_with_ids, toc = add_heading_ids(body_html)

    pager_html = ""
    if sequence:
        idx = next((i for i, (href, _) in enumerate(sequence) if href == rel_path), -1)
        if idx >= 0:
            prev_link = ""
            next_link = ""
            if idx > 0:
                ph, pl = sequence[idx - 1]
                prev_link = f'<a class="pager-link prev" href="{p}{ph}"><span class="pager-dir">Previous</span><span class="pager-label">{html.escape(pl)}</span></a>'
            if idx + 1 < len(sequence):
                nh, nl = sequence[idx + 1]
                next_link = f'<a class="pager-link next" href="{p}{nh}"><span class="pager-dir">Next</span><span class="pager-label">{html.escape(nl)}</span></a>'
            pager_html = f'<nav class="doc-pager" aria-label="Chapter navigation">{prev_link}{next_link}</nav>'

    toc_html = ""
    if toc:
        items = "".join(f'<li><a href="#{sid}">{html.escape(label)}</a></li>' for sid, label in toc)
        toc_html = f'<aside class="docs-toc" aria-label="On this page"><div class="toc-title">On this page</div><ul>{items}</ul></aside>'

    main_html = f"""<div class="docs-shell">
  {render_sidebar(rel_path)}
  <main id="content" class="docs-article">
    <button type="button" class="sidebar-toggle" id="sidebar-toggle" aria-expanded="false">Chapters &amp; guides</button>
    <article class="prose">
      <h1>{html.escape(title)}</h1>
      <p class="lead">{lead}</p>
      {body_with_ids}
      {pager_html}
    </article>
  </main>
  {toc_html}
</div>"""
    return render_shell(rel_path, title, lead, active_nav, main_html, body_class="page-docs")


STYLES_CSS = """/* rattle-async documentation styles */
:root {
  --bg: #ffffff;
  --bg-subtle: #f8fafc;
  --bg-code: #f1f5f9;
  --border: #e2e8f0;
  --border-strong: #cbd5e1;
  --ink: #0f172a;
  --ink-muted: #475569;
  --ink-soft: #64748b;
  --accent: #1d4ed8;
  --accent-hover: #1e40af;
  --accent-soft: #eff6ff;
  --accent-border: #bfdbfe;
  --ok-bg: #ecfdf5;
  --ok-ink: #065f46;
  --warn-bg: #fffbeb;
  --warn-ink: #92400e;
  --radius: 8px;
  --font-sans: "Inter", ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}

[data-theme="dark"] {
  --bg: #0b1120;
  --bg-subtle: #111827;
  --bg-code: #0f172a;
  --border: #1e293b;
  --border-strong: #334155;
  --ink: #f1f5f9;
  --ink-muted: #94a3b8;
  --ink-soft: #64748b;
  --accent: #60a5fa;
  --accent-hover: #93c5fd;
  --accent-soft: #172554;
  --accent-border: #1e3a8a;
  --ok-bg: #064e3b;
  --ok-ink: #a7f3d0;
  --warn-bg: #451a03;
  --warn-ink: #fde68a;
}

*, *::before, *::after { box-sizing: border-box; }

html {
  background: var(--bg);
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 16px;
  line-height: 1.65;
  -webkit-font-smoothing: antialiased;
  scroll-padding-top: 80px;
}

body {
  margin: 0;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--bg);
  color: var(--ink);
}

::selection {
  background: var(--accent-soft);
  color: var(--ink);
}

:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
  border-radius: 4px;
}

.skip-link {
  position: absolute;
  left: -9999px;
  top: 8px;
  background: var(--accent);
  color: #ffffff;
  padding: 8px 14px;
  border-radius: 6px;
  text-decoration: none;
  font-weight: 600;
  z-index: 200;
}
.skip-link:focus { left: 12px; }

/* Header */
.stack-bar {
  background: var(--bg-subtle);
  border-bottom: 1px solid var(--border);
  font-family: var(--font-mono);
  font-size: 12px;
  line-height: 1.4;
}
.stack-bar-inner {
  max-width: 1280px;
  margin: 0 auto;
  padding: 7px 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  overflow-x: auto;
  scrollbar-width: none;
}
.stack-bar-inner::-webkit-scrollbar { display: none; }
.stack-bar .stack-brand {
  color: var(--ink);
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
  flex-shrink: 0;
}
.stack-bar .stack-brand:hover {
  color: var(--accent);
}
.stack-links {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: nowrap;
  white-space: nowrap;
}
.stack-bar a {
  color: var(--ink-muted);
  text-decoration: none;
  white-space: nowrap;
  transition: color 0.15s ease;
}
.stack-bar a:hover {
  color: var(--ink);
}
.stack-bar a.is-active {
  color: var(--accent);
  font-weight: 600;
}

.site-header {
  position: relative;
  z-index: 100;
  background: var(--bg);
  border-bottom: 1px solid var(--border);
}

.header-inner {
  max-width: 1280px;
  margin: 0 auto;
  height: 60px;
  padding: 0 24px;
  display: flex;
  align-items: center;
  gap: 24px;
}

.brand {
  display: inline-flex;
  align-items: center;
  text-decoration: none;
  flex-shrink: 0;
}
.brand-logo { display: block; height: 28px; width: auto; }
.logo-dark { display: none; }
[data-theme="dark"] .logo-light { display: none; }
[data-theme="dark"] .logo-dark { display: block; }

.top-nav {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-right: auto;
}

.top-nav a {
  color: var(--ink-muted);
  text-decoration: none;
  font-size: 0.92rem;
  font-weight: 500;
  padding: 6px 10px;
  border-radius: 6px;
  transition: color 0.15s ease, background 0.15s ease;
}
.top-nav a:hover { color: var(--ink); background: var(--bg-subtle); }
.top-nav a.is-active { color: var(--accent); background: var(--accent-soft); }

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.icon-link {
  color: var(--ink-muted);
  text-decoration: none;
  font-size: 0.88rem;
  font-weight: 500;
  padding: 6px 8px;
  border-radius: 6px;
}
.icon-link:hover { color: var(--ink); background: var(--bg-subtle); }

.theme-toggle, .menu-toggle {
  appearance: none;
  background: var(--bg-subtle);
  color: var(--ink);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 5px 10px;
  font-family: inherit;
  font-size: 0.84rem;
  font-weight: 500;
  cursor: pointer;
}
.theme-toggle:hover, .menu-toggle:hover { border-color: var(--border-strong); }
.menu-toggle { display: none; }

.mobile-drawer {
  border-top: 1px solid var(--border);
  background: var(--bg);
  padding: 12px 24px 18px;
}
.mobile-nav {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.mobile-nav a {
  color: var(--ink);
  text-decoration: none;
  padding: 8px 10px;
  border-radius: 6px;
  font-weight: 500;
}
.mobile-nav a:hover { background: var(--bg-subtle); }

/* Landing page */
.home-main { flex: 1; }

.hero {
  max-width: 820px;
  margin: 0 auto;
  padding: 84px 24px 64px;
  text-align: center;
}

.hero h1 {
  margin: 0 0 20px;
  font-size: clamp(2.25rem, 5vw, 3.35rem);
  line-height: 1.1;
  letter-spacing: -0.035em;
  font-weight: 700;
  color: var(--ink);
}

.hero-sub {
  margin: 0 auto 32px;
  max-width: 60ch;
  font-size: 1.125rem;
  line-height: 1.65;
  color: var(--ink-muted);
}

.install-pill {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  background: var(--bg-code);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 8px 10px 8px 16px;
  margin-bottom: 28px;
  font-family: var(--font-mono);
  font-size: 0.92rem;
  max-width: 100%;
}
.install-pill code { color: var(--ink); background: none; padding: 0; }
.install-pill .prompt { color: var(--ink-soft); user-select: none; }

.hero-cta {
  display: flex;
  justify-content: center;
  flex-wrap: wrap;
  gap: 12px;
}

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 11px 20px;
  border-radius: 8px;
  font-size: 0.96rem;
  font-weight: 600;
  text-decoration: none;
  transition: background 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}
.btn-primary {
  background: var(--accent);
  color: #ffffff;
  border: 1px solid var(--accent);
}
[data-theme="dark"] .btn-primary { color: #0b1120; }
.btn-primary:hover { background: var(--accent-hover); border-color: var(--accent-hover); }

.btn-secondary {
  background: var(--bg);
  color: var(--ink);
  border: 1px solid var(--border-strong);
}
.btn-secondary:hover { background: var(--bg-subtle); }

.section {
  max-width: 1080px;
  margin: 0 auto;
  padding: 56px 24px;
  border-top: 1px solid var(--border);
}

.section-header {
  max-width: 64ch;
  margin-bottom: 32px;
}
.section-header h2 {
  margin: 0 0 10px;
  font-size: 1.75rem;
  letter-spacing: -0.025em;
  line-height: 1.25;
}
.section-header p {
  margin: 0;
  color: var(--ink-muted);
}

/* 2x2 hairline editorial grid (no heavy cards) */
.pillars {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  border-top: 1px solid var(--border);
  border-left: 1px solid var(--border);
}
.pillar {
  padding: 28px 32px;
  border-right: 1px solid var(--border);
  border-bottom: 1px solid var(--border);
}
.pillar h3 {
  margin: 0 0 8px;
  font-size: 1.15rem;
  letter-spacing: -0.015em;
}
.pillar p {
  margin: 0;
  color: var(--ink-muted);
  font-size: 0.96rem;
}

/* Interactive Stack switcher */
.stack-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 20px;
  border-bottom: 1px solid var(--border);
  padding-bottom: 12px;
}
.stack-tab {
  appearance: none;
  background: transparent;
  border: 1px solid transparent;
  color: var(--ink-muted);
  font-family: inherit;
  font-size: 0.92rem;
  font-weight: 600;
  padding: 7px 14px;
  border-radius: 6px;
  cursor: pointer;
}
.stack-tab:hover { color: var(--ink); background: var(--bg-subtle); }
.stack-tab.is-active {
  color: var(--accent);
  background: var(--accent-soft);
  border-color: var(--accent-border);
}

.stack-panel { display: none; }
.stack-panel.is-active { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.45fr); gap: 28px; align-items: start; }
.stack-panel > * { min-width: 0; }
.stack-copy h3 { margin: 0 0 10px; font-size: 1.25rem; letter-spacing: -0.02em; }
.stack-copy p { margin: 0 0 14px; color: var(--ink-muted); }
.stack-copy a { color: var(--accent); font-weight: 500; text-decoration: none; }
.stack-copy a:hover { text-decoration: underline; }

/* When not to use list */
.caution-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px 36px;
}
.caution-item h3 { margin: 0 0 6px; font-size: 1.02rem; }
.caution-item p { margin: 0; color: var(--ink-muted); font-size: 0.94rem; }

/* Docs shell */
.docs-shell {
  flex: 1;
  max-width: 1280px;
  width: 100%;
  margin: 0 auto;
  display: grid;
  grid-template-columns: 248px minmax(0, 1fr) 216px;
  gap: 36px;
  padding: 32px 24px 72px;
  align-items: start;
}

.docs-sidebar {
  position: sticky;
  top: 24px;
  max-height: calc(100vh - 48px);
  overflow-y: auto;
  padding-right: 12px;
  border-right: 1px solid var(--border);
}

.side-group { margin-bottom: 22px; }
.side-title {
  font-size: 0.82rem;
  font-weight: 700;
  color: var(--ink);
  margin: 0 0 8px;
  padding: 0 8px;
}
.docs-sidebar ul { list-style: none; margin: 0; padding: 0; }
.docs-sidebar li { margin: 2px 0; }
.docs-sidebar a {
  display: block;
  padding: 5px 8px;
  border-radius: 6px;
  font-size: 0.9rem;
  color: var(--ink-muted);
  text-decoration: none;
}
.docs-sidebar a:hover { color: var(--ink); background: var(--bg-subtle); }
.docs-sidebar a.is-current {
  color: var(--accent);
  background: var(--accent-soft);
  font-weight: 600;
}

.sidebar-toggle {
  display: none;
  appearance: none;
  background: var(--bg-subtle);
  color: var(--ink);
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 8px 12px;
  font-family: inherit;
  font-size: 0.9rem;
  font-weight: 500;
  margin-bottom: 20px;
  cursor: pointer;
}

.docs-article { min-width: 0; }

.prose { max-width: 68ch; width: 100%; min-width: 0; }
.prose code, .home-main code {
  overflow-wrap: break-word;
}
.prose h1 {
  margin: 0 0 12px;
  font-size: clamp(1.85rem, 3.2vw, 2.4rem);
  line-height: 1.18;
  letter-spacing: -0.03em;
}
.prose .lead {
  font-size: 1.08rem;
  color: var(--ink-muted);
  margin: 0 0 28px;
}
.prose h2 {
  margin: 40px 0 12px;
  font-size: 1.38rem;
  line-height: 1.3;
  letter-spacing: -0.02em;
  padding-top: 12px;
  border-top: 1px solid var(--border);
}
.prose h3 {
  margin: 26px 0 8px;
  font-size: 1.08rem;
  letter-spacing: -0.01em;
}
.prose p { margin: 0 0 16px; }
.prose ul, .prose ol { margin: 0 0 18px; padding-left: 22px; }
.prose li { margin: 6px 0; }
.prose a { color: var(--accent); text-decoration: underline; text-underline-offset: 2px; }
.prose a:hover { color: var(--accent-hover); }

.prose code, .home-main code {
  font-family: var(--font-mono);
  font-size: 0.87em;
  background: var(--bg-code);
  padding: 2px 5px;
  border-radius: 4px;
}

.callout {
  border-left: 3px solid var(--accent);
  background: var(--bg-subtle);
  padding: 14px 18px;
  margin: 22px 0;
  border-radius: 0 6px 6px 0;
  font-size: 0.95rem;
}
.callout p:last-child { margin-bottom: 0; }

/* Code blocks */
.code-wrap {
  margin: 18px 0 22px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
  background: var(--bg-code);
  max-width: 100%;
}
.code-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 12px;
  border-bottom: 1px solid var(--border);
  background: var(--bg-subtle);
  font-size: 0.8rem;
  color: var(--ink-soft);
  font-family: var(--font-mono);
}
.copy-btn {
  appearance: none;
  background: var(--bg);
  color: var(--ink-muted);
  border: 1px solid var(--border);
  border-radius: 5px;
  padding: 3px 9px;
  font-family: var(--font-sans);
  font-size: 0.78rem;
  font-weight: 500;
  cursor: pointer;
}
.copy-btn:hover { color: var(--ink); border-color: var(--border-strong); }

.code-wrap pre {
  margin: 0;
  padding: 14px 16px;
  overflow-x: auto;
  font-family: var(--font-mono);
  font-size: 0.86rem;
  line-height: 1.55;
}
.code-wrap pre code {
  background: none;
  padding: 0;
  font-size: inherit;
}

/* Tables */
.table-scroll { overflow-x: auto; margin: 18px 0 24px; }
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.91rem;
  font-variant-numeric: tabular-nums;
}
th, td {
  text-align: left;
  padding: 10px 12px;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}
th {
  font-weight: 600;
  color: var(--ink);
  background: var(--bg-subtle);
  white-space: nowrap;
}
td.num, th.num { text-align: right; }

/* Right TOC */
.docs-toc {
  position: sticky;
  top: 24px;
  font-size: 0.84rem;
}
.toc-title {
  font-weight: 700;
  color: var(--ink);
  margin-bottom: 10px;
}
.docs-toc ul { list-style: none; margin: 0; padding: 0; border-left: 1px solid var(--border); }
.docs-toc li { margin: 0; }
.docs-toc a {
  display: block;
  padding: 4px 0 4px 12px;
  color: var(--ink-soft);
  text-decoration: none;
}
.docs-toc a:hover { color: var(--ink); }

/* Chapter pager */
.doc-pager {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
  margin-top: 44px;
  padding-top: 24px;
  border-top: 1px solid var(--border);
}
.pager-link {
  display: flex;
  flex-direction: column;
  padding: 12px 16px;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  text-decoration: none !important;
  background: var(--bg);
}
.pager-link:hover { border-color: var(--accent); background: var(--bg-subtle); }
.pager-link.next { text-align: right; grid-column: 2; }
.pager-dir { font-size: 0.78rem; color: var(--ink-soft); }
.pager-label { font-size: 0.96rem; font-weight: 600; color: var(--ink); }

/* Footer */
.site-footer {
  border-top: 1px solid var(--border);
  background: var(--bg-subtle);
  padding: 40px 24px;
  margin-top: auto;
}
.footer-inner {
  max-width: 1200px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: 1.5fr repeat(3, minmax(0, 1fr));
  gap: 28px;
}
.footer-title { font-weight: 700; font-size: 1rem; margin-bottom: 8px; }
.footer-note { margin: 0; color: var(--ink-muted); font-size: 0.88rem; max-width: 30ch; }
.footer-heading { font-weight: 600; font-size: 0.86rem; margin-bottom: 10px; color: var(--ink); }
.footer-col { display: flex; flex-direction: column; gap: 6px; }
.footer-col a { color: var(--ink-muted); text-decoration: none; font-size: 0.88rem; }
.footer-col a:hover { color: var(--accent); }

/* Responsive */
@media (max-width: 1120px) {
  .docs-shell { grid-template-columns: 224px minmax(0, 1fr); }
  .docs-toc { display: none; }
}

@media (max-width: 860px) {
  .top-nav, .icon-link { display: none; }
  .menu-toggle { display: inline-flex; }
  .pillars { grid-template-columns: 1fr; }
  .stack-panel.is-active { grid-template-columns: 1fr; }
  .caution-grid { grid-template-columns: 1fr; }
  .footer-inner { grid-template-columns: 1fr 1fr; }
  .docs-shell { grid-template-columns: 1fr; padding-top: 20px; }
  .docs-sidebar {
    display: none;
    position: static;
    max-height: none;
    border-right: none;
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 16px;
    margin-bottom: 16px;
    background: var(--bg-subtle);
  }
  .docs-sidebar.is-open { display: block; }
  .sidebar-toggle { display: inline-flex; }
}

@media (max-width: 560px) {
  .hero { padding: 52px 18px 44px; }
  .header-inner { padding: 0 16px; }
  .section { padding: 40px 18px; }
  .pillar { padding: 22px 20px; }
  .footer-inner { grid-template-columns: 1fr; }
  .doc-pager { grid-template-columns: 1fr; }
  .pager-link.next { grid-column: auto; text-align: left; }
}
"""

APP_JS = """(function () {
  var themeBtn = document.getElementById("theme-toggle");
  function syncThemeLabel() {
    if (!themeBtn) return;
    var isDark = document.documentElement.getAttribute("data-theme") === "dark";
    themeBtn.textContent = isDark ? "Light" : "Dark";
  }
  syncThemeLabel();
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var isDark = document.documentElement.getAttribute("data-theme") === "dark";
      if (isDark) {
        document.documentElement.removeAttribute("data-theme");
        try { localStorage.setItem("ra-theme", "light"); } catch (e) {}
      } else {
        document.documentElement.setAttribute("data-theme", "dark");
        try { localStorage.setItem("ra-theme", "dark"); } catch (e) {}
      }
      syncThemeLabel();
    });
  }

  var menuBtn = document.getElementById("menu-toggle");
  var drawer = document.getElementById("mobile-drawer");
  if (menuBtn && drawer) {
    menuBtn.addEventListener("click", function () {
      var open = !drawer.hasAttribute("hidden");
      if (open) {
        drawer.setAttribute("hidden", "");
        menuBtn.setAttribute("aria-expanded", "false");
      } else {
        drawer.removeAttribute("hidden");
        menuBtn.setAttribute("aria-expanded", "true");
      }
    });
  }

  var sideBtn = document.getElementById("sidebar-toggle");
  var sidebar = document.getElementById("docs-sidebar");
  if (sideBtn && sidebar) {
    sideBtn.addEventListener("click", function () {
      var open = sidebar.classList.toggle("is-open");
      sideBtn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  var tabs = document.querySelectorAll("[data-stack-tab]");
  var panels = document.querySelectorAll("[data-stack-panel]");
  tabs.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var id = btn.getAttribute("data-stack-tab");
      tabs.forEach(function (t) {
        var active = t.getAttribute("data-stack-tab") === id;
        t.classList.toggle("is-active", active);
        t.setAttribute("aria-selected", active ? "true" : "false");
      });
      panels.forEach(function (p) {
        p.classList.toggle("is-active", p.getAttribute("data-stack-panel") === id);
      });
    });
  });

  document.querySelectorAll("[data-copy-text]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var text = btn.getAttribute("data-copy-text") || "";
      if (navigator.clipboard) {
        navigator.clipboard.writeText(text).then(function () {
          var prev = btn.textContent;
          btn.textContent = "Copied";
          setTimeout(function () { btn.textContent = prev; }, 1400);
        });
      }
    });
  });

  document.querySelectorAll("[data-copy-code]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var wrap = btn.closest(".code-wrap");
      var code = wrap ? wrap.querySelector("pre code") : null;
      if (code && navigator.clipboard) {
        navigator.clipboard.writeText(code.textContent || "").then(function () {
          var prev = btn.textContent;
          btn.textContent = "Copied";
          setTimeout(function () { btn.textContent = prev; }, 1400);
        });
      }
    });
  });
})();
"""


def build_index() -> str:
    echo_snippet = code_block(
        """use rattle_async::run;

#[partial]
#[unconfined]
fn main() -> u8 {
    let res = run(|h| async move {
        let listener = h.tcp_bind_addr("127.0.0.1:8080")?;
        while let Ok((mut socket, _peer)) = listener.accept().await {
            let _ = h.spawn(async move {
                let mut buf = [0u8; 4096];
                while let Ok(n) = socket.read(&mut buf).await {
                    if n == 0 || socket.write_all(&buf[..n]).await.is_err() {
                        break;
                    }
                }
            });
        }
        Ok::<(), std::io::Error>(())
    });
    if res.is_ok() { 0 } else { 1 }
}""",
        filename="src/main.rt",
    )

    core_snippet = code_block(
        """use rattle_async_core::{AsyncRead, AsyncWrite, TaskState, task_wake};

// Library code depends only on rattle_async_core (zero OS deps).
// Traits use native Rattle `&pin mut self` with zero `unsafe`.
#[partial]
async fn copy_chunk<R: AsyncRead, W: AsyncWrite>(
    mut r: pin R,
    mut w: pin W,
    buf: &mut [u8],
) -> std::io::Result<usize> {
    let n = rattle_async_core::read_once(&pin mut r, buf).await?;
    if n > 0 {
        rattle_async_core::write_once(&pin mut w, &buf[..n]).await?;
    }
    Ok(n)
}""",
        filename="crates/core",
    )

    sim_snippet = code_block(
        """use rattle_async::RuntimeBuilder;

let mut cluster = RuntimeBuilder::new_sim_cluster(0xC0FFEE).build_sim_cluster();
cluster.add_host("client");
cluster.add_host("server");
cluster.set_latency_ms(4, 12);
cluster.set_drop_rate_pct(10);

// Inject a network partition, advance virtual time, then heal.
cluster.partition("client", "server");
cluster.run_until_idle();
cluster.heal("client", "server");
let stats = cluster.run_until_idle();
// Same seed always produces the exact same trace_hash.
assert_eq!(stats.trace_hash, expected_hash);""",
        filename="tests/sim_partition.rt",
    )

    tls_snippet = code_block(
        """use rattle_async::run_local;
use rattle_tls::connect_stream;

let _ = run_local(|h| async move {
    let tcp = h.tcp_connect_str("example.com:443").await?;
    let mut tls = connect_stream(tcp, "example.com").await?;
    tls.write_all(b"GET / HTTP/1.1\\r\\nHost: example.com\\r\\nConnection: close\\r\\n\\r\\n").await?;
    let mut buf = [0u8; 4096];
    let n = tls.read(&mut buf).await?;
    println!("negotiated {}", tls.negotiated_group_name());
    Ok::<usize, rattle_tls::TlsError>(n)
});""",
        filename="examples/https_get.rt",
    )

    main = f"""<main id="content" class="home-main">
  <section class="hero">
    <h1>Build reliable network applications in Rattle.</h1>
    <p class="hero-sub">
      <code>rattle-async</code> is an event-driven, non-blocking I/O runtime for Rattle with inline OS reactors,
      machine-checked concurrency kernels, and deterministic cluster simulation.
    </p>
    <div class="install-pill">
      <span class="prompt">$</span>
      <code>maraca add rattle_async</code>
      <button type="button" class="copy-btn" data-copy-text="maraca add rattle_async">Copy</button>
    </div>
    <div class="hero-cta">
      <a class="btn btn-primary" href="tutorial/index.html">Start the Tutorial</a>
      <a class="btn btn-secondary" href="api.html">Browse API</a>
    </div>
  </section>

  <section class="section" aria-label="Core design properties">
    <div class="pillars">
      <div class="pillar">
        <h3>Fast</h3>
        <p>Inline <code>kqueue</code>, <code>epoll</code>, <code>io_uring</code>, and <code>poll</code> drivers park directly on worker threads, paired with lock-free Chase-Lev work-stealing deques and LIFO task slots.</p>
      </div>
      <div class="pillar">
        <h3>Reliable</h3>
        <p>Uses Rattle native <code>pin</code> fields, one-word <code>core::task::Task</code> wakers, explicit <code>Handle</code> passing, zero C code, and AnTT-proved protocol kernels.</p>
      </div>
      <div class="pillar">
        <h3>Deterministic</h3>
        <p>Run the same application tasks inside <code>SimRuntime</code> or <code>SimCluster</code> to inject latency, packet drops, partitions, and host crashes with bit-for-bit replay.</p>
      </div>
      <div class="pillar">
        <h3>Composable</h3>
        <p>Choose from six execution modes under one <code>RuntimeBuilder</code>, or depend solely on the zero-OS <code>rattle_async_core</code> crate in reusable libraries.</p>
      </div>
    </div>
  </section>

  {build_proof_widget()}

  <section class="section">
    <div class="section-header">
      <h2>The stack</h2>
      <p>Start with a single multi-threaded entry point, split protocol crates onto the zero-OS core, test distributed failure modes deterministically, and layer TLS 1.3 directly on top.</p>
    </div>
    <div class="stack-tabs" role="tablist" aria-label="Stack examples">
      <button type="button" class="stack-tab is-active" role="tab" aria-selected="true" data-stack-tab="runtime">rattle_async</button>
      <button type="button" class="stack-tab" role="tab" aria-selected="false" data-stack-tab="core">rattle_async_core</button>
      <button type="button" class="stack-tab" role="tab" aria-selected="false" data-stack-tab="sim">SimCluster</button>
      <button type="button" class="stack-tab" role="tab" aria-selected="false" data-stack-tab="tls">rattle-tls</button>
    </div>

    <div class="stack-panel is-active" data-stack-panel="runtime">
      <div class="stack-copy">
        <h3>Batteries-included networking</h3>
        <p><code>rattle_async::run</code> boots a multi-threaded work-stealing runtime with inline OS polling, string address parsing, and async DNS resolution.</p>
        <p><a href="tutorial/hello.html">Read the Hello Mini-Redis chapter &rarr;</a></p>
      </div>
      <div>{echo_snippet}</div>
    </div>

    <div class="stack-panel" data-stack-panel="core">
      <div class="stack-copy">
        <h3>Zero-OS async core</h3>
        <p><code>rattle_async_core</code> holds <code>AsyncRead</code>, <code>AsyncWrite</code>, <code>Stream</code>, combinators, and proved state transitions so protocol libraries never lock users into one executor.</p>
        <p><a href="proofs.html">Inspect the AnTT proof boundary &rarr;</a></p>
      </div>
      <div>{core_snippet}</div>
    </div>

    <div class="stack-panel" data-stack-panel="sim">
      <div class="stack-copy">
        <h3>Seeded failure simulation</h3>
        <p><code>SimCluster</code> simulates multi-host TCP topologies in virtual time. Reproduce race conditions and partition recoveries deterministically in milliseconds.</p>
        <p><a href="topics/testing.html">Read the Deterministic Testing guide &rarr;</a></p>
      </div>
      <div>{sim_snippet}</div>
    </div>

    <div class="stack-panel" data-stack-panel="tls">
      <div class="stack-copy">
        <h3>Pure-Rattle TLS 1.3</h3>
        <p>Pair <code>rattle_async</code> streams with <code>rattle-tls</code> for fail-closed RFC 8446 TLS 1.3, WebPKI verification, and hybrid post-quantum <code>X25519MLKEM768</code>.</p>
        <p><a href="https://danieljohnmorris.github.io/rattle-tls/">Visit the rattle-tls manual &rarr;</a></p>
      </div>
      <div>{tls_snippet}</div>
    </div>
  </section>

  <section class="section">
    <div class="section-header">
      <h2>Six execution modes under one builder</h2>
      <p>Keep the same task logic and switch schedulers when workload requirements change.</p>
    </div>
    <div class="table-scroll">
      <table>
        <thead>
          <tr><th>Mode</th><th>Entry point</th><th>When to pick it</th></tr>
        </thead>
        <tbody>
          <tr><td><code>CurrentThread</code></td><td><code>run_local(|h| ...)</code></td><td>Single-threaded services, CLIs, and unit tests with inline reactor parking</td></tr>
          <tr><td><code>LocalSet</code></td><td><code>LocalSet::new()</code></td><td><code>!Send</code> tasks running standalone or alongside a worker pool</td></tr>
          <tr><td><code>MultiThread</code></td><td><code>run(|h| ...)</code></td><td>General-purpose servers with lock-free work-stealing and LIFO scheduling</td></tr>
          <tr><td><code>ThreadPerCore</code></td><td><code>RuntimeBuilder::new_thread_per_core(n)</code></td><td>Share-nothing per-core servers balanced by <code>SO_REUSEPORT</code></td></tr>
          <tr><td><code>IoUring</code></td><td><code>rattle_async_uring::run_thread_per_core_uring</code></td><td>Linux completion-based I/O with per-thread rings and owned buffers</td></tr>
          <tr><td><code>SimCluster</code></td><td><code>RuntimeBuilder::new_sim_cluster(seed)</code></td><td>Seeded virtual-clock testing for multi-node protocols and timeouts</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <section class="section">
    <div class="section-header">
      <h2>When not to use rattle-async</h2>
      <p>Async I/O pays off when you multiplex many concurrent sockets or timers. In other situations a simpler design is better.</p>
    </div>
    <div class="caution-grid">
      <div class="caution-item">
        <h3>CPU-bound computation</h3>
        <p>Use <code>std::thread</code> directly for compute pipelines, or isolate heavy work from async workers via <code>handle.spawn_blocking</code>.</p>
      </div>
      <div class="caution-item">
        <h3>Short sequential scripts</h3>
        <p>Blocking <code>std::net</code> and <code>std::fs</code> stay easier to read when you only make one request at a time. Wrap a single runtime in <code>SyncBridge</code> if you only call one async library.</p>
      </div>
      <div class="caution-item">
        <h3>Large local file I/O</h3>
        <p>POSIX filesystems lack portable readiness notification for regular files. Plain threads or Linux <code>io_uring</code> fit heavy disk workloads better than epoll or kqueue.</p>
      </div>
      <div class="caution-item">
        <h3>Runtime-agnostic libraries</h3>
        <p>Depend only on <code>rattle_async_core</code> so downstream callers can plug in any executor or test harness.</p>
      </div>
    </div>
  </section>
</main>"""
    return render_shell(
        "index.html",
        "rattle-async",
        "An event-driven, non-blocking I/O runtime for Rattle with inline OS reactors, AnTT-proved concurrency kernels, and deterministic simulation.",
        "",
        main,
    )


def build_tutorial_pages() -> dict[str, str]:
    pages: dict[str, str] = {}

    pages["tutorial/index.html"] = render_doc_page(
        "tutorial/index.html",
        "Mini-Redis Tutorial",
        "Learn rattle-async by building a working RESP2 key-value and pub/sub server from scratch.",
        "tutorial",
        f"""
<h2>What you will build</h2>
<p>This ten-chapter tutorial walks through <a href="https://github.com/danieljohnmorris/rattle-async/blob/main/examples/mini_redis/src/main.rt"><code>examples/mini_redis</code></a>, a Redis-protocol server and client written in pure Rattle. By the end you will have implemented:</p>
<ul>
  <li>A multi-threaded TCP listener that handles concurrent client connections without blocking worker threads.</li>
  <li>A shared in-memory key-value store supporting <code>PING</code>, <code>ECHO</code>, <code>GET</code>, <code>SET</code>, and <code>DEL</code>.</li>
  <li>Real-time <code>SUBSCRIBE</code> and <code>PUBLISH</code> fan-out backed by bounded async channels.</li>
  <li>An incremental RESP2 wire parser and encoder that handles arbitrary TCP packet boundaries.</li>
  <li>Structured graceful shutdown that drains active clients cleanly within a deadline.</li>
</ul>

<h2>Prerequisites</h2>
<p>You should be comfortable with basic Rattle syntax (ownership, <code>enum</code>, <code>Result</code>, and <code>Option</code>). Prior experience with Rust's Tokio or Go's goroutines helps, though every Rattle-specific rule such as native <code>pin</code> fields, <code>#[partial]</code>, and explicit <code>Handle</code> passing is explained as we go.</p>

<h2>Running the finished server</h2>
<p>You can compile and run the complete example from the repository right now to verify your toolchain:</p>
{code_block("""python3 scripts/build.py examples/mini_redis/src/main.rt \\
  --target arm64-macos -o build/mini_redis-arm64-macos

# Run the built-in multi-client KV + pub/sub self-test
./build/mini_redis-arm64-macos

# Or listen for live RESP2 traffic (compatible with redis-cli)
./build/mini_redis-arm64-macos --listen 127.0.0.1:6379""", lang="sh")}

<div class="callout"><p><strong>Tip:</strong> Coming from Rust's Tokio? Keep the <a href="../from-tokio.html">Coming from Tokio</a> cheat sheet open in a second tab for quick API comparisons.</p></div>
""",
        TUTORIAL_CHAPTERS,
    )

    pages["tutorial/setup.html"] = render_doc_page(
        "tutorial/setup.html",
        "Setup",
        "Install rattle_async via maraca.dev, Shed, or Bazel and confirm your target builds cleanly.",
        "tutorial",
        f"""
<h2>Adding rattle_async with maraca</h2>
<p>All thirteen base crates in <code>rattle-async</code> are published and server-verified on <a href="https://maraca.dev">maraca.dev</a>. Add the umbrella crate to a new project with:</p>
{code_block("""maraca init my-redis
cd my-redis
maraca add rattle_async""", lang="sh")}

<p>If you are writing a library that only needs traits (<code>AsyncRead</code>, <code>AsyncWrite</code>, <code>Stream</code>) and combinators without pulling in OS sockets or an executor, depend on <code>rattle_async_core</code> instead:</p>
{code_block("""maraca add rattle_async_core""", lang="sh")}

<h2>Alternative package managers</h2>
<p>The repository ships checked manifests for the other Rattle build and package tools:</p>
<ul>
  <li><strong>Shed / Cascabel</strong>: <code>Shed.toml</code> and <code>Rattle.toml</code> at the repository root.</li>
  <li><strong>Bazel</strong>: <code>MODULE.bazel</code> and per-crate <code>BUILD.bazel</code> files using <code>@rattle//bazel:rules.bzl</code>.</li>
  <li><strong>rattlebell / snekpm</strong>: <code>rattlebell.json</code> and <code>snekpm.toml</code>.</li>
</ul>

<h2>Crate layout and annotations</h2>
<p>Every Rattle crate root uses the plain <code>.rt</code> extension so verified callers can invoke library functions cleanly. When writing network servers you will see two standard Rattle annotations:</p>
<ul>
  <li><code>#[partial]</code> marks functions that contain unbounded loops (such as a TCP accept loop) and therefore do not claim termination.</li>
  <li><code>#[unconfined]</code> marks functions that perform OS I/O (sockets, files, clocks, or printing).</li>
</ul>
<p>Keep pure protocol logic (such as your RESP2 parser or state-machine guards) free of <code>#[unconfined]</code> so you can unit-test and verify it independently of the network.</p>

<h2>Targets supported out of the box</h2>
<div class="table-scroll">
  <table>
    <thead><tr><th>Target</th><th>Default reactor</th><th>Output format</th></tr></thead>
    <tbody>
      <tr><td><code>arm64-macos</code></td><td>Inline <code>KqueueReactor</code></td><td>Signed Mach-O binary (zero C, zero <code>ld</code>)</td></tr>
      <tr><td><code>aarch64-linux</code></td><td>Inline <code>EpollReactor</code> (optional <code>IoUring</code>)</td><td>Static-PIE ELF64, 0 ARMv8.1 LSE opcodes</td></tr>
      <tr><td><code>x86_64-linux</code></td><td>Inline <code>EpollReactor</code> (optional <code>IoUring</code>)</td><td>Static-PIE ELF64</td></tr>
    </tbody>
  </table>
</div>
""",
        TUTORIAL_CHAPTERS,
    )

    pages["tutorial/hello.html"] = render_doc_page(
        "tutorial/hello.html",
        "Hello Mini-Redis",
        "Start the runtime, bind a TCP socket with string address parsing, and exchange your first PING/PONG frame.",
        "tutorial",
        f"""
<h2>Starting a runtime</h2>
<p>In Rust's Tokio, a <code>#[tokio::main]</code> macro hides runtime startup and stores a runtime pointer in thread-local storage. Rattle avoids implicit thread-local state so code stays explicit and prover-friendly. Instead, pass a closure to <code>rattle_async::run</code> and receive a cheap-to-clone <code>Handle</code>:</p>
{code_block("""use rattle_async::run;

#[partial]
#[unconfined]
fn main() -> u8 {
    let res = run(|h| async move {
        let listener = h.tcp_bind_addr("127.0.0.1:6379")?;
        println!("listening on 127.0.0.1:6379");

        let (mut socket, peer) = listener.accept().await?;
        println!("accepted client from {:?}", peer);

        let mut buf = [0u8; 512];
        let n = socket.read(&mut buf).await?;
        if n > 0 {
            socket.write_all(b"+PONG\\r\\n").await?;
        }
        Ok::<(), std::io::Error>(())
    });
    if res.is_ok() { 0 } else { 1 }
}""", filename="src/main.rt")}

<h2>Breaking down each line</h2>
<ul>
  <li><code>run(|h| async move {{ ... }})</code> creates a multi-threaded work-stealing runtime with inline OS polling, drives the outer future to completion, and returns its result. Use <code>run_local(|h| ...)</code> when you want a single-threaded inline runtime.</li>
  <li><code>h.tcp_bind_addr("127.0.0.1:6379")</code> parses the IPv4 address using the <code>#[never_panics]</code> parser <code>SocketAddrV4::parse</code> (which also accepts Go-style <code>":6379"</code>) and binds a non-blocking TCP listener registered with the reactor.</li>
  <li><code>listener.accept().await</code> suspends only the current task until the OS notifies readiness via <code>kqueue</code> or <code>epoll</code>.</li>
  <li><code>socket.read(&amp;mut buf).await</code> and <code>socket.write_all(...).await</code> read and write directly without requiring manual <code>&amp;pin mut</code> projections.</li>
</ul>

<h2>Connecting a client</h2>
<p>On the client side, use <code>h.tcp_connect_addr</code> for numeric IPv4 addresses or <code>h.tcp_connect_str("example.com:443")</code> when you want automatic non-blocking RFC 1035 DNS lookup:</p>
{code_block("""let mut client = h.tcp_connect_addr("127.0.0.1:6379").await?;
client.write_all(b"*1\\r\\n$4\\r\\nPING\\r\\n").await?;
let mut reply = [0u8; 64];
let n = client.read(&mut reply).await?;
println!("reply: {}", core::str::from_utf8(&reply[..n]).unwrap_or(""));""", filename="client_ping.rt")}

<p>Right now our server handles one client and exits. Next we will loop over incoming connections and spawn an independent task per client.</p>
""",
        TUTORIAL_CHAPTERS,
    )

    pages["tutorial/spawning.html"] = render_doc_page(
        "tutorial/spawning.html",
        "Spawning",
        "Handle thousands of concurrent connections by spawning lightweight tasks onto the worker pool.",
        "tutorial",
        f"""
<h2>Accept loop with per-connection tasks</h2>
<p>Calling <code>handle_client(socket).await</code> directly inside the accept loop would process clients one at a time. To handle clients concurrently, hand each accepted socket to <code>h.spawn(...)</code>:</p>
{code_block("""use rattle_async::{Handle, run};
use rattle_async::net::AsyncTcpStream;

#[partial]
#[unconfined]
async fn echo_once(mut socket: AsyncTcpStream) {
    let mut buf = [0u8; 4096];
    while let Ok(n) = socket.read(&mut buf).await {
        if n == 0 || socket.write_all(&buf[..n]).await.is_err() {
            break;
        }
    }
}

#[partial]
#[unconfined]
fn main() -> u8 {
    let res = run(|h: Handle| async move {
        let listener = h.tcp_bind_addr("127.0.0.1:6379")?;
        while let Ok((socket, _peer)) = listener.accept().await {
            let _ = h.spawn(async move {
                echo_once(socket).await;
            });
        }
        Ok::<(), std::io::Error>(())
    });
    if res.is_ok() { 0 } else { 1 }
}""", filename="src/server.rt")}

<h2>Tasks vs OS threads</h2>
<p>A spawned task is a heap-allocated state machine managed by the runtime scheduler, not an OS thread. On multi-threaded runtimes, tasks are scheduled across worker threads using lock-free Chase-Lev work-stealing deques and a per-worker LIFO slot (capped at 3 consecutive LIFO polls by an AnTT-proved fairness law so FIFO work never starves).</p>

<h2>JoinHandle and AbortHandle</h2>
<p><code>h.spawn</code> returns a <code>JoinHandle&lt;T&gt;</code> that resolves to the task's return value (or an error if the task was cancelled). When you need to cancel a task remotely without moving its <code>JoinHandle</code>, call <code>handle.abort_handle()</code> and trigger <code>abort.abort()</code>.</p>
{code_block("""let task = h.spawn_named("health-check", async move {
    42u64
});
let value = task.await;""", filename="spawn_named.rt")}
<p>Using <code>spawn_named</code> attaches a human-readable label that appears in live <code>dump_tasks()</code> output during debugging.</p>

<h2>Send bounds and LocalSet</h2>
<p>Tasks spawned onto the multi-threaded runtime must be <code>Send + 'static</code> because any worker thread may steal and resume them. If you own <code>!Send</code> state (such as <code>Rc&lt;T&gt;</code> or a thread-local handle), run those tasks on <code>run_local</code> or inside a <code>LocalSet</code> via <code>local.spawn_local(...)</code>.</p>
""",
        TUTORIAL_CHAPTERS,
    )

    pages["tutorial/shared-state.html"] = render_doc_page(
        "tutorial/shared-state.html",
        "Shared State",
        "Share the Mini-Redis key-value store across connection tasks safely without blocking the executor.",
        "tutorial",
        f"""
<h2>Choosing between std::sync::Mutex and AsyncMutex</h2>
<p>A common misconception in async code is that every shared structure needs an async mutex. In practice, a synchronous <code>std::sync::Mutex</code> is faster and simpler whenever the critical section only reads or mutates in-memory data and <strong>never crosses an <code>.await</code> point</strong>.</p>
<p>In Mini-Redis, <code>GET</code>, <code>SET</code>, and <code>DEL</code> only inspect an in-memory vector of key/value pairs, so <code>Arc&lt;Mutex&lt;DbInner&gt;&gt;</code> is the right tool:</p>
{code_block("""use std::sync::{Arc, Mutex};
use rattle_async::sync::MpscSender;

#[derive(Drop)]
struct DbInner {
    entries: Vec<(Vec<u8>, Vec<u8>)>,
    subs: Vec<(Vec<u8>, MpscSender<Vec<u8>>)>,
}

#[derive(Clone, Drop)]
struct Db {
    inner: Arc<Mutex<DbInner>>,
}

impl Db {
    fn new() -> Db {
        Db { inner: Arc::new(Mutex::new(DbInner {
            entries: Vec::new(),
            subs: Vec::new(),
        })) }
    }

    #[partial]
    fn get(&self, key: &[u8]) -> Option<Vec<u8>> {
        let guard = self.inner.lock();
        let mut found: Option<Vec<u8>> = None;
        let mut i: usize = 0;
        while i < guard.entries.len() {
            if guard.entries[i].0.as_slice() == key {
                found = Some(guard.entries[i].1.clone());
                break;
            }
            i += 1;
        }
        guard.unlock();
        found
    }
}""", filename="examples/mini_redis/src/main.rt")}

<h2>Never hold a synchronous lock across .await</h2>
<p>Notice how every method on <code>Db</code> calls <code>guard.unlock()</code> before returning. Because no <code>MutexGuard</code> is alive when a connection handler hits <code>.await</code>, a task suspended on socket I/O can never block another worker thread from accessing the store.</p>

<div class="callout"><p><strong>When to use AsyncMutex or AsyncRwLock:</strong> Reach for <code>rattle_async::sync::AsyncMutex</code> or <code>rattle_async::sync::AsyncRwLock</code> only when you genuinely must hold a lock across an asynchronous I/O operation (such as serializing writes to a single shared TCP connection).</p></div>

<h2>Cloning handles into spawned tasks</h2>
<p><code>Db</code> wraps an <code>Arc</code>, so cloning it before spawning a client task only increments an atomic reference count:</p>
{code_block("""let db = Db::new();
while let Ok((stream, _peer)) = listener.accept().await {
    let client_db = db.clone();
    let _ = h.spawn(async move {
        handle_client(stream, client_db).await;
    });
}""", filename="accept_with_db.rt")}
""",
        TUTORIAL_CHAPTERS,
    )

    pages["tutorial/channels.html"] = render_doc_page(
        "tutorial/channels.html",
        "Channels",
        "Coordinate tasks with bounded mpsc, oneshot, broadcast, and watch channels, and implement Mini-Redis pub/sub.",
        "tutorial",
        f"""
<h2>Channel primitives in rattle-async</h2>
<p><code>rattle_async::sync</code> provides four async channel types whose core queue and lag transitions are proved in AnTT:</p>
<div class="table-scroll">
  <table>
    <thead><tr><th>Channel</th><th>Pattern</th><th>Typical use</th></tr></thead>
    <tbody>
      <tr><td><code>oneshot_channel</code></td><td>Single value, 1 producer to 1 consumer</td><td>Returning a single response from a background actor</td></tr>
      <tr><td><code>mpsc_channel(cap)</code></td><td>Bounded multi-producer, single-consumer</td><td>Work queues, client outbound buffers, backpressure</td></tr>
      <tr><td><code>broadcast_channel(cap)</code></td><td>Multi-producer, multi-consumer ring</td><td>Fan-out events where slow readers see explicit lag errors</td></tr>
      <tr><td><code>watch_channel(init)</code></td><td>Latest-value snapshot</td><td>Live configuration reloads and shutdown flags</td></tr>
    </tbody>
  </table>
</div>

<h2>Implementing SUBSCRIBE and PUBLISH</h2>
<p>In Mini-Redis, each subscribed client creates a bounded <code>mpsc_channel(32)</code>, stores the sender in <code>Db</code> under the requested channel name, and waits for published payloads:</p>
{code_block("""let (tx, mut rx) = mpsc_channel::<Vec<u8>>(32);
db.subscribe(ch_owned.clone(), tx);

// Write the RESP2 subscription acknowledgment, then stream messages:
loop {
    match race(rx.recv(), stop.cancelled()).await {
        EitherOut::Second(()) => return,
        EitherOut::First(None) => return,
        EitherOut::First(Some(payload)) => {
            let mut pkt = Vec::new();
            encode_message(&ch_owned, &payload, &mut pkt);
            if stream.write_all(pkt.as_slice()).await.is_err() {
                return;
            }
        }
    }
}""", filename="examples/mini_redis/src/main.rt")}

<h2>Avoiding lock contention during publish</h2>
<p>When a client sends <code>PUBLISH news v0.8.0</code>, <code>Db::publish</code> snapshots matching senders while holding the lock, immediately unlocks the mutex, and delivers messages outside the lock:</p>
{code_block("""#[partial]
fn publish(&self, channel: &[u8], payload: &[u8]) -> i64 {
    let mut targets: Vec<MpscSender<Vec<u8>>> = Vec::new();
    let mut guard = self.inner.lock();
    let mut i: usize = 0;
    while i < guard.subs.len() {
        if guard.subs[i].0.as_slice() == channel {
            targets.push(guard.subs[i].1.clone());
        }
        i += 1;
    }
    guard.unlock();

    let mut delivered: i64 = 0;
    let mut k: usize = 0;
    while k < targets.len() {
        let mut msg = Vec::with_capacity(payload.len());
        msg.extend_from_slice(payload);
        if targets[k].try_send(msg).is_ok() { delivered += 1; }
        k += 1;
    }
    delivered
}""", filename="examples/mini_redis/src/main.rt")}

<p>Always bound channel capacities. An unbounded channel paired with a slow TCP subscriber will eventually exhaust process memory; <code>mpsc_channel(32)</code> applies clear backpressure or drops slow consumers predictably.</p>
""",
        TUTORIAL_CHAPTERS,
    )

    pages["tutorial/io.html"] = render_doc_page(
        "tutorial/io.html",
        "I/O",
        "Read and write streams cleanly, split TCP sockets into owned halves, and understand rattle_async_core I/O traits.",
        "tutorial",
        f"""
<h2>Ergonomic stream methods</h2>
<p><code>AsyncTcpStream</code> provides direct <code>async</code> methods for everyday I/O without exposing manual pinning syntax:</p>
<ul>
  <li><code>stream.read(&amp;mut buf).await</code> reads up to <code>buf.len()</code> bytes. Returning <code>Ok(0)</code> signals clean peer EOF.</li>
  <li><code>stream.read_exact(&amp;mut buf).await</code> loops until the entire slice is filled or returns <code>UnexpectedEof</code>.</li>
  <li><code>stream.write(&amp;data).await</code> writes one non-blocking chunk and returns the byte count accepted by the kernel.</li>
  <li><code>stream.write_all(&amp;data).await</code> loops until every byte has been written to the socket.</li>
</ul>

<h2>Splitting a TCP stream across two tasks</h2>
<p>When a protocol needs one task continuously reading frames while another task writes responses or heartbeats, split the socket into independent owned halves:</p>
{code_block("""let (mut reader, mut writer) = stream.into_split();

let write_task = h.spawn(async move {
    let _ = writer.write_all(b"+HELLO\\r\\n").await;
});

let mut buf = [0u8; 1024];
let n = reader.read(&mut buf).await?;
let _ = write_task.await;""", filename="split_stream.rt")}

<h2>How AsyncRead and AsyncWrite work in rattle_async_core</h2>
<p>Generic protocol crates such as <code>rattle-tls</code> accept any transport implementing <code>rattle_async_core::AsyncRead</code> and <code>AsyncWrite</code>. Those traits intentionally use poll methods rather than <code>async fn</code> in traits:</p>
{code_block("""pub trait AsyncRead {
    fn poll_read(
        &pin mut self,
        cx: &mut Context<'_>,
        buf: &mut [u8],
    ) -> Poll<std::io::Result<usize>>;
}

pub trait AsyncWrite {
    fn poll_write(
        &pin mut self,
        cx: &mut Context<'_>,
        buf: &[u8],
    ) -> Poll<std::io::Result<usize>>;

    fn poll_flush(&pin mut self, cx: &mut Context<'_>) -> Poll<std::io::Result<()>>;
    fn poll_shutdown(&pin mut self, cx: &mut Context<'_>) -> Poll<std::io::Result<()>>;
}""", filename="crates/core/src/traits.rt")}
<p>Using <code>&amp;pin mut self</code> leverages Rattle's native language-level pinning with zero <code>unsafe</code> blocks, and keeps traits compatible with AnTT verification contracts (which do not permit clauses on trait <code>async fn</code>).</p>
""",
        TUTORIAL_CHAPTERS,
    )

    pages["tutorial/framing.html"] = render_doc_page(
        "tutorial/framing.html",
        "Framing",
        "Turn a raw TCP byte stream into structured RESP2 frames while handling partial reads and coalesced packets.",
        "tutorial",
        f"""
<h2>Why TCP needs a framing layer</h2>
<p>TCP is a stream of bytes, not a stream of messages. A single <code>read()</code> call may return half of a command, or three pipelined commands concatenated together. Framing separates wire parsing from command dispatch.</p>

<h2>Modeling RESP2 frames</h2>
<p>Mini-Redis defines six RESP2 frame variants covering simple strings (<code>+</code>), errors (<code>-</code>), integers (<code>:</code>), bulk strings (<code>$</code>), nulls (<code>$-1</code>), and arrays (<code>*</code>):</p>
{code_block("""#[derive(Clone, Drop, PartialEq, Eq)]
enum Frame {
    Simple(String),
    Error(String),
    Integer(i64),
    Bulk(Vec<u8>),
    Null,
    Array(Vec<Frame>),
}""", filename="examples/mini_redis/src/main.rt")}

<h2>Incremental parsing loop</h2>
<p><code>parse_frame(buf, pos)</code> returns <code>Some((frame, next_offset))</code> when a complete frame is buffered, or <code>None</code> when more bytes must arrive from the socket. The connection handler drains every complete frame from <code>read_buf</code> before issuing another <code>stream.read</code>:</p>
{code_block("""let mut read_buf: Vec<u8> = Vec::new();
let mut tmp = [0u8; 4096];

loop {
    while let Some((frame, consumed)) = parse_frame(read_buf.as_slice(), 0) {
        let mut rest = Vec::with_capacity(read_buf.len().saturating_sub(consumed));
        rest.extend_from_slice(&read_buf[consumed..]);
        read_buf = rest;

        // Dispatch command and write encoded reply...
    }

    match race(stream.read(&mut tmp), stop.cancelled()).await {
        EitherOut::Second(()) => return,
        EitherOut::First(Ok(0)) => return,
        EitherOut::First(Ok(n)) => read_buf.extend_from_slice(&tmp[..n]),
        EitherOut::First(Err(_)) => return,
    }
}""", filename="examples/mini_redis/src/main.rt")}

<p>Notice two defensive habits in <code>parse_frame</code>: every arithmetic step uses <code>saturating_add</code> or <code>checked_add</code>, and every slice uses byte indices checked against <code>buf.len()</code> before indexing so malformed network traffic can never trigger an arithmetic overflow or panic.</p>
""",
        TUTORIAL_CHAPTERS,
    )

    pages["tutorial/async-in-depth.html"] = render_doc_page(
        "tutorial/async-in-depth.html",
        "Async in Depth",
        "How Futures, native pin fields, one-word Task wakers, inline reactors, and cooperative budgeting work under the hood.",
        "tutorial",
        f"""
<h2>Futures are lazy state machines</h2>
<p>Calling an <code>async fn</code> does not start executing it; it returns a value implementing <code>Future</code>. Progress happens only when an executor drives <code>poll(&amp;pin mut self, cx: &amp;mut Context&lt;'_&gt;)</code>. If the operation is not ready, the future registers the context's <code>Waker</code> with a reactor or channel and returns <code>Poll::Pending</code>.</p>

<h2>Native pin fields replace unsafe pin projection</h2>
<p>In Rust, combinators such as <code>Join</code> and <code>Race</code> must either use <code>unsafe</code> <code>Pin::new_unchecked</code> or procedural macros like <code>pin-project-lite</code>. Rattle supports structural pinning directly in the type system:</p>
{code_block("""pub enum Stage<F, T> {
    Waiting(pin F),
    Done(T),
}""", filename="crates/core/src/combinators.rt")}
<p>Because the compiler tracks <code>pin</code> fields natively, <code>rattle-async</code> implements every combinator, stream wrapper, and future adapter with zero <code>unsafe</code> pinning anywhere in the codebase.</p>

<h2>One-word core::task::Task wakers</h2>
<p>Instead of constructing manual <code>RawWakerVTable</code> pointers with <code>Waker::from_raw</code>, every task handle in <code>rattle-async</code> implements Rattle's <code>core::task::Task</code> trait directly on a single-word <code>Arc&lt;TaskWake&gt;</code> with an exact task ID for <code>will_wake()</code> coalescing.</p>

<h2>Inline reactor parking</h2>
<p>Early prototypes often spawn a dedicated OS thread for <code>epoll</code> or <code>kqueue</code>, paying cross-thread mutex and self-pipe overhead on every I/O event. In <code>rattle-async</code>:</p>
<ul>
  <li><code>CurrentThread</code>, <code>LocalSet</code>, and <code>ThreadPerCore</code> park directly inside <code>kevent</code>, <code>epoll_wait</code>, or <code>poll</code> on the worker thread itself with timeout equal to the next timer deadline (zero extra OS threads).</li>
  <li><code>MultiThread</code> coordinates reactor ownership through an atomic <code>driver_lock</code> and <code>event_interval</code> (default <code>61</code> ticks) so whichever worker becomes idle drives OS readiness inline.</li>
</ul>

<h2>Cooperative poll budget</h2>
<p>A tight loop reading from a continuously ready channel could monopolize a worker thread and starve timers or peer sockets. Hot channel and TCP paths consume from a <code>COOP_BUDGET = 128</code> budget proved in AnTT to force a yield once exhausted. Opt out deliberately with <code>rattle_async::task::unconstrained(fut)</code> when you want greedy draining.</p>
""",
        TUTORIAL_CHAPTERS,
    )

    pages["tutorial/select-and-streams.html"] = render_doc_page(
        "tutorial/select-and-streams.html",
        "Select and Streams",
        "Race concurrent futures with race and select!, run operations in parallel with join, and iterate async streams.",
        "tutorial",
        f"""
<h2>Racing two futures cleanly</h2>
<p>When a task must wait for whichever event happens first, such as reading a socket or receiving a shutdown notice, use <code>rattle_async::task::race</code> (or the <code>select!</code> macro):</p>
{code_block("""use rattle_async::task::{EitherOut, race};

match race(stream.read(&mut buf), stop.cancelled()).await {
    EitherOut::First(Ok(n)) => { /* handle n bytes */ }
    EitherOut::First(Err(_)) => return,
    EitherOut::Second(()) => return, // shutdown requested
}""", filename="race_example.rt")}
<p>When one branch completes, the losing future is dropped immediately. Because <code>race</code> stores both branches in native <code>pin</code> slots, dropping an uncompleted branch runs its destructor safely without <code>unsafe</code> code.</p>

<h2>Running futures concurrently with join</h2>
<p>To wait for two independent operations to both finish without spawning separate tasks, use <code>rattle_async::task::join</code> (or <code>join!</code>):</p>
{code_block("""use rattle_async::task::join;

let (a, b) = join(fetch_header(&h), fetch_body(&h)).await;""", filename="join_example.rt")}

<h2>Timeouts with time::timeout</h2>
<p>Deadlines are built directly on racing a future against the monotonic hashed timer wheel:</p>
{code_block("""use rattle_async::time::timeout;

match timeout(&h, 500, socket.read(&mut buf)).await {
    Ok(Ok(n)) => { /* received within 500ms */ }
    Ok(Err(e)) => { /* I/O error */ }
    Err(_elapsed) => { /* timed out after 500ms */ }
}""", filename="timeout_example.rt")}

<h2>Async Streams</h2>
<p><code>rattle_async_core::Stream</code> represents an asynchronous sequence of items using <code>poll_next(&amp;pin mut self, cx: &amp;mut Context&lt;'_&gt;) -&gt; Poll&lt;Option&lt;Self::Item&gt;&gt;</code>. Pull items ergonomically with <code>next(&amp;pin mut stream).await</code> or combine streams with <code>race</code> to multiplex inputs inside a single task.</p>

<h2>Where to go next</h2>
<p>You now have every building block used in <a href="https://github.com/danieljohnmorris/rattle-async/blob/main/examples/mini_redis/src/main.rt"><code>examples/mini_redis</code></a>. Continue to the <a href="../topics/bridging.html">Topic Guides</a> for synchronous bridging, graceful shutdown, deterministic <code>SimCluster</code> testing, and live task dumps.</p>
""",
        TUTORIAL_CHAPTERS,
    )

    return pages


def build_topic_pages() -> dict[str, str]:
    pages: dict[str, str] = {}

    pages["topics/bridging.html"] = render_doc_page(
        "topics/bridging.html",
        "Bridging with Sync Code",
        "Call async libraries cleanly from synchronous Rattle programs and isolate blocking work inside async servers.",
        "topics",
        f"""
<h2>Calling async code from a synchronous application</h2>
<p>Not every Rattle program should be async from top to bottom. If a synchronous CLI or library needs to invoke an async HTTP or TLS client occasionally, create one <code>SyncBridge</code> and reuse it across calls rather than starting a fresh runtime every time:</p>
{code_block("""use rattle_async::SyncBridge;

#[partial]
#[unconfined]
fn fetch_status() -> u8 {
    let Ok(bridge) = SyncBridge::new(2) else { return 1; };
    let ok = bridge.block_on_with(|h| async move {
        let mut s = h.tcp_connect_addr("127.0.0.1:8080").await.ok()?;
        s.write_all(b"PING\\r\\n").await.ok()?;
        let mut buf = [0u8; 64];
        let n = s.read(&mut buf).await.ok()?;
        Some(n > 0)
    });
    let _ = bridge.shutdown_timeout(1_000);
    if ok == Some(true) { 0 } else { 1 }
}""", filename="sync_bridge.rt")}

<h2>Running blocking work inside an async runtime</h2>
<p>Never execute slow CPU loops, blocking filesystem calls, or synchronous C libraries directly on async worker threads; doing so stalls every other task queued on that worker. Use one of two escapes:</p>
<ul>
  <li><code>handle.spawn_blocking(|| heavy_work())</code> dispatches the closure to a bounded, reusable blocking thread pool (configured via <code>.max_blocking_threads(n)</code>) and returns a <code>JoinHandle</code> you can <code>.await</code>.</li>
  <li><code>rattle_async::task::block_in_place(|| ...)</code> hands off work and wakes a sibling worker before running a synchronous section on the current OS thread.</li>
</ul>

<h2>When to stay purely synchronous</h2>
<p>If your whole binary performs one network request at a time, skip the async runtime altogether. For TLS 1.3 specifically, <a href="https://danieljohnmorris.github.io/rattle-tls/manual/index.html"><code>rattle_tls::sync::TlsStream</code></a> works directly on blocking sockets with zero async runtime dependency.</p>
""",
        TOPIC_GUIDES,
    )

    pages["topics/shutdown.html"] = render_doc_page(
        "topics/shutdown.html",
        "Graceful Shutdown",
        "Tell running tasks to stop, wait for in-flight connections to finish, and enforce a hard drain timeout.",
        "topics",
        f"""
<h2>Three parts of clean shutdown</h2>
<p>Shutting down a server abruptly drops in-flight replies and can corrupt stateful protocols. Clean shutdown separates three steps:</p>
<ol>
  <li><strong>Signal</strong> every task to stop accepting new work via a <code>CancellationToken</code>.</li>
  <li><strong>Track</strong> every active task using a <code>TaskTracker</code>.</li>
  <li><strong>Drain</strong> until all tracked tasks exit or a bounded timeout elapses.</li>
</ol>

<h2>Using GracefulShutdown</h2>
<p><code>rattle_async::GracefulShutdown</code> combines <code>CancellationToken</code> and <code>TaskTracker</code> into one small helper:</p>
{code_block("""use rattle_async::{GracefulShutdown, Handle};
use rattle_async::task::{EitherOut, race};

#[partial]
#[unconfined]
async fn run_server(h: Handle) {
    let listener = h.tcp_bind_addr("127.0.0.1:8080").unwrap();
    let shutdown = GracefulShutdown::new();
    let accept_stop = shutdown.token();

    loop {
        match race(listener.accept(), accept_stop.cancelled()).await {
            EitherOut::Second(()) => break,
            EitherOut::First(Ok((stream, _))) => {
                let _ = shutdown.spawn(&h, |tok| async move {
                    handle_connection(stream, tok).await;
                });
            }
            EitherOut::First(Err(_)) => break,
        }
    }

    // Trigger cancellation (if not already triggered) and wait up to 5 seconds.
    let all_drained = shutdown.drain_with_timeout(&h, 5_000).await;
    println!("graceful drain complete: {all_drained}");
}""", filename="shutdown.rt")}

<h2>Handling OS signals</h2>
<p>Wire <code>rattle_async::signal::ctrl_c(&amp;h).await</code> (or <code>shutdown.trigger()</code> from an admin command or test harness) to start the drain sequence cleanly.</p>
""",
        TOPIC_GUIDES,
    )

    pages["topics/testing.html"] = render_doc_page(
        "topics/testing.html",
        "Deterministic Testing",
        "Test timeouts, network partitions, packet drops, and host crashes in milliseconds with SimRuntime and SimCluster.",
        "topics",
        f"""
<h2>Why wall-clock network tests flake</h2>
<p>Integration tests that sleep for real milliseconds and rely on OS thread scheduling are slow in CI and nearly impossible to reproduce when a subtle race appears once in ten thousand runs.</p>

<h2>SimRuntime: virtual clock, seeded task order</h2>
<p><code>SimRuntime</code> replaces OS timers with a deterministic virtual clock and selects runnable tasks from a seeded PRNG. Sleeping for 1,000 simulated seconds across 500 actors completes in under 5 milliseconds of wall-clock time.</p>

<h2>SimCluster: multi-host TCP and fault injection</h2>
<p><code>SimCluster</code> layers a deterministic virtual network onto <code>SimRuntime</code>. Hosts communicate over <code>SimTcpListener</code> and <code>SimTcpStream</code> (which implement the same <code>AsyncRead</code> and <code>AsyncWrite</code> traits as real sockets):</p>
{code_block("""use rattle_async::RuntimeBuilder;

let mut cluster = RuntimeBuilder::new_sim_cluster(42).build_sim_cluster();
cluster.add_host("primary");
cluster.add_host("replica");
cluster.set_latency_ms(2, 15);
cluster.set_drop_rate_pct(5);

// Sever connectivity between hosts without touching real kernel interfaces.
cluster.partition("primary", "replica");
cluster.run_until_idle();

// Heal the partition and verify convergence.
cluster.heal("primary", "replica");
let stats = cluster.run_until_idle();
println!("trace_hash=0x{:x} delivered={}", stats.trace_hash, stats.packets_delivered);""", filename="sim_cluster_test.rt")}

<h2>Bit-for-bit replay</h2>
<p>Every run returns a <code>trace_hash</code> covering scheduling choices, virtual timestamps, drops, and deliveries. When a chaos test fails under seed <code>0x91ab</code>, rerunning with seed <code>0x91ab</code> replays the exact failure sequence locally every single time.</p>
""",
        TOPIC_GUIDES,
    )

    pages["topics/observability.html"] = render_doc_page(
        "topics/observability.html",
        "Metrics and Task Dumps",
        "Inspect live worker counters, poll latency buckets, and stuck tasks without running an external console daemon.",
        "topics",
        f"""
<h2>Zero-dependency RuntimeMetrics</h2>
<p>Every <code>Runtime</code>, <code>Handle</code>, and <code>LocalRuntime</code> exposes atomic counters updated on the live execution path:</p>
{code_block("""let m = h.metrics();
println!(
    "workers={} active={} spawned={} completed={} polls={} steals={} lifo_hits={} wakeups={}",
    m.num_workers(),
    m.active_tasks(),
    m.spawned_total(),
    m.completed_total(),
    m.polls_total(),
    m.steals_total(),
    m.lifo_hits_total(),
    m.reactor_wakeups(),
);""", filename="metrics.rt")}

<p>Poll durations are also bucketed into four latency bands (<code>&lt;100us</code>, <code>&lt;1ms</code>, <code>&lt;10ms</code>, and <code>&gt;=10ms</code>) so you can spot tasks that accidentally run blocking work on an async worker thread.</p>

<h2>Live TaskDump for deadlock inspection</h2>
<p>Call <code>h.dump_tasks()</code> or <code>h.format_task_dump()</code> at any time (for example from a diagnostic endpoint or watchdog timer) to print every tracked task's ID, optional <code>spawn_named</code> label, current proved lifecycle state (<code>Idle</code>, <code>Scheduled</code>, <code>Polling</code>, <code>Notified</code>, <code>Completed</code>, <code>Cancelled</code>), poll count, and age in milliseconds:</p>
{code_block("""let _ = h.spawn_named("accept-loop", async move { /* ... */ });
let report = h.format_task_dump();
println!("{report}");""", filename="task_dump.rt")}
""",
        TOPIC_GUIDES,
    )

    pages["topics/glossary.html"] = render_doc_page(
        "topics/glossary.html",
        "Glossary",
        "Short definitions of Rattle and async runtime terms used across the rattle-async documentation.",
        "topics",
        """
<h2>AnTT</h2>
<p>Rattle's built-in theorem prover and verification language. Pure <code>#![total]</code> functions with <code>requires</code> and <code>ensures</code> clauses are checked by <code>rattle theorem</code> and <code>rattle verdict</code> with zero axioms and zero holes.</p>

<h2>ARMv8.1 LSE</h2>
<p>Large System Extensions atomic instructions (such as <code>ldaddal</code> and <code>casal</code>) introduced in ARMv8.1. Older ARMv8.0 Cortex-A53 cores such as Raspberry Pi Zero 2 W trap with <code>SIGILL</code> on LSE opcodes. <code>rattle-async</code> verifies that its <code>aarch64-linux</code> static-PIE builds emit zero LSE instructions.</p>

<h2>Inline reactor</h2>
<p>A reactor architecture where worker threads call <code>kevent</code>, <code>epoll_wait</code>, or <code>poll</code> directly when idle rather than dedicating a separate OS background thread to I/O readiness.</p>

<h2>Native pin fields</h2>
<p>Rattle's structural pinning keyword (<code>Waiting(pin F)</code>, <code>&amp;pin mut self</code>). Eliminates the need for <code>unsafe</code> <code>Pin::new_unchecked</code> projections in async combinators.</p>

<h2>#[partial] and #[unconfined]</h2>
<p>Rattle function attributes. <code>#[partial]</code> marks functions that may loop indefinitely (for example, an accept loop). <code>#[unconfined]</code> marks functions that perform external OS effects such as network I/O or reading the system clock.</p>

<h2>Task (core::task::Task)</h2>
<p>Rattle's safe 1-word trait for constructing a <code>Waker</code> without unsafe <code>RawWaker</code> vtables.</p>

<h2>#![total]</h2>
<p>Crate or module mode requiring every function to terminate and contain no unconfined OS side effects. All seven formally proved kernels in <code>rattle-async</code> are <code>#![total]</code>.</p>
""",
        TOPIC_GUIDES,
    )

    return pages


def build_reference_pages() -> dict[str, str]:
    pages: dict[str, str] = {}

    pages["from-tokio.html"] = render_doc_page(
        "from-tokio.html",
        "Coming from Tokio",
        "Map familiar Tokio patterns to rattle-async, and see where Rattle's ownership model and prover choose a different design.",
        "tutorial",
        f"""
<h2>Side-by-side API mapping</h2>
<div class="table-scroll">
  <table>
    <thead><tr><th>Tokio (Rust)</th><th>rattle-async (Rattle)</th><th>Notes</th></tr></thead>
    <tbody>
      <tr><td><code>#[tokio::main]</code></td><td><code>rattle_async::run(|h| async move {{ ... }})</code></td><td>Explicit <code>Handle</code>; no hidden thread-local state</td></tr>
      <tr><td><code>#[tokio::main(flavor = "current_thread")]</code></td><td><code>rattle_async::run_local(|h| async move {{ ... }})</code></td><td>Single-thread inline reactor (0 extra threads)</td></tr>
      <tr><td><code>tokio::spawn(fut)</code></td><td><code>h.spawn(fut)</code> / <code>h.spawn_named("x", fut)</code></td><td>Returns <code>JoinHandle&lt;T&gt;</code>; <code>abort_handle()</code> for cancellation</td></tr>
      <tr><td><code>TcpListener::bind("127.0.0.1:8080")</code></td><td><code>h.tcp_bind_addr("127.0.0.1:8080")</code></td><td>Supports <code>"ip:port"</code> and <code>":port"</code></td></tr>
      <tr><td><code>TcpStream::connect("host:443")</code></td><td><code>h.tcp_connect_str("host:443")</code></td><td>IPv4 literal or async RFC 1035 DNS lookup</td></tr>
      <tr><td><code>stream.read(&amp;mut buf).await</code></td><td><code>stream.read(&amp;mut buf).await</code></td><td>Direct methods plus <code>AsyncRead</code>/<code>AsyncWrite</code> traits</td></tr>
      <tr><td><code>tokio::select!</code> / <code>tokio::join!</code></td><td><code>race(a, b)</code> / <code>select!</code> / <code>join(a, b)</code></td><td>Zero-<code>unsafe</code> native <code>pin</code> storage</td></tr>
      <tr><td><code>tokio::sync::mpsc</code> / <code>oneshot</code> / <code>broadcast</code> / <code>watch</code></td><td><code>rattle_async::sync::*</code></td><td>Proved queue, permit, and lag kernels</td></tr>
      <tr><td><code>tokio_util::sync::CancellationToken</code> + <code>TaskTracker</code></td><td><code>rattle_async::GracefulShutdown</code></td><td>Built in; no separate utility crate needed</td></tr>
      <tr><td><code>turmoil</code></td><td><code>RuntimeBuilder::new_sim_cluster(seed)</code></td><td>Built-in seeded multi-host TCP fault simulator</td></tr>
      <tr><td><code>tokio-console</code></td><td><code>h.metrics()</code> + <code>h.dump_tasks()</code></td><td>Zero-dependency in-process inspection</td></tr>
    </tbody>
  </table>
</div>

<h2>Why Handle is passed explicitly</h2>
<p>In Tokio, calling <code>tokio::spawn</code> reaches into thread-local storage to find the active runtime. Passing <code>Handle</code> explicitly in Rattle eliminates thread-local prover walls, makes dependency injection obvious in tests, and lets the same handler run unchanged on <code>MultiThread</code>, <code>CurrentThread</code>, or <code>SimCluster</code>.</p>

<h2>Zero unsafe pinning</h2>
<p>You do not need <code>pin-project-lite</code> or <code>tokio::pin!</code> macros for structural fields. Rattle's native <code>pin</code> field modifier and <code>&amp;pin mut self</code> make custom futures and trait implementations safe without <code>unsafe</code> blocks.</p>
""",
        REFERENCE_PAGES,
    )

    pages["architecture.html"] = render_doc_page(
        "architecture.html",
        "Architecture",
        "How rattle-async organizes its 14 crates, inline OS reactors, lock-free scheduler, and AnTT-proved core.",
        "architecture",
        """
<h2>Crate layering</h2>
<p><code>rattle-async</code> is organized as small, independently testable crates (each kept under 1,000 lines of code) so library authors only pull in what they need and every base crate verifies cleanly on stock Rattle 0.1.0:</p>
<div class="table-scroll">
  <table>
    <thead><tr><th>Crate</th><th>Responsibility</th><th>OS dependencies</th></tr></thead>
    <tbody>
      <tr><td><code>rattle_async_core</code></td><td><code>AsyncRead</code>, <code>AsyncWrite</code>, <code>Stream</code>, combinators, proved lifecycle/ring/wheel/scheduler laws</td><td>None (<code>#![total]</code> kernels)</td></tr>
      <tr><td><code>rattle_async_sync</code></td><td><code>oneshot</code>, bounded <code>mpsc</code>, <code>Semaphore</code>, <code>Notify</code>, <code>AsyncMutex</code>, <code>CancellationToken</code>, <code>TaskTracker</code></td><td>None (atomics + mutex)</td></tr>
      <tr><td><code>rattle_async_channels</code></td><td><code>unbounded_mpsc</code>, <code>broadcast</code>, <code>watch</code>, <code>AsyncRwLock</code>, <code>Barrier</code></td><td>None</td></tr>
      <tr><td><code>rattle_async_metrics</code></td><td>Atomic <code>RuntimeMetrics</code> counters, poll latency buckets, live <code>TaskDump</code> registry</td><td>Monotonic clock</td></tr>
      <tr><td><code>rattle_async_executor</code></td><td><code>CurrentThread</code>, <code>LocalSet</code>, lock-free Chase-Lev <code>MultiThread</code> pool, reusable <code>BlockingPool</code></td><td>OS threads</td></tr>
      <tr><td><code>rattle_async_sim</code> / <code>sim_net</code></td><td><code>SimRuntime</code> virtual clock and <code>SimCluster</code> multi-host TCP fault simulator</td><td>None (deterministic)</td></tr>
      <tr><td><code>rattle_async_io</code></td><td><code>BufReader</code>, <code>BufWriter</code>, <code>lines</code>, <code>copy</code>, <code>copy_bidirectional</code></td><td>None</td></tr>
      <tr><td><code>rattle_async_reactor</code></td><td>Inline <code>KqueueReactor</code>, <code>EpollReactor</code>, <code>PollReactor</code>, hashed timer wheel, generational slab</td><td>Platform syscalls</td></tr>
      <tr><td><code>rattle_async_net</code></td><td>IPv4/IPv6 TCP, UDP, Unix domain sockets, <code>SocketAddrV4::parse</code>, <code>time::sleep</code>/<code>timeout</code></td><td>POSIX sockets</td></tr>
      <tr><td><code>rattle_async_dns</code></td><td>Async RFC 1035 UDP/TCP resolver with proved compression-pointer bounds</td><td>UDP/TCP sockets</td></tr>
      <tr><td><code>rattle_async_fs</code></td><td>Async filesystem helpers and signal handlers</td><td>Filesystem / signals</td></tr>
      <tr><td><code>rattle_async</code></td><td>Umbrella crate: <code>run</code>, <code>run_local</code>, <code>RuntimeBuilder</code>, <code>SyncBridge</code>, <code>GracefulShutdown</code></td><td>Re-exports base stack</td></tr>
      <tr><td><code>rattle_async_uring</code></td><td>Optional Linux <code>io_uring</code> reactor and lock-free ring-per-thread <code>LocalIoUring</code></td><td>Linux <code>io_uring</code></td></tr>
    </tbody>
  </table>
</div>

<h2>Direct proof-to-code wiring</h2>
<p>Rather than maintaining a separate formal model that drifts away from the implementation, live runtime crates call the proved `#![total]` functions directly:</p>
<ul>
  <li><code>crates/executor/src/pool.rt</code> invokes <code>lifo_step</code>, <code>steal_half</code>, and <code>coop_consume</code> from <code>rattle_async_core</code>.</li>
  <li><code>crates/channels</code> invokes <code>broadcast_lag</code> directly for lagged subscriber math.</li>
  <li><code>crates/reactor</code> invokes generational slab and timer wheel helpers directly.</li>
  <li><code>crates/uring</code> invokes the proved 4-state cancellation/CQE state machine before releasing DMA buffers.</li>
</ul>

<h2>Inline reactor vs dedicated reactor thread</h2>
<p>Every single-thread mode (<code>CurrentThread</code>, <code>LocalSet</code>, <code>ThreadPerCore</code>) parks directly inside <code>kevent</code>, <code>epoll_wait</code>, or <code>poll</code> when no local tasks are runnable. In <code>MultiThread</code> mode, workers contend for an atomic <code>driver_lock</code> and poll OS readiness inline every <code>event_interval</code> ticks (default <code>61</code>) or when parking idle, eliminating the extra OS thread and cross-thread wake latency.</p>
""",
        REFERENCE_PAGES,
    )

    pages["proofs.html"] = render_doc_page(
        "proofs.html",
        "Formal Proofs and Claims Table",
        "What rattle-async proves in AnTT, what is checked by CI and tests, and what remains in the trusted computing base.",
        "proofs",
        f"""
<h2>Claims table</h2>
<div class="table-scroll">
  <table>
    <thead><tr><th>Component</th><th>Claim</th><th>Status</th><th>Evidence</th></tr></thead>
    <tbody>
      <tr><td><code>crates/core/src/lifecycle.rt</code></td><td>Single-poller exclusivity, no lost wakeups during poll, terminal finality, safe cancellation across 6 task states</td><td><strong>Proved in AnTT</strong></td><td><code>verify_core.rt</code> (<code>0 axioms</code>, <code>0 holes</code>, 3 targets, 3 negative mutations)</td></tr>
      <tr><td><code>crates/core/src/ring.rt</code>, <code>wheel.rt</code></td><td>Power-of-two FIFO ring bounds without overflow; monotonic timer saturation and timeout clamping</td><td><strong>Proved in AnTT</strong></td><td>Direct public <code>requires</code>/<code>ensures</code> + <code>verify_core.rt</code></td></tr>
      <tr><td><code>crates/core/src/laws.rt</code></td><td>LIFO starvation cap (<code>&lt;= 3</code>), half-steal task conservation, cooperative budget yield (<code>&lt;= 128</code>), <code>io_uring</code> buffer safety</td><td><strong>Proved in AnTT</strong></td><td>Direct public contracts + <code>verify_runtime_laws.rt</code>, <code>verify_uring.rt</code>, <code>verify_scale.rt</code></td></tr>
      <tr><td><code>crates/sync</code> &amp; <code>channels</code> kernels</td><td>Oneshot single delivery, bounded MPSC invariants, semaphore permit conservation, broadcast lag, watch monotonicity, RwLock exclusivity</td><td><strong>Proved in AnTT</strong></td><td><code>verify_sync.rt</code> + <code>verify_channels.rt</code> (6 negative mutations)</td></tr>
      <tr><td><code>crates/dns/src/laws.rt</code>, <code>wire.rt</code></td><td>RFC 1035 compression-pointer cycle impossibility (strictly decreasing offset, <code>&lt;= 16</code> hops), label/QNAME/RR bounds, TXID match</td><td><strong>Proved in AnTT + <code>#[never_panics]</code></strong></td><td>Direct <code>#[never_panics]</code> wire parsers + <code>verify_dns.rt</code> (4 negative mutations)</td></tr>
      <tr><td><code>crates/net/src/sys.rt</code></td><td>Panic-free <code>SocketAddrV4::parse</code></td><td><strong>Compiler-checked + Tested</strong></td><td><code>#[never_panics]</code> + <code>tests/test_mini_redis.rt</code></td></tr>
      <tr><td><code>aarch64-linux</code> static-PIE</td><td>Zero <code>PT_INTERP</code> dynamic linker dependency; zero ARMv8.1 LSE opcodes</td><td><strong>ELF disassembly + Docker</strong></td><td><code>scripts/check_aarch64_elf.py</code> + <code>FROM scratch</code> container runs</td></tr>
      <tr><td>Security review</td><td>Multi-round adversarial audit (<code>DeepSeek-V4.1-Flash-1214-Uncensored</code>)</td><td><strong>AI-assisted (not human-audited)</strong></td><td><a href="https://github.com/danieljohnmorris/rattle-async/blob/main/docs/security-audit-deepseek.md">Audit report</a></td></tr>
      <tr><td>OS kernels, Rattle backend, CPUs</td><td>Syscall semantics, thread preemption, compiler codegen</td><td><strong>Assumed (TCB)</strong></td><td>Outside AnTT proof scope</td></tr>
    </tbody>
  </table>
</div>

<h2>Negative mutation verification</h2>
<p>A theorem that is accidentally vacuous passes forever. To catch weak contracts, <code>scripts/prove.py --negative</code> mutates each kernel (22 distinct bugs across all 7 kernels), checks that the mutated Rattle source still parses cleanly, and verifies that <code>rattle theorem</code> rejects the broken invariant with zero binary emitted.</p>

<h2>Reproducing all proof gates</h2>
{code_block("""python3 scripts/ci_check.py
python3 scripts/prove.py --suite all --target arm64-macos --negative
python3 scripts/prove.py --suite all --target aarch64-linux
python3 scripts/prove.py --suite all --target x86_64-linux""", lang="sh")}
""",
        REFERENCE_PAGES,
    )

    pages["benchmarks.html"] = render_doc_page(
        "benchmarks.html",
        "Benchmarks",
        "Measured dev and -O3 results on Apple Silicon and Linux 6.12 aarch64, with methodology caveats and commands to reproduce locally.",
        "benchmarks",
        f"""
<h2>Methodology and caveats</h2>
<p>Microbenchmarks measure narrow paths and should be read alongside full workload profiling:</p>
<ul>
  <li>Loopback TCP and HTTP tests include kernel socket buffer copies in addition to scheduler and reactor overhead.</li>
  <li><code>aarch64-linux</code> results run inside Docker Desktop (<code>linux/arm64</code>, Linux 6.12) on Apple Silicon, where virtualized vCPU scheduling affects multi-thread contention numbers.</li>
  <li>We do not invent or extrapolate competitor figures for other Rattle runtimes that do not publish a comparable cross-platform <code>-O3</code> harness.</li>
</ul>

<h2>Apple Silicon (arm64-macos)</h2>
<div class="table-scroll">
  <table>
    <thead><tr><th>Workload</th><th class="num">Dev build</th><th class="num">-O3 build</th></tr></thead>
    <tbody>
      <tr><td>MPSC 1T (50,000 messages, cap 64)</td><td class="num">3.57M msg/s (14 ms)</td><td class="num">16.67M msg/s (3 ms)</td></tr>
      <tr><td>MPSC 4T work-stealing (40,000 messages)</td><td class="num">1.33M msg/s (30 ms)</td><td class="num">1.54M msg/s (26 ms)</td></tr>
      <tr><td><code>SimRuntime</code> (500 actors, 1,000s virtual time)</td><td class="num">111,111x (9 ms)</td><td class="num">333,333x (3 ms)</td></tr>
      <tr><td><code>SimCluster</code> (200 RPCs, 42 drops, 2,677 ms virtual)</td><td class="num">66.7k RPC/s (3 ms)</td><td class="num">200k RPC/s (&lt; 1 ms)</td></tr>
      <tr><td>TCP echo 64 clients (512 KiB), inline <code>KqueueReactor</code></td><td class="num">50.0 MiB/s (10 ms)</td><td class="num">55.6 MiB/s (9 ms)</td></tr>
      <tr><td>TCP echo 64 clients (512 KiB), <code>ThreadPerCore</code> + <code>Kqueue</code></td><td class="num">45.5 MiB/s (11 ms)</td><td class="num">55.6 MiB/s (9 ms)</td></tr>
      <tr><td>HTTP/1.1 32 clients (128 reqs), inline <code>KqueueReactor</code></td><td class="num">18,285 req/s (7 ms)</td><td class="num">18,285 req/s (7 ms)</td></tr>
      <tr><td>TCP echo 64 clients (512 KiB), inline <code>PollReactor</code></td><td class="num">41.7 MiB/s (12 ms)</td><td class="num">50.0 MiB/s (10 ms)</td></tr>
    </tbody>
  </table>
</div>

<h2>Linux 6.12 (aarch64-linux static-PIE, 0 LSE opcodes)</h2>
<div class="table-scroll">
  <table>
    <thead><tr><th>Workload</th><th class="num">Dev build</th><th class="num">-O3 build</th></tr></thead>
    <tbody>
      <tr><td><code>LocalIoUring</code> 4-core ring-per-thread (65,536 batched ops)</td><td class="num">8.19M ops/s (8 ms)</td><td class="num">21.85M ops/s (3 ms)</td></tr>
      <tr><td>MPSC 1T (50,000 messages)</td><td class="num">1.61M msg/s (31 ms)</td><td class="num">8.33M msg/s (6 ms)</td></tr>
      <tr><td><code>SimRuntime</code> (500 actors, 1,000s virtual time)</td><td class="num">45,454x (22 ms)</td><td class="num">333,333x (3 ms)</td></tr>
      <tr><td><code>SimCluster</code> (200 RPCs, 42 drops)</td><td class="num">40k RPC/s (5 ms)</td><td class="num">200k RPC/s (1 ms)</td></tr>
      <tr><td>TCP echo 64 clients, <code>ThreadPerCore</code> + <code>SO_REUSEPORT</code></td><td class="num">38.5 MiB/s (13 ms)</td><td class="num">56.9 MiB/s (9 ms)</td></tr>
      <tr><td>TCP echo 64 clients, inline <code>IoUringReactor</code></td><td class="num">31.3 MiB/s (16 ms)</td><td class="num">39.4 MiB/s (13 ms)</td></tr>
      <tr><td>HTTP/1.1 32 clients, inline <code>EpollReactor</code></td><td class="num">32,000 req/s (4 ms)</td><td class="num">32,000 req/s (4 ms)</td></tr>
      <tr><td>1,000-connection concurrent TCP stress (<code>test_six_modes</code>)</td><td class="num">51 ms (1000/1000)</td><td class="num">n/a</td></tr>
    </tbody>
  </table>
</div>

<h2>Reproducing on your machine</h2>
{code_block("""python3 scripts/build.py benches/async_bench/src/main.rt \\
  --target arm64-macos --layers uring --o3 -o build/async_bench-arm64-macos-o3
./build/async_bench-arm64-macos-o3""", lang="sh")}
""",
        REFERENCE_PAGES,
    )

    return pages


def build_legacy_redirect() -> str:
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta http-equiv="refresh" content="0; url=tutorial/index.html">
  <link rel="canonical" href="tutorial/index.html">
  <title>Redirecting to Mini-Redis Tutorial | rattle-async</title>
</head>
<body>
  <p>Redirecting to <a href="tutorial/index.html">tutorial/index.html</a>...</p>
</body>
</html>
"""


def build_proof_widget() -> str:
    bug = load_rejected_bug(ROOT)
    contract_code = code_block(
        """#![total]

fn on_wake(state: u8) -> Transition
    requires valid { state ≤ 5 }
    ensures closed { (result.next ≤ 5) × (result.flag ≤ 1) }
    ensures from_idle { state ≡ 0 → (result.next ≡ 1) × (result.flag ≡ 1) }
    ensures from_polling { state ≡ 2 → (result.next ≡ 3) × (result.flag ≡ 0) }
    ensures terminal_done { state ≡ 4 → (result.next ≡ 4) × (result.flag ≡ 0) }
{
    if state == STATE_IDLE {
        Transition { next: STATE_SCHEDULED, flag: 1 }
    } else if state == STATE_POLLING {
        Transition { next: STATE_NOTIFIED, flag: 0 }
    } else {
        Transition { next: state, flag: 0 }
    }
}""",
        lang="rattle",
        filename=bug["source_file"],
    )
    diff_and_diag = (
        f"- {bug['original_line']}\n"
        f"+ {bug['mutated_line']}\n\n"
        + trim_compiler_output(bug["compiler_output"])
    )
    rejected_code = code_block(diff_and_diag, lang="diff", filename="rattle theorem (mutated)")
    return f"""<section class="section">
    <div class="section-header">
      <h2>Compile-time concurrency contracts</h2>
      <p>Waking a task while another thread is polling it must record <code>STATE_NOTIFIED</code> so the wakeup is never dropped. AnTT proves this transition total with zero axioms, and aborts compilation if a regression breaks it.</p>
    </div>
    <div class="proof-tabs" role="tablist" aria-label="Verified contract versus injected bug">
      <button type="button" class="proof-tab is-active" role="tab" aria-selected="true" data-proof-tab="verified">Verified contract</button>
      <button type="button" class="proof-tab" role="tab" aria-selected="false" data-proof-tab="bug">Inject a 1-line bug</button>
    </div>
    <div class="proof-panel is-active" data-proof-panel="verified">
      <p class="proof-meta">Checked by <a href="https://github.com/danieljohnmorris/rattle-async/blob/main/{bug['proof_file']}"><code>{bug['proof_file']}</code></a> (<code>0 axioms</code>, <code>0 holes</code> across all three targets). <a href="proofs.html">See all 7 proved kernels &rarr;</a></p>
      {contract_code}
    </div>
    <div class="proof-panel" data-proof-panel="bug">
      <p class="proof-meta">Mutation <code>{html.escape(bug['mutation_id'])}</code> drops a wakeup arriving during <code>STATE_POLLING</code>. Verbatim AnTT compiler rejection:</p>
      {rejected_code}
    </div>
  </section>"""


def build_api_page(crate_apis: list[dict]) -> str:
    total = sum(len(c["items"]) for c in crate_apis)
    chunks: list[str] = [
        f"<p>Generated directly from <code>pub</code> items, doc comments, and contract clauses across all {len(crate_apis)} crates ({total} documented public symbols). Press <code>&#8984;K</code> or <code>Ctrl+K</code> from any page to jump straight to a symbol.</p>"
    ]
    for c in crate_apis:
        cname = c["crate"]
        items = c["items"]
        cid = slugify(cname)
        chunks.append(f'<div class="api-crate-head"><h2 id="{cid}">{html.escape(cname)}</h2><span class="api-count">{len(items)} public items</span></div>')
        for it in items:
            badges = f'<span class="api-kind">{html.escape(it["kind"])}</span>'
            if it["never_panics"]:
                badges += '<span class="api-badge-proof">#[never_panics]</span>'
            elif it["contracts"]:
                badges += '<span class="api-badge-proof">requires/ensures</span>'
            sig_html = highlight_rattle(it["signature"])
            doc_html = ""
            if it["doc"]:
                rendered_doc = re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(it["doc"]))
                doc_html = f'<p class="api-doc">{rendered_doc}</p>'
            contracts_html = ""
            if it["contracts"]:
                c_txt = "\n".join(it["contracts"])
                contracts_html = f'<pre class="api-contracts"><code class="language-rattle">{highlight_rattle(c_txt)}</code></pre>'
            chunks.append(
                f'<div class="api-item" id="{html.escape(it["slug"])}">'
                f'<div class="api-item-head">{badges}'
                f'<a class="api-name" href="#{html.escape(it["slug"])}">{html.escape(it["name"])}</a>'
                f'<span class="api-loc">{html.escape(it["file"])}:{it["line"]}</span></div>'
                f'<pre class="api-sig"><code class="language-rattle">{sig_html}</code></pre>'
                f'{doc_html}{contracts_html}</div>'
            )
    return render_doc_page(
        "api.html",
        "API Reference",
        "Public structs, traits, enums, and functions extracted directly from the rattle-async source crates.",
        "api",
        "\n".join(chunks),
        REFERENCE_PAGES,
    )


def build_search_index(crate_apis: list[dict]) -> list[dict]:
    entries: list[dict] = []
    for href, label in TUTORIAL_CHAPTERS:
        entries.append({"kind": "page", "title": label, "meta": "Tutorial", "href": href, "text": label})
    for href, label in TOPIC_GUIDES:
        entries.append({"kind": "page", "title": label, "meta": "Topic Guide", "href": href, "text": label})
    for href, label in REFERENCE_PAGES:
        entries.append({"kind": "page", "title": label, "meta": "Reference", "href": href, "text": label})
    for c in crate_apis:
        cname = c["crate"]
        for it in c["items"]:
            entries.append({
                "kind": "api",
                "title": f"{cname}::{it['name']}",
                "meta": f"{it['kind']} in {it['file']}",
                "href": f"api.html#{it['slug']}",
                "text": f"{it['signature']} {it['doc']}",
            })
    return entries


def main() -> None:
    (SITE / "tutorial").mkdir(parents=True, exist_ok=True)
    (SITE / "topics").mkdir(parents=True, exist_ok=True)
    (SITE / "assets").mkdir(parents=True, exist_ok=True)

    crate_apis = parse_crate_apis(ROOT, CRATE_ORDER)
    search_index = build_search_index(crate_apis)

    outputs: dict[str, str] = {
        "styles.css": STYLES_CSS + "\n" + SYNTAX_CSS,
        "app.js": APP_JS.replace("})();", SEARCH_AND_PROOF_JS + "\n})();"),
        "index.html": build_index(),
        "api.html": build_api_page(crate_apis),
        "tutorial.html": build_legacy_redirect(),
        "search-index.json": json.dumps(search_index, indent=2) + "\n",
    }
    outputs.update(build_tutorial_pages())
    outputs.update(build_topic_pages())
    outputs.update(build_reference_pages())

    for rel, content in outputs.items():
        path = SITE / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    sym_count = sum(len(c["items"]) for c in crate_apis)
    print(f"Generated {len(outputs)} files under {SITE} ({sym_count} API symbols indexed)")


if __name__ == "__main__":
    main()
