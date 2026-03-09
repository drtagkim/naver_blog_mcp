import asyncio
import json
from mcp.server.fastmcp import FastMCP
from browser_manager import BrowserManager
import editor_automation

# Initialize FastMCP Server
mcp = FastMCP("NaverBlogMCP")

@mcp.tool()
async def naver_blog_post(title: str, content: str) -> str:
    """
    Automates posting to a Naver Blog using a stealth browser (Camoufox).
    This tool safely bypasses AI/Bot detection and SmartEditor 2026 bugs.
    
    Args:
        title (str): The title of the blog post.
        content (str): The HTML or plain text content of the blog post body.
    """
    manager = BrowserManager()
    
    try:
        page = await manager.launch_stealth_browser()
        
        # Determine the user's blog URL dynamically
        await page.goto("https://section.blog.naver.com/BlogHome.naver")
        await asyncio.sleep(2)
        
        # Naver Blog usually has a "Write" (글쓰기) button that directs to the editor
        write_btn = page.locator("a.btn_write")
        if await write_btn.count() == 0:
             return "Error: Could not find the 'Write' button. Session might be invalid or UI changed."
        
        # Click to open the editor. It often opens in a new tab.
        async with page.context.expect_page() as new_page_info:
            await write_btn.click()
        
        editor_page = await new_page_info.value
        await editor_page.wait_for_load_state("networkidle")
        await asyncio.sleep(3) # Wait for React components to fully hydrate
        
        # 1. Type Title safely
        await editor_automation.type_title(editor_page, title)
        
        # 2. Paste Body safely
        await editor_automation.paste_body(editor_page, content)
        
        # 3. Publish
        await editor_automation.publish_post(editor_page)
        
        # Log success
        post_url = editor_page.url
        with open("posted_articles.txt", "a", encoding="utf-8") as f:
            f.write(f"Title: {title} | URL: {post_url}\n")
            
        return f"Successfully posted '{title}' to Naver Blog! URL: {post_url}"

    except Exception as e:
        return f"Failed to post to Naver Blog: {str(e)}"
    
    finally:
        await manager.close()


if __name__ == "__main__":
    # Run the MCP server via standard input/output
    mcp.run()
