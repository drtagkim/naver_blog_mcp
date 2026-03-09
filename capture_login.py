import asyncio
from camoufox.async_api import AsyncCamoufox

async def main():
    print("==================================================")
    print("🦊 Camoufox 브라우저를 엽니다.")
    print("네이버 창이 뜨면 교수님께서 직접 로그인해 주십시오.")
    print("로그인이 성공하여 네이버 메인 화면(www.naver.com)으로 넘어가면,")
    print("자동으로 로그인 세션을 탈취(?)하여 저장하고 창을 닫습니다. (최대 5분 대기)")
    print("==================================================")

    async with AsyncCamoufox(headless=False) as browser:
        page = await browser.new_page()
        await page.goto("https://nid.naver.com/nidlogin.login")
        
        # 5분 동안 URL 변경 대기
        for _ in range(300):
            await asyncio.sleep(1)
            # 네이버 메인홈으로 이동했는지 확인 (로그인 성공 시)
            if page.url == "https://www.naver.com/" or ("naver.com" in page.url and "nid.naver.com" not in page.url and "nidlogin" not in page.url):
                print("✅ 로그인 성공 감지! 세션 데이터를 추출 중입니다...")
                await asyncio.sleep(3) # 쿠키/스토리지 저장을 위해 잠시 대기
                await browser.contexts[0].storage_state(path="session_state.json")
                print("🎉 세션이 session_state.json에 완벽히 저장되었습니다! 이제 자동화가 가능합니다.")
                return
                
        print("❌ 5분 내에 로그인이 완료되지 않았습니다. 프로그램을 종료합니다.")

if __name__ == "__main__":
    asyncio.run(main())
