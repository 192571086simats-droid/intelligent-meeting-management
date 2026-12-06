import os
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

@pytest.mark.selenium
def test_login_page_opens():
    if os.getenv("RUN_SELENIUM") != "1":
        pytest.skip("Set RUN_SELENIUM=1 to run browser tests.")
    driver=webdriver.Chrome()
    try:
        driver.get(os.getenv("APP_URL","http://127.0.0.1:5000/login"))
        email=WebDriverWait(driver,10).until(
            EC.visibility_of_element_located((By.ID,"email"))
        )
        assert email.is_displayed()
    finally:
        driver.quit()
