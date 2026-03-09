import asyncio
import os
import subprocess
from playwright.async_api import Page, ElementHandle

async def dismiss_popups(page: Page):
    """
    Multi-Popup Dismissal Policy:
    Check for and click dismissal buttons ('확인', '닫기') in a loop without breaking early.
    """
    popup_selectors = [
        "button:has-text('확인')", 
        "button:has-text('닫기')", 
        ".se-popup-button-confirm"
    ]
    for selector in popup_selectors:
        if await page.locator(selector).count() > 0:
            try:
                await page.locator(selector).first.click(timeout=2000)
                await asyncio.sleep(0.5)
            except Exception:
                pass


async def inject_korean_text_windows(text: str) -> None:
    """
    Windows Encoding & Clipboard Fix:
    Writes text to a temporary UTF-8 file and uses PowerShell to set the clipboard.
    This ensures 100% fidelity for Korean text when using the "Paste" strategy.
    """
    temp_file = "temp_clipboard.txt"
    with open(temp_file, "w", encoding="utf-8") as f:
        f.write(text)
    
    # Use PowerShell to read the UTF-8 file and set it to clipboard
    ps_command = f"Get-Content -Path '{temp_file}' -Raw -Encoding UTF8 | Set-Clipboard"
    subprocess.run(["powershell", "-Command", ps_command], capture_output=True)
    
    # Cleanup temp file
    if os.path.exists(temp_file):
        os.remove(temp_file)


async def type_title(page: Page, title: str):
    """
    The "Missing Title" Bug & Focus Recovery:
    Explicit Element Focus using page.evaluate before keyboard actions.
    """
    # 1. Pre-emptive Popup Dismissal
    await dismiss_popups(page)
    
    # 2. Find Title Element
    title_locator = page.locator(".se-title-text").first
    await title_locator.wait_for(state="visible", timeout=10000)
    
    title_handle = await title_locator.element_handle()
    if title_handle:
        # 3. Explicit Focus
        await page.evaluate("(el) => { if(el) el.focus(); }", title_handle)
        await asyncio.sleep(0.5)
        # Type title character by character to simulate human input
        await title_handle.type(title, delay=100)
    else:
        raise Exception("Title element not found or not interactable.")


async def paste_body(page: Page, content: str):
    """
    Injects body content safely by avoiding global Select All (Ctrl+A).
    """
    await dismiss_popups(page)
    
    # Inject content to clipboard
    await inject_korean_text_windows(content)
    await asyncio.sleep(0.5)
    
    # Click on the first unit/paragraph to focus
    body_locator = page.locator(".se-component-content, .se-text-paragraph, .se-unit").nth(1)
    if await body_locator.count() == 0:
         body_locator = page.locator(".se-component-content").first
    
    await body_locator.click()
    await asyncio.sleep(0.5)
    
    # Paste using keyboard shortcut (Ctrl+V)
    await page.keyboard.press("Control+V")
    await asyncio.sleep(1)


async def publish_post(page: Page):
    """
    Dynamic Publication Logic:
    Uses the stable data attribute [data-testid="seOnePublishBtn"]
    and enforces a non-forced click rule.
    """
    publish_btn_1 = page.locator("button:has-text('발행')").first
    if await publish_btn_1.count() > 0:
        await publish_btn_1.click() # Top right publish button to open modal
        await asyncio.sleep(1.5)
    
    # The actual final publish button in the modal
    final_publish_btn = page.locator('button[data-testid="seOnePublishBtn"]')
    await final_publish_btn.wait_for(state="visible", timeout=10000)
    
    # NEVER use force=True here
    await final_publish_btn.click()
    
    # Verify via URL Transition
    try:
        await page.wait_for_url(lambda url: "postwrite" not in url, timeout=15000)
    except Exception:
        # Fallback check
        await asyncio.sleep(5)
        if "postwrite" in page.url:
             raise Exception("Publication might have failed. URL still contains 'postwrite'.")
             
    print("Post successfully published!")
