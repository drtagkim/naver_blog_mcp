import asyncio
import os
import subprocess
import re
from playwright.async_api import Page, ElementHandle

async def dismiss_popups(page: Page):
    """
    Multi-Popup Dismissal Policy:
    Check for and click dismissal buttons ('확인', '닫기') in a loop without breaking early.
    """
    # Cancel autosave draft
    try:
        if await page.locator("text='작성 중이던 글이 있습니다'").count() > 0 or await page.locator("text='작성 중인 글이 있습니다'").count() > 0 or await page.locator("text='임시 저장된 글'").count() > 0:
            cancel = page.locator("button:has-text('취소'), a:has-text('취소')").first
            if await cancel.count() > 0:
                await cancel.click(timeout=2000)
                await asyncio.sleep(0.5)
    except Exception:
        pass

    popup_selectors = [
        "button:has-text('확인')", 
        "button:has-text('닫기')", 
        ".se-popup-button-confirm",
        ".se-help-panel-close-button",
        "button[class*='btn_close']"
    ]
    for selector in popup_selectors:
        if await page.locator(selector).count() > 0:
            try:
                await page.locator(selector).first.click(timeout=2000)
                await asyncio.sleep(0.5)
            except Exception:
                pass


async def inject_korean_text_windows(text: str) -> None:
    temp_file = "temp_clipboard.txt"
    with open(temp_file, "w", encoding="utf-8") as f:
        f.write(text)
    
    ps_command = f"Get-Content -Path '{temp_file}' -Raw -Encoding UTF8 | Set-Clipboard"
    subprocess.run(["powershell", "-Command", ps_command], capture_output=True)
    
    if os.path.exists(temp_file):
        os.remove(temp_file)


async def type_title(page: Page, title: str):
    await dismiss_popups(page)
    
    title_locator = page.locator(".se-documentTitle [contenteditable='true'], .se-title-text, .se-ff-nanumgothic.se-fs32").first
    await title_locator.wait_for(state="visible", timeout=10000)
    
    title_handle = await title_locator.element_handle()
    if title_handle:
        await title_handle.click()
        await asyncio.sleep(0.5)
        
        await page.keyboard.press("Control+A")
        await asyncio.sleep(0.1)
        await page.keyboard.press("Backspace")
        await asyncio.sleep(0.5)
        
        await inject_korean_text_windows(title)
        await asyncio.sleep(0.5)
        await page.keyboard.press("Control+V")
        await asyncio.sleep(0.5)
    else:
        raise Exception("Title element not found or not interactable.")

async def insert_quote_block(page: Page, quote_text: str, source_text: str = "", focus_body: bool = True):
    await dismiss_popups(page)
    
    if focus_body:
        # Ensure body loses focus from Title just in case
        body_locator = page.locator(".se-component.se-text .se-text-paragraph").first
        if await body_locator.count() > 0:
            await body_locator.click()
        else:
            await page.locator(".se-component-content").nth(1).click(timeout=2000)
        await asyncio.sleep(0.5)
    
    await page.keyboard.press("Control+Alt+Q")
    await asyncio.sleep(0.5)
    
    await inject_korean_text_windows(quote_text)
    await asyncio.sleep(0.5)
    await page.keyboard.press("Control+V")
    await asyncio.sleep(0.5)
    
    await page.keyboard.press("ArrowDown")
    await asyncio.sleep(0.5)
    
    if source_text:
        await inject_korean_text_windows(source_text)
        await asyncio.sleep(0.5)
        await page.keyboard.press("Control+V")
        await asyncio.sleep(0.5)
        
    await page.keyboard.press("ArrowDown")
    await asyncio.sleep(0.5)
    # Ensure we exit the quote block completely
    await page.keyboard.press("Enter")
    await asyncio.sleep(0.5)


