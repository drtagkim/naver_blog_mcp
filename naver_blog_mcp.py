import asyncio
import json
from mcp.server.fastmcp import FastMCP
from browser_manager import BrowserManager
import editor_automation

# Initialize FastMCP Server
mcp = FastMCP("NaverBlogMCP")
manager = BrowserManager()
editor_page = None

@mcp.tool()
async def open_editor(blog_id: str = "snumuse") -> str:
    """
    Step 1: Opens the Naver Blog SmartEditor using the stealth session.
    Must be called before any other editor actions.
    """
    global editor_page
    try:
        page = await manager.launch_stealth_browser()
        
        editor_url = f"https://blog.naver.com/{blog_id}/postwrite"
        await page.goto(editor_url)
        
        editor_page = page
        await editor_page.wait_for_load_state("networkidle")
        await asyncio.sleep(5) # Wait for React to hydrate
        
        if "nidlogin" in editor_page.url:
             return "Error: Session is invalid. Redirected to login page. Please re-run capture_login.py"
             
        return f"Editor successfully opened for {blog_id}."
    except Exception as e:
        return f"Failed to open editor: {str(e)}"

@mcp.tool()
async def type_title(title: str) -> str:
    """
    Step 2: Enters the given title into the SmartEditor safely.
    Requires open_editor() to have been called first.
    """
    global editor_page
    if not editor_page:
        return "Error: Editor is not open. Call open_editor() first."
    try:
        await editor_automation.type_title(editor_page, title)
        return "Title successfully typed."
    except Exception as e:
         return f"Failed to type title: {str(e)}"

@mcp.tool()
async def insert_quote(quote: str, source: str = "") -> str:
    """
    Step 3 (Optional): Inserts a styled Quote (인용구) block into the body.
    Requires open_editor() to have been called first.
    """
    global editor_page
    if not editor_page:
        return "Error: Editor is not open. Call open_editor() first."
    try:
        await editor_automation.insert_quote_block(editor_page, quote, source)
        return "Quote block successfully inserted."
    except Exception as e:
         return f"Failed to insert quote: {str(e)}"

@mcp.tool()
async def paste_body(content: str) -> str:
    """
    Step 4: Pastes the main body content safely (bypassing Ctrl+A bugs).
    Requires open_editor() to have been called first.
    """
    global editor_page
    if not editor_page:
        return "Error: Editor is not open. Call open_editor() first."
    try:
        await editor_automation.paste_body(editor_page, content)
        return "Body content successfully pasted."
    except Exception as e:
         return f"Failed to paste body: {str(e)}"

@mcp.tool()
async def publish_post() -> str:
    """
    Step 5: Finalizes and publishes the post, then closes the browser.
    Requires open_editor() to have been called first.
    """
    global editor_page
    if not editor_page:
        return "Error: Editor is not open. Call open_editor() first."
    try:
        await editor_automation.publish_post(editor_page)
        post_url = editor_page.url
        with open("posted_articles.txt", "a", encoding="utf-8") as f:
            f.write(f"URL: {post_url}\\n")
        return f"Post successfully published! URL: {post_url}"
    except Exception as e:
         return f"Failed to publish: {str(e)}"
    finally:
         await manager.close()
         editor_page = None

@mcp.tool()
async def naver_blog_post_all_in_one(title: str, content: str, quote: str = "", quote_source: str = "", blog_id: str = "snumuse") -> str:
    """
    Convenience Step: Performs all steps (open, title, quote, body, publish) in one go.
    """
    res1 = await open_editor(blog_id)
    if "Error" in res1 or "Failed" in res1: return res1
    
    res2 = await type_title(title)
    if "Error" in res2 or "Failed" in res2: return res2
    
    # Merge quote into content so it's processed sequentially by paste_body
    # without being erased by Ctrl+A in paste_body.
    if quote:
        quote_tag = f"[QUOTE]{quote}[/QUOTE]\n"
        if quote_source:
             quote_tag += f"{quote_source}\n"
        content = quote_tag + "\n" + content
        
    res4 = await paste_body(content)
    if "Error" in res4 or "Failed" in res4: return res4
    
    res5 = await publish_post()
    return res5


if __name__ == "__main__":
    mcp.run()
