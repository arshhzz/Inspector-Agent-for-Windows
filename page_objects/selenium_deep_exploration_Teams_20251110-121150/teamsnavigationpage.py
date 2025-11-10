"""\nGenerated Page Object Model for Teams - navigation\nFramework: selenium\nGenerated at: 2025-11-10T12:12:59.830913\n"""\n\nfrom selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.common.exceptions import TimeoutException, NoSuchElementException
\n\nclass TeamsNavigationPage:
    """Page Object Model for Teams - navigation section"""
    
    def __init__(self, driver: webdriver.WebDriver, timeout: int = 10):
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)
        self.timeout = timeout
\n\n    # Element Locators\n    @property
    def back(self):
        """Locator for Back"""
        return (By.XPATH, "//*[@AutomationId="menur63" and @Name="Back"]")
\n    @property
    def more_options(self):
        """Locator for More options"""
        return (By.XPATH, "//*[@AutomationId="menur1aq" and @Name="More options"]")
\n\n    # Action Methods\n    def click_back(self):
        """Actions for back: Back"""
        element = self.wait.until(EC.element_to_be_clickable(self.back))
        element.click()
        return element
\n    def verify_enabled_back(self):
        """Actions for back: Back"""
        element = self.wait.until(EC.element_to_be_clickable(self.back))
        return element.is_enabled()
        return element
\n    def verify_text_back(self, expected_text: str):
        """Actions for back: Back"""
        element = self.wait.until(EC.element_to_be_clickable(self.back))
        return element.text == expected_text
        return element
\n    def click_more_options(self):
        """Actions for more_options: More options"""
        element = self.wait.until(EC.element_to_be_clickable(self.more_options))
        element.click()
        return element
\n    def verify_enabled_more_options(self):
        """Actions for more_options: More options"""
        element = self.wait.until(EC.element_to_be_clickable(self.more_options))
        return element.is_enabled()
        return element
\n    def verify_text_more_options(self, expected_text: str):
        """Actions for more_options: More options"""
        element = self.wait.until(EC.element_to_be_clickable(self.more_options))
        return element.text == expected_text
        return element
\n\n    # Verification Methods\n    def verify_back_visible(self):
        """Verify Back is visible"""
        try:
            element = self.wait.until(EC.visibility_of_element_located(self.back))
            return True
        except TimeoutException:
            return False
\n    def verify_more_options_visible(self):
        """Verify More options is visible"""
        try:
            element = self.wait.until(EC.visibility_of_element_located(self.more_options))
            return True
        except TimeoutException:
            return False
