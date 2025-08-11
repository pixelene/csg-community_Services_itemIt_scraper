from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import time

# Your credentials
email = "phil.morgan@csltd.org.uk"
password = "Agria9600SwoziAsset1!"

# Start browser
options = Options()
# options.add_argument("--headless=new")  # Headless mode
options.add_argument("--start-maximized")
options.add_argument("window-size=1920,1080")
options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                     "AppleWebKit/537.36 (KHTML, like Gecko) "
                     "Chrome/115.0.0.0 Safari/537.36")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

try:
    # Step 1: Go to login page
    driver.get("https://web.itemit.com/login")
    #print("Opened login page.")

    # driver.save_screenshot("login_page.png")

    # Step 2: Enter email
    WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.ID, "login-email")))
    email_input = driver.find_element(By.ID, "login-email")
    email_input.send_keys(email)
    print("✅ Email entered.")

    # Click Login / Next button
    submit_button = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, "//button[normalize-space(text())='Log in']"))
    )
    submit_button.click()
    print("✅ Email submitted.")

    # Step 3: Wait for password field
    WebDriverWait(driver, 20).until(EC.presence_of_element_located((By.NAME, "password")))
    password_input = driver.find_element(By.NAME, "password")
    password_input.send_keys(password)
    print("✅ Password entered.")

    # Submit password
    login_button = driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
    login_button.click()
    print("✅ Password submitted.")

    # Step 4: Wait for dashboard to appear
    try:
        # Confirm successful login by waiting for the dashboard header
        dashboard_header = WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.TAG_NAME, "header"))
        )
        print("✅ Login successful.")
    except TimeoutException:
        print("❌ Timeout occurred: Dashboard did not load.")

    # [OPTIONAL DEBUG]
    # Save screenshot and HTML
    driver.save_screenshot("post_login.png")
    # with open("post_login.html", "w", encoding="utf-8") as f:
    #     f.write(driver.page_source)

    # From here, you can now loop over your item pages:
    # page_url = "https://web.itemit.com/items/xxxxx"
    # driver.get(page_url)
    # and so on...

except TimeoutException as e:
    print("❌ Timeout occurred:", e)
    driver.save_screenshot("timeout_error.png")
    with open("error_page.html", "w", encoding="utf-8") as f:
        f.write(driver.page_source)
except Exception as e:
    print("❌ General error:", e)
finally:
    #pass  # Do nothing
    driver.quit()
    print("Browser closed.")
