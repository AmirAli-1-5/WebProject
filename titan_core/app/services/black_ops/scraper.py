import asyncio
import random
from typing import Dict, Any, Optional
from playwright.async_api import async_playwright, Page, BrowserContext
from titan_core.app.core.config import settings
import logging

logger = logging.getLogger(__name__)

class ShadowLogin:
    def __init__(self):
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None

    async def _init_browser(self):
        self.playwright = await async_playwright().start()
        # Launch browser with anti-detection args
        self.browser = await self.playwright.chromium.launch(
            headless=settings.HEADLESS_BROWSER,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-infobars',
                '--window-position=0,0',
                '--ignore-certificate-errors',
                '--ignore-certificate-errors-spki-list',
            ]
        )
        self.context = await self.browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
            viewport={'width': 1920, 'height': 1080}
        )
        self.page = await self.context.new_page()

    async def login_with_creds(self, username: str, password: str) -> bool:
        try:
            if not self.browser:
                await self._init_browser()

            logger.info("Navigating to business.facebook.com")
            await self.page.goto("https://business.facebook.com")

            # Check if we are already logged in or need to log in
            # This is a simplified logic. In reality, we might need to handle cookies.

            # Wait for login fields
            try:
                await self.page.wait_for_selector('input[name="email"]', timeout=5000)
            except:
                logger.info("Login fields not found, might be already logged in or different page structure.")
                return False

            # Human-like typing
            logger.info("Entering credentials...")
            await self._human_type('input[name="email"]', username)
            await asyncio.sleep(random.uniform(0.5, 1.5))

            await self._human_type('input[name="pass"]', password)
            await asyncio.sleep(random.uniform(0.5, 1.5))

            # Click login
            await self.page.click('button[name="login"]')

            # 2FA Handling
            try:
                # Wait to see if 2FA input appears
                await self.page.wait_for_selector('input[id="approvals_code"]', timeout=5000)
                logger.warning("2FA Prompt detected. Pausing for user input (Mock implementation).")
                # In a real system, we would trigger a notification to the user to approve or provide code
                # For this assignment, we assume success after a wait or fail.
                # await self.page.pause() # This would pause execution for debugging
                await asyncio.sleep(5)

            except:
                pass # No 2FA or different selector

            # Verify login success
            try:
                await self.page.wait_for_selector('div[role="navigation"]', timeout=10000)
                logger.info("Login successful.")
                return True
            except:
                logger.error("Login failed or timed out.")
                return False

        except Exception as e:
            logger.error(f"Error during login: {e}")
            return False

    async def scrape_insights(self) -> Dict[str, Any]:
        """
        Parses HTML to extract Reach, Spend, and Revenue.
        """
        try:
            if not self.page:
                raise Exception("Browser not initialized or logged in.")

            # Assume we are on the dashboard page or navigate to it
            # await self.page.goto("https://business.facebook.com/ads/manager/account_overview")
            # await self.page.wait_for_load_state('networkidle')

            # Selectors would depend on the actual DOM structure of FB Ads Manager
            # These are hypothetical selectors based on common structures

            # Extract data
            reach_element = await self.page.query_selector('.reach-value-class') # Placeholder class
            spend_element = await self.page.query_selector('.spend-value-class')
            revenue_element = await self.page.query_selector('.revenue-value-class')

            reach = await reach_element.inner_text() if reach_element else "0"
            spend = await spend_element.inner_text() if spend_element else "0.00"
            revenue = await revenue_element.inner_text() if revenue_element else "0.00"

            # Clean data
            return {
                "reach": self._clean_number(reach),
                "spend": self._clean_currency(spend),
                "revenue": self._clean_currency(revenue)
            }

        except Exception as e:
            logger.error(f"Error scraping insights: {e}")
            raise e

    async def close(self):
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()

    async def _human_type(self, selector: str, text: str):
        await self.page.focus(selector)
        for char in text:
            await self.page.keyboard.type(char, delay=random.uniform(50, 150))

    def _clean_number(self, text: str) -> int:
        try:
            return int(''.join(filter(str.isdigit, text)))
        except:
            return 0

    def _clean_currency(self, text: str) -> float:
        try:
            # Remove currency symbols and commas
            clean = ''.join(c for c in text if c.isdigit() or c == '.')
            return float(clean)
        except:
            return 0.0
