# Replace your existing scrape_fantasypros function with this:

import requests
from bs4 import BeautifulSoup
import csv

def scrape_fantasypros(url, csv_out="fantasypros_teamnames.csv"):
    """
    Updated function that tries Selenium first, falls back to requests
    """
    
    # Try Selenium first
    try:
        from selenium import webdriver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.chrome.options import Options
        import time
        
        print("Using Selenium to scrape JavaScript-rendered content...")
        
        # Set up Chrome options
        chrome_options = Options()
        chrome_options.add_argument("--headless")  # Run in background
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        
        # Try different ways to initialize Chrome driver
        try:
            # Method 1: Simple initialization (works if chromedriver is in PATH)
            driver = webdriver.Chrome(options=chrome_options)
        except:
            try:
                # Method 2: Using webdriver-manager
                from webdriver_manager.chrome import ChromeDriverManager
                driver = webdriver.Chrome(service=webdriver.chrome.service.Service(ChromeDriverManager().install()), options=chrome_options)
            except:
                # Method 3: Using Service class
                from selenium.webdriver.chrome.service import Service
                driver = webdriver.Chrome(service=Service(), options=chrome_options)
        driver.get(url)
        
        # Wait for the Vue.js app to load the team cards
        wait = WebDriverWait(driver, 15)
        wait.until(EC.presence_of_element_located((By.CLASS_NAME, "team-name-card")))
        
        # Give a bit more time for all content to load
        time.sleep(3)
        
        # Now scrape the rendered content
        soup = BeautifulSoup(driver.page_source, "html.parser")
        driver.quit()
        
        print("✅ Selenium successfully loaded the page!")
        
    except ImportError:
        print("❌ Selenium not installed. Install with: pip install selenium")
        print("Falling back to requests (will likely return empty results)...")
        
        # Fallback to original requests method
        response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if response.status_code != 200:
            print(f"Request failed with status {response.status_code}")
            return []
        soup = BeautifulSoup(response.text, "html.parser")
        
    except Exception as e:
        print(f"❌ Selenium failed with error: {e}")
        print("Falling back to requests...")
        
        response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if response.status_code != 200:
            print(f"Request failed with status {response.status_code}")
            return []
        soup = BeautifulSoup(response.text, "html.parser")

    # Extract data using your original logic
    dataset = []
    for card in soup.select("div.team-name-card"):
        # Get the fantasy team name
        team_name = card.select_one("h3.team-name-card__team-name")
        team_name = team_name.get_text(strip=True) if team_name else None

        # Get all players linked to that team name
        players = [a.get_text(strip=True) for a in card.select("p.team-name-card__player-names a")]

        if team_name:
            dataset.append({"players": players, "team_name": team_name})

    print(f"Found {len(dataset)} team names")
    
    # Save to CSV
    with open(csv_out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["players", "team_name"])
        writer.writeheader()
        writer.writerows(dataset)

    return dataset

# Your existing code can stay the same:
url = "https://www.fantasypros.com/nfl/myplaybook/team-names"
data = scrape_fantasypros(url)
print("Sample scraped names:")
for d in data[:5]:
    print(d)