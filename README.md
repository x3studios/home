<div align="center">

  <a href="https://x3studios.github.io/home/">
    <img src="icon.svg" alt="Turbo Sparx Logo" width="88" height="88" />
  </a>

  <h1>Turbo Sparx</h1>

  <p>
    <strong>An automatic Sparx Maths homework completer with AI — open source, local-first, and built with automatic updates.</strong>
  </p>

  <p>
    <a href="https://x3studios.github.io/home/"><strong>Live Website</strong></a>
    &nbsp;&nbsp;·&nbsp;&nbsp;
    <a href="https://github.com/x3studios/home"><strong>Repository</strong></a>
    &nbsp;&nbsp;·&nbsp;&nbsp;
    <a href="https://github.com/x3studios/home/releases"><strong>Releases</strong></a>
    &nbsp;&nbsp;·&nbsp;&nbsp;
    <a href="https://github.com/x3studios/home/issues"><strong>Issues</strong></a>
  </p>

  <p>
    <img src="https://img.shields.io/badge/Release-Jan%201%2C%202027%2000%3A00%20GMT-f87171?style=flat-square&labelColor=0b0b0d" alt="Release Date" />
    <img src="https://img.shields.io/badge/OS-Windows%2010%20%2F%2011%20(x86%20%2F%20x64)-60a5fa?style=flat-square&labelColor=0b0b0d" alt="Target OS" />
    <img src="https://img.shields.io/badge/Package-Installer%20(.zip)-22d3ee?style=flat-square&labelColor=0b0b0d" alt="Package Format" />
    <img src="https://img.shields.io/badge/License-Open%20Source-4ade80?style=flat-square&labelColor=0b0b0d" alt="Open Source" />
  </p>

</div>

---

## Overview

**Turbo Sparx** is a completely open-source Windows desktop application designed to automate Sparx Maths homework cleanly using your own AI API key. It launches on **January 1, 2027 at 00:00 GMT** as a Windows `.zip` installer archive (`x86` & `x64`), with **Mac** and **Android** builds planned for later releases.

Track the live release countdown and unlock the download when it goes live at **[x3studios.github.io/home](https://x3studios.github.io/home/)**.

---

## Core Features

| Feature | Details |
| :--- | :--- |
| **Multi-Provider AI (BYOK)** | Plug in your own local API key for **Gemini**, **OpenAI**, or **DeepSeek** — no subscriptions or middleman servers. |
| **Built-In Auto-Updater** | Checks for new GitHub releases automatically inside the app after the initial `.zip` installation. |
| **Bookwork & Step Handling** | Tracks every question's bookwork code locally on your device to auto-fill bookwork checks and multi-step maths inputs. |
| **Configurable Pacing** | Adjustable delays and natural input timing instead of instant-submitting answers. |
| **Open Source & Private** | Full source transparency on GitHub, zero telemetry, and API keys stay strictly on your machine. |

---

## Platform & AI Support

### Platforms

| Platform | Architecture | Format | Status |
| :--- | :--- | :--- | :--- |
| **Windows 10 / 11** | `x86` / `x64` | Installer (`.zip`) | **Launching Jan 1, 2027** |
| **macOS** | — | — | Coming Later |
| **Android** | — | — | Coming Later |

### AI Providers

| Provider | Key Type | Notes | Status |
| :--- | :--- | :--- | :--- |
| **Gemini** | Local API Key (BYOK) | Free tier available via Google AI Studio | **Supported at Launch** |
| **OpenAI** | Local API Key (BYOK) | Paid API key | **Supported at Launch** |
| **DeepSeek** | Local API Key (BYOK) | Local API key | **Supported at Launch** |
| **Claude** | — | — | Coming Later |
| **Grok** | — | — | Coming Later |

---

## Getting Started (At Launch)

1. Visit **[x3studios.github.io/home](https://x3studios.github.io/home/)** or the **[Releases](https://github.com/x3studios/home/releases)** page once the countdown reaches zero.
2. Download the Windows **Installer (`.zip`)** archive for your system (`x86` or `x64`).
3. Extract the `.zip` archive and run the installer.
4. Open **Turbo Sparx**, enter your **Gemini**, **OpenAI**, or **DeepSeek** API key, and set your preferred pacing delays.
5. Future updates will be fetched automatically from within the app.

---

## FAQ

<details open>
<summary><strong>[01] How much does Turbo Sparx cost?</strong></summary>
<br />
The app itself is completely free and open source. You just plug in your own Gemini, OpenAI, or DeepSeek API key — and Gemini offers a free tier.
</details>

<details>
<summary><strong>[02] How does it handle Sparx bookwork checks?</strong></summary>
<br />
Turbo Sparx tracks every question's bookwork code locally on your device and auto-fills bookwork checks when prompted.
</details>

<details>
<summary><strong>[03] Does it submit answers instantly?</strong></summary>
<br />
No — it includes configurable delays and natural input timing instead of instant-submitting.
</details>

<details>
<summary><strong>[04] How do updates work after installing?</strong></summary>
<br />
After the initial <code>.zip</code> install, Turbo Sparx automatically checks for new GitHub releases inside the app.
</details>

---

## Repository Contents

```text
home/
├── index.html   # Turbo Sparx landing page, countdown, interactive FAQ tabs & ASCII wave field
├── icon.svg     # Vector icon & browser favicon
└── README.md    # Documentation
