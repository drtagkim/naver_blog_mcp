import os
import asyncio
from camoufox.async_api import AsyncCamoufox

class BrowserManager:
    def __init__(self, session_path="session_state.json"):
        self.session_path = session_path
        self.browser_ctx = None
        self.browser = None
        self.context = None

    async def launch_stealth_browser(self):
        """
        Launches Camoufox (anti-detect browser) using the saved session state.
        Ensures undetected automation for Naver Blog.
        """
        if not os.path.exists(self.session_path):
            raise Exception(f"Session state file '{self.session_path}' not found. Please run capture_login.py first.")

        # Launch Camoufox in visible mode — headless mode causes Naver's React 
        # anti-bot layer to reject simulated mouse events (isTrusted check)
        self.browser_ctx = AsyncCamoufox(headless=False)
        self.browser = await self.browser_ctx.__aenter__()
        
        # Load the authenticated context
        self.context = await self.browser.new_context(storage_state=self.session_path)
        self.page = await self.context.new_page()
        
        return self.page

    async def close(self):
        if self.context:
            await self.context.close()
        if self.browser_ctx:
            await self.browser_ctx.__aexit__(None, None, None)
