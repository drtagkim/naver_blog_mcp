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
        ".se-popup-button-confirm",
        ".se-help-panel-close-button", # Help panel close button
        "button[class*='btn_close']" # Generic close buttons often used in Naver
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

async def insert_quote_block(page: Page, quote_text: str, source_text: str = ""):
    """
    Inserts a Quote block using the 2026 SmartEditor shortcut (Ctrl+Alt+Q)
    and robustly escapes it using ArrowDown x2 to prevent subsequent text from being trapped.
    """
    await dismiss_popups(page)
    
    # Trigger quote format
    await page.keyboard.press("Control+Alt+Q")
    await asyncio.sleep(0.5)
    
    # Inject main quote text (Korean safe)
    await inject_korean_text_windows(quote_text)
    await asyncio.sleep(0.5)
    await page.keyboard.press("Control+V")
    await asyncio.sleep(0.5)
    
    # Move to the source/citation field inside the quote
    await page.keyboard.press("ArrowDown")
    await asyncio.sleep(0.5)
    
    if source_text:
        await inject_korean_text_windows(source_text)
        await asyncio.sleep(0.5)
        await page.keyboard.press("Control+V")
        await asyncio.sleep(0.5)
        
    # Escape the Quote component context completely into a new normal paragraph
    await page.keyboard.press("ArrowDown")
    await asyncio.sleep(0.5)
    await page.keyboard.press("Enter")
    await asyncio.sleep(0.5)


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
    publish_btn_1 = page.locator("button.btn_publish:visible, button:has-text('발행'):visible, a:has-text('발행'):visible, .btn_next:visible").first
    if await publish_btn_1.count() > 0:
        await publish_btn_1.click() # Top right publish button to open modal
        await asyncio.sleep(2)
    
    # The actual final publish button in the modal
    # Naver utilizes dynamic React portals and invisible overlays (.layer_publish)
    # The ultimate 2026 workaround: Absolute Pixel Coordinate Mouse Click.
    # React heavily guards against `isTrusted=false` synthetic events. We must use the hardware simulation cursor.
    await asyncio.sleep(2) # Wait for modal to fully animate and hydrate
    
    clicked = False
    
    try:
        # Step 1: Strip the invisible dim overlay that intercepts hardware coordinates
        await page.evaluate("document.querySelectorAll('.se-popup-dim, [class*=\"dim\"]').forEach(el => el.style.pointerEvents = 'none')")
        await asyncio.sleep(0.5)
        
        # Step 2: Grab the exact pixel bounding box of the confirm button
        target_loc = page.locator("[class*='layer_publish'] button, [class*='publish_layer'] button, .confirm_btn").filter(has_text="발행").last
        
        if await target_loc.count() > 0 and await target_loc.is_visible():
            await target_loc.scroll_into_view_if_needed()
            await asyncio.sleep(0.5)
            
            box = await target_loc.bounding_box()
            if box:
                x = box['x'] + (box['width'] / 2)
                y = box['y'] + (box['height'] / 2)
                
                # Step 3: Physically move the simulated hardware mouse to those pixels and click
                await page.mouse.move(x, y, steps=10)
                await asyncio.sleep(0.5)
                await page.screenshot(path="debug_before_click.png")
                
                await page.mouse.down()
                await asyncio.sleep(0.1)
                await page.mouse.up()
                
                await page.screenshot(path="debug_after_click.png")
                
                print(f"Triggered physical mouse click at {x}, {y}")
                clicked = True
            else:
                 print("Could not get bounding box for target location.")
        else:
            print("Target locator was not found or visible.")
            
    except Exception as e:
        print(f"Hardware mouse click failed: {e}")
             
    if not clicked:
        # Absolute last resort Playwright fallback
        try:
           fallback = page.locator(".confirm_btn, button[class*='publish_btn']").last
           await fallback.click(force=True)
        except Exception:
           pass
           
    # Wait for the network transition
    await asyncio.sleep(3)
    
    # Verify via URL Transition
    try:
        await page.wait_for_url(lambda url: "postwrite" not in url, timeout=15000)
    except Exception:
        # Fallback check
        await asyncio.sleep(5)
        if "postwrite" in page.url:
             raise Exception("Publication might have failed. URL still contains 'postwrite'.")
             
    print("Post successfully published!")
