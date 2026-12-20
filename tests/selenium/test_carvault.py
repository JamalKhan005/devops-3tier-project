"""Selenium tests (2): login and add-car flows. Uses a remote Chrome if SELENIUM_URL is set."""
import os, time
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE = os.environ.get("BASE_URL", "http://localhost:8081")
USER = os.environ.get("APP_USER", "admin")
PASSWORD = os.environ["APP_PASSWORD"]


@pytest.fixture
def driver():
    opts = webdriver.ChromeOptions()
    for a in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--window-size=1280,900"):
        opts.add_argument(a)
    url = os.environ.get("SELENIUM_URL")
    d = webdriver.Remote(command_executor=url, options=opts) if url else webdriver.Chrome(options=opts)
    yield d
    d.quit()


def login(d):
    d.get(BASE)
    d.find_element(By.ID, "username").send_keys(USER)
    d.find_element(By.ID, "password").send_keys(PASSWORD)
    d.find_element(By.ID, "login-btn").click()
    WebDriverWait(d, 10).until(EC.visibility_of_element_located((By.ID, "app-view")))


def test_login(driver):
    login(driver)
    assert USER in driver.find_element(By.ID, "whoami").text


def test_add_item(driver):
    login(driver)
    name = f"Selenium-{int(time.time())}"
    driver.find_element(By.ID, "item-name").send_keys(name)
    driver.find_element(By.ID, "item-brand").send_keys("Audi")
    driver.find_element(By.ID, "item-price").send_keys("61000")
    driver.find_element(By.ID, "add-btn").click()
    WebDriverWait(driver, 10).until(EC.text_to_be_present_in_element((By.ID, "item-list"), name))
