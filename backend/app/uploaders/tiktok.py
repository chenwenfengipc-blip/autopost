"""TikTok uploader using Selenium browser automation.

Requires the user to log in via Settings → TikTok Login.
A browser window opens for login, then cookies are saved for subsequent uploads.
Edge WebDriver is auto-managed (no manual download needed).
Alternative: paste cookies manually from your regular browser.
"""

import asyncio
import json
import logging
import time
from pathlib import Path

from app.uploaders.base import BaseUploader

logger = logging.getLogger(__name__)

COOKIE_FILE = Path("data") / "tiktok_upload_cookies.json"


class TikTokUploader(BaseUploader):
    """Upload videos to TikTok using browser automation with saved session."""

    def __init__(self):
        self._cookies = None
        self._load_cookies()

    def _load_cookies(self):
        if COOKIE_FILE.exists():
            try:
                self._cookies = json.loads(COOKIE_FILE.read_text())
            except Exception:
                self._cookies = None

    @staticmethod
    def save_cookies(cookies: list[dict]):
        COOKIE_FILE.write_text(json.dumps(cookies, indent=2))
        logger.info("TikTok cookies saved (%d cookies)", len(cookies))

    @staticmethod
    def clear_cookies():
        if COOKIE_FILE.exists():
            COOKIE_FILE.unlink()
            logger.info("TikTok cookies cleared")

    @staticmethod
    def get_status() -> dict:
        if COOKIE_FILE.exists():
            try:
                cookies = json.loads(COOKIE_FILE.read_text())
                return {"logged_in": True, "cookie_count": len(cookies)}
            except Exception:
                pass
        return {"logged_in": False, "cookie_count": 0}

    @staticmethod
    def login_via_browser() -> bool:
        """Open a browser window for TikTok login and save session cookies.

        Uses stealth measures to avoid automation detection.
        """
        from app.uploaders.selenium_stealth import create_stealth_driver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        driver = None
        try:
            driver = create_stealth_driver()
            wait = WebDriverWait(driver, 10)

            # Go to TikTok login page
            driver.get("https://www.tiktok.com/login")
            logger.info("TikTok login browser opened — user must log in manually")

            # Wait for user to log in by polling for URL change
            max_wait = 300
            for i in range(max_wait):
                time.sleep(2)
                current_url = driver.current_url.lower()

                if "login" not in current_url and "tiktok.com" in current_url:
                    logger.info("TikTok login detected after ~%ds", i * 2)
                    time.sleep(3)
                    break
            else:
                logger.warning("TikTok login timeout (5min)")
                return False

            cookies = driver.get_cookies()
            if not cookies:
                logger.warning("No cookies found after TikTok login")
                return False

            TikTokUploader.save_cookies(cookies)
            logger.info("TikTok login successful — %d cookies saved", len(cookies))
            return True

        except Exception as e:
            logger.exception("TikTok login failed")
            return False

        finally:
            if driver:
                try:
                    driver.quit()
                except Exception:
                    pass

    @staticmethod
    def import_cookies(cookies_json: str) -> dict:
        """Import cookies from a JSON string (e.g. exported from browser)."""
        try:
            cookies = json.loads(cookies_json)
            if isinstance(cookies, dict):
                # Single cookie object — wrap in list
                cookies = [cookies]
            if not isinstance(cookies, list):
                return {"success": False, "error": "Expected a JSON array of cookie objects"}
            # Basic validation
            for c in cookies:
                if "name" not in c or "value" not in c:
                    return {"success": False, "error": "Each cookie must have 'name' and 'value'"}
            TikTokUploader.save_cookies(cookies)
            return {"success": True, "count": len(cookies)}
        except json.JSONDecodeError as e:
            return {"success": False, "error": f"Invalid JSON: {e}"}

    async def upload_media(
        self, file_path: Path, caption: str = "", media_type: str = "image"
    ) -> dict:
        if media_type != "video":
            return {
                "success": False,
                "url": None,
                "error": "TikTok only supports video uploads.",
            }

        self._load_cookies()
        if not self._cookies:
            return {
                "success": False,
                "url": None,
                "error": (
                    "Not logged into TikTok. Go to Settings → TikTok Login "
                    "to log in (a browser window will open)."
                ),
            }

        return await asyncio.to_thread(
            self._sync_upload, file_path, caption
        )

    def _sync_upload(self, file_path: Path, caption: str) -> dict:
        """Upload video to TikTok via browser automation."""
        from app.uploaders.selenium_stealth import create_stealth_driver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.common.exceptions import TimeoutException

        driver = None
        try:
            driver = create_stealth_driver()
            wait = WebDriverWait(driver, 30)

            # Navigate to TikTok first (to set domain)
            driver.get("https://www.tiktok.com")
            time.sleep(2)

            # Load saved cookies
            for cookie in self._cookies:
                try:
                    cookie["domain"] = ".tiktok.com"
                    driver.add_cookie(cookie)
                except Exception:
                    pass

            # Navigate to upload page
            driver.get("https://www.tiktok.com/upload/")
            time.sleep(3)

            # Check if still logged in
            if "login" in driver.current_url.lower():
                logger.warning("TikTok session expired")
                return {
                    "success": False,
                    "url": None,
                    "error": "TikTok session expired. Re-login in Settings → TikTok Login.",
                }

            # Upload file
            file_input = None
            try:
                file_input = wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "input[type=file]"))
                )
            except TimeoutException:
                pass

            if not file_input:
                try:
                    upload_btn = driver.find_element(
                        By.CSS_SELECTOR, "[data-upload-btn], .upload-btn, .btn-upload"
                    )
                    upload_btn.click()
                    time.sleep(2)
                    file_input = wait.until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "input[type=file]"))
                    )
                except Exception:
                    return {
                        "success": False,
                        "url": None,
                        "error": "Could not find TikTok upload button. TikTok may have changed their UI.",
                    }

            file_input.send_keys(str(file_path.absolute()))
            logger.info("TikTok: file sent to upload input, waiting for processing...")
            time.sleep(5)

            try:
                wait.until(
                    EC.presence_of_element_located(
                        (By.CSS_SELECTOR, "[data-status='upload_success'], .upload-success, .status-success")
                    )
                )
            except TimeoutException:
                logger.info("TikTok: waiting for video processing...")
                time.sleep(10)

            # Enter caption
            caption_input = None
            try:
                caption_input = wait.until(
                    EC.presence_of_element_located(
                        (By.CSS_SELECTOR, "textarea, [contenteditable='true']")
                    )
                )
            except TimeoutException:
                pass

            if caption_input:
                caption_input.clear()
                caption_input.send_keys(caption[:300])
                time.sleep(1)

            # Click Post
            try:
                post_btn = driver.find_element(
                    By.CSS_SELECTOR,
                    "button[type='submit'], .btn-post, .upload-btn-submit, [data-testid='post']",
                )
                post_btn.click()
                logger.info("TikTok: Post button clicked")
                time.sleep(5)
            except Exception:
                return {
                    "success": False,
                    "url": None,
                    "error": "Uploaded file but could not find Post button.",
                }

            logger.info("TikTok upload completed successfully")
            return {"success": True, "url": "https://www.tiktok.com/upload/", "error": None}

        except Exception as e:
            logger.exception("TikTok upload failed")
            return {"success": False, "url": None, "error": str(e)}

        finally:
            if driver:
                try:
                    driver.quit()
                except Exception:
                    pass
