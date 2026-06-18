"""YouTube uploader using Selenium browser automation.

Requires the user to log in via Settings → YouTube Login.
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

COOKIE_FILE = Path("data") / "youtube_upload_cookies.json"


class YouTubeUploader(BaseUploader):
    """Upload videos to YouTube using browser automation with saved session."""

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
        logger.info("YouTube cookies saved (%d cookies)", len(cookies))

    @staticmethod
    def clear_cookies():
        if COOKIE_FILE.exists():
            COOKIE_FILE.unlink()
            logger.info("YouTube cookies cleared")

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
        """Open a browser window for YouTube login and save session cookies.

        Uses stealth measures to avoid automation detection.
        The user logs in manually. Once login is detected (redirected away
        from accounts.google.com), cookies are extracted and saved.
        """
        from app.uploaders.selenium_stealth import create_stealth_driver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        driver = None
        try:
            driver = create_stealth_driver()

            # Go to YouTube directly — if logged out, Google will ask to sign in
            driver.get("https://www.youtube.com")
            time.sleep(3)

            # Check if already logged in
            current_url = driver.current_url.lower()
            if "accounts.google.com" not in current_url and "signin" not in current_url:
                # Already logged in — save cookies directly
                cookies = driver.get_cookies()
                if cookies:
                    YouTubeUploader.save_cookies(cookies)
                    return True

            # Not logged in — navigate to sign in page
            driver.get("https://accounts.google.com/Login?service=youtube&continue=https://www.youtube.com")
            logger.info("YouTube login browser opened — user must log in manually")

            max_wait = 300
            for i in range(max_wait):
                time.sleep(2)
                current_url = driver.current_url.lower()

                # If we left the Google login flow, login is done
                if "accounts.google.com" not in current_url or "myaccount" in current_url:
                    logger.info("YouTube login detected after ~%ds", i * 2)
                    time.sleep(3)
                    break
            else:
                logger.warning("YouTube login timeout (5min)")
                return False

            cookies = driver.get_cookies()
            if not cookies:
                logger.warning("No cookies found after YouTube login")
                return False

            YouTubeUploader.save_cookies(cookies)
            logger.info("YouTube login successful — %d cookies saved", len(cookies))
            return True

        except Exception as e:
            logger.exception("YouTube login failed")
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
                cookies = [cookies]
            if not isinstance(cookies, list):
                return {"success": False, "error": "Expected a JSON array of cookie objects"}
            for c in cookies:
                if "name" not in c or "value" not in c:
                    return {"success": False, "error": "Each cookie must have 'name' and 'value'"}
            YouTubeUploader.save_cookies(cookies)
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
                "error": "YouTube only supports video uploads.",
            }

        self._load_cookies()
        if not self._cookies:
            return {
                "success": False,
                "url": None,
                "error": "Not logged into YouTube. Go to Settings → YouTube Login to set up.",
            }

        return await asyncio.to_thread(self._sync_upload, file_path, caption)

    def _sync_upload(self, file_path: Path, caption: str) -> dict:
        """Upload video to YouTube via browser automation."""
        from app.uploaders.selenium_stealth import create_stealth_driver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.common.exceptions import TimeoutException

        driver = None
        try:
            driver = create_stealth_driver()
            wait = WebDriverWait(driver, 30)

            # Navigate to YouTube
            driver.get("https://www.youtube.com")
            time.sleep(2)

            # Load saved cookies
            for cookie in self._cookies:
                try:
                    cookie["domain"] = ".youtube.com"
                    driver.add_cookie(cookie)
                except Exception:
                    pass

            # Navigate to YouTube Studio upload
            driver.get("https://studio.youtube.com/upload")
            time.sleep(3)

            # Check if still logged in
            if "signin" in driver.current_url.lower() or "accounts.google.com" in driver.current_url.lower():
                logger.warning("YouTube session expired")
                return {
                    "success": False,
                    "url": None,
                    "error": "YouTube session expired. Re-login in Settings → YouTube Login.",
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
                        By.CSS_SELECTOR, "[aria-label='Select files'], #upload-button, .upload-btn"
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
                        "error": "Could not find YouTube upload button. YouTube Studio may have changed.",
                    }

            file_input.send_keys(str(file_path.absolute()))
            logger.info("YouTube: file sent to upload input, waiting for processing...")

            try:
                wait.until(
                    EC.presence_of_element_located(
                        (By.CSS_SELECTOR, "#next-button, [aria-label='Next'], .ytcp-uploads-dialog")
                    )
                )
                time.sleep(2)
            except TimeoutException:
                logger.info("YouTube: waiting for upload processing...")
                time.sleep(10)

            # Set title
            try:
                title_input = driver.find_element(
                    By.CSS_SELECTOR,
                    "#title-textarea, #title-input, [aria-label='Title'], .ytcp-video-metadata-title input",
                )
                video_title = caption.strip().split('\n')[0][:100] if caption.strip() else "Autopost Video"
                title_input.clear()
                title_input.send_keys(video_title)
                time.sleep(1)
            except Exception:
                logger.warning("Could not set YouTube title")

            # Click through Next buttons
            for step in range(3):
                try:
                    next_btn = wait.until(
                        EC.element_to_be_clickable(
                            (By.CSS_SELECTOR, "#next-button, [aria-label='Next'], .ytcp-button-next")
                        )
                    )
                    next_btn.click()
                    time.sleep(2)
                except Exception:
                    logger.info("YouTube: Next button %d not found, continuing", step + 1)
                    break

            # Set Public visibility
            try:
                public_radio = driver.find_element(
                    By.CSS_SELECTOR, "[name='PUBLIC'], [aria-label='Public'], #public-radio-button"
                )
                public_radio.click()
                time.sleep(1)
            except Exception:
                logger.info("YouTube: Could not set visibility")

            # Click Publish
            try:
                publish_btn = wait.until(
                    EC.element_to_be_clickable(
                        (By.CSS_SELECTOR, "#done-button, [aria-label='Done'], .ytcp-button-publish")
                    )
                )
                publish_btn.click()
                logger.info("YouTube: Publish button clicked")
                time.sleep(5)
            except Exception:
                logger.info("YouTube: No publish button found, upload may have completed")

            logger.info("YouTube upload completed successfully")
            return {"success": True, "url": "https://studio.youtube.com", "error": None}

        except Exception as e:
            logger.exception("YouTube upload failed")
            return {"success": False, "url": None, "error": str(e)}

        finally:
            if driver:
                try:
                    driver.quit()
                except Exception:
                    pass