async def paste_body(page: Page, content: str):
    await dismiss_popups(page)
    
    body_locator = page.locator(".se-component.se-text .se-text-paragraph").first
    if await body_locator.count() > 0:
        await body_locator.click()
    else:
        body_locator = page.locator(".se-component-content").nth(1)
        if await body_locator.count() > 0:
            await body_locator.click()
        else:
            await page.keyboard.press("Enter")
            
    await asyncio.sleep(0.5)

    # Clear document completely
    await page.keyboard.press("Control+A")
    await asyncio.sleep(0.2)
    await page.keyboard.press("Control+A")
    await asyncio.sleep(0.2)
    await page.keyboard.press("Backspace")
    await asyncio.sleep(0.5)

    parts = re.split(r'(\[IMAGE\].*?\[/IMAGE\]|\[QUOTE\].*?\[/QUOTE\])', content, flags=re.DOTALL)
    for part in parts:
        if not part.strip():
            continue
            
        if part.startswith("[IMAGE]") and part.endswith("[/IMAGE]"):
            filepath = part[7:-8].strip()
            if os.path.exists(filepath):
                cmd = f"Add-Type -AssemblyName System.Windows.Forms; [System.Windows.Forms.Clipboard]::SetImage([System.Drawing.Image]::FromFile('{filepath}'))"
                subprocess.run(["powershell", "-NoProfile", "-Command", cmd])
                await asyncio.sleep(1)
                await page.keyboard.press("Control+V")
                await asyncio.sleep(3) 
                
                # After image pastes, the image block is active. Press ArrowRight then Enter to start new text block below it.
                await page.keyboard.press("ArrowRight")
                await asyncio.sleep(0.5)
                await page.keyboard.press("Enter")
                await asyncio.sleep(0.5)
                
        elif part.startswith("[QUOTE]") and part.endswith("[/QUOTE]"):
            quote_text = part[7:-8].strip()
            if quote_text:
                await page.keyboard.press("Control+Alt+Q")
                await asyncio.sleep(0.5)
                await inject_korean_text_windows(quote_text)
                await asyncio.sleep(0.5)
                await page.keyboard.press("Control+V")
                await asyncio.sleep(0.5)
                
                # Navigate out of quote block citation field to a new clear paragraph
                await page.keyboard.press("ArrowDown")
                await asyncio.sleep(0.2)
                await page.keyboard.press("ArrowDown")
                await asyncio.sleep(0.2)
                await page.keyboard.press("Enter")
                await asyncio.sleep(0.5)
        else:
            await inject_korean_text_windows(part.strip())
            await asyncio.sleep(0.5)
            await page.keyboard.press("Control+V")
            await asyncio.sleep(1)
            
            # Create a new empty line for the next part
            await page.keyboard.press("Enter")
            await asyncio.sleep(0.5)


async def publish_post(page: Page):
    # 콘텐츠 내용이 길어졌을 때 창 스크롤 위치에 따른 좌표 오차를 방지하기 위해 최상단으로 먼저 이동
    await page.evaluate("window.scrollTo(0, 0)")
    await asyncio.sleep(1)

    publish_btn_1 = page.locator("button.btn_publish:visible, button:has-text('발행'):visible, a:has-text('발행'):visible, .btn_next:visible").first
    if await publish_btn_1.count() > 0:
        await publish_btn_1.click()
        await asyncio.sleep(2)
    
    await asyncio.sleep(2)
    
    clicked = False
    
    try:
        await page.evaluate("document.querySelectorAll('.se-popup-dim, [class*=\"dim\"]').forEach(el => el.style.pointerEvents = 'none')")
        # 여기서도 혹시 발행 레이어가 열린 뒤 스크롤이 틀어졌을 가능성을 차단
        await page.evaluate("window.scrollTo(0, 0)")
        await asyncio.sleep(0.5)
        
        target_loc = page.locator("[class*='layer_publish'] button, [class*='publish_layer'] button, .confirm_btn").filter(has_text="발행").last
        
        if await target_loc.count() > 0 and await target_loc.is_visible():
            box = await target_loc.bounding_box()
            if box:
                x = box['x'] + (box['width'] / 2)
                y = box['y'] + (box['height'] / 2)
                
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
        try:
           fallback = page.locator(".confirm_btn, button[class*='publish_btn']").last
           await fallback.click(force=True)
        except Exception:
           pass
           
    await asyncio.sleep(3)
    
    try:
        await page.wait_for_url(lambda url: "postwrite" not in url, timeout=15000)
    except Exception:
        await asyncio.sleep(5)
        if "postwrite" in page.url:
             raise Exception("Publication might have failed. URL still contains 'postwrite'.")
             
    print("Post successfully published!")
