# 0.0.2 Naver Blog MCP Init

This repository is initialized for creating a Model Context Protocol (MCP) server that controls Naver Blog using **Camoufox** (a stealth anti-detect browser) to effectively avoid AI/bot detection.

## Version
- 0.0.2

## Features Built
- [x] Stealth browser integration using **Camoufox** (anti-detect Firefox)
- [x] Secure manual login session capture (No hardcoded credentials)
- [x] Direct clipboard injection for Korean text and SmartEditor 2026 workarounds
- [x] Ready to be used as an MCP Server (`FastMCP`)
- **[v0.0.2 Update]** Robust content layout management (Inline `[QUOTE]` insertion via `paste_body` sequential typing)
- **[v0.0.2 Update]** SmartEditor scrolling fixes (`window.scrollTo(0, 0)`) to ensure exact coordinate-based publish button clicks for long manuscripts

## Security & Privacy (Important!)
**Your Naver ID and Password are NEVER stored in this repository.**
This MCP server uses a one-time manual login script (`capture_login.py`). It opens a browser where you manually log in to Naver. Once logged in, it extracts the session (cookies/storage) into a local file named `session_state.json`. 

- `session_state.json` is strictly added to `.gitignore` and **will never be uploaded to GitHub**.
- Anyone cloning this repository must run `capture_login.py` themselves to authenticate with their own Naver accounts securely.

## Installation for Antigravity (and other users)

If you are using the **Antigravity AI Agent** (or any standard MCP client), you can simply use the built-in `std` (standard I/O) server connection mode. Follow these steps to ensure all browsers and dependencies are correctly initialized:

1. **Clone the repository:**
   ```bash
   git clone https://github.com/drtagkim/naver_blog_mcp
   cd naver_blog_mcp
   ```
2. **Create and activate a Virtual Environment:**
   * **Windows:** `python -m venv venv` then `.\venv\Scripts\activate`
   * **Mac/Linux:** `python3 -m venv venv` then `source venv/bin/activate`
3. **Install Dependencies:**
   ```bash
   pip install mcp playwright camoufox[geoip] python-dotenv
   playwright install firefox
   ```

## How to Set Up Authentication (First Time Only)

Before attaching this tool to Antigravity, you must create your local session state.
1. Run the session capture script from your terminal (make sure the `venv` is active):
   ```bash
   python capture_login.py
   ```
2. A stealth browser will open. **Log in to your Naver account manually**.
3. Once the main Naver page loads, the script will automatically save your session to `session_state.json` and close the browser.

## Configuring the MCP Server in Antigravity

Add the following configuration to your MCP settings file (e.g., in VS Code extensions or Cursor):

```json
{
  "mcpServers": {
    "NaverBlog": {
      "command": "python",
      "args": ["naver_blog_mcp.py"],
      "cwd": "C:\\path\\to\\your\\naver_blog_mcp\\",
      "env": {
        "PYTHONPATH": "C:\\path\\to\\your\\naver_blog_mcp\\venv\\Lib\\site-packages"
      }
    }
  }
}
```
*Note: Make sure to point the `command` to the `python` executable inside the created virtual environment (`venv/Scripts/python.exe` on Windows) to automatically pick up the installed dependencies, or ensure the environment runs in the correct `cwd`.*
