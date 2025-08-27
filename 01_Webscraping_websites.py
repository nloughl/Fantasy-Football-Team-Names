import requests
from bs4 import BeautifulSoup
import csv
import time

def scrape_fantasypros_with_scroll(url, csv_out="fantasypros_teamnames_full.csv", max_scrolls=50):
    """
    Scrape with infinite scroll support to get all team names
    """
    
    try:
        from selenium import webdriver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.chrome.service import Service
        from selenium.webdriver.common.keys import Keys
        from webdriver_manager.chrome import ChromeDriverManager
        
        print("Setting up Selenium with scroll support...")
        
        # Set up Chrome options
        chrome_options = Options()
        chrome_options.add_argument("--headless")  # Remove this line to see the browser in action
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        
        # Initialize driver
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        print(f"Loading page: {url}")
        driver.get(url)
        
        # Wait for initial content to load
        wait = WebDriverWait(driver, 20)
        wait.until(EC.presence_of_element_located((By.CLASS_NAME, "team-name-card")))
        
        print("Initial content loaded. Starting infinite scroll...")
        
        # Track how many team cards we have
        previous_count = 0
        no_new_content_count = 0
        scroll_attempts = 0
        
        while scroll_attempts < max_scrolls:
            # Count current team cards
            current_cards = driver.find_elements(By.CLASS_NAME, "team-name-card")
            current_count = len(current_cards)
            
            print(f"Scroll {scroll_attempts + 1}: Found {current_count} team cards")
            
            # Check if we got new content
            if current_count > previous_count:
                no_new_content_count = 0  # Reset counter
                previous_count = current_count
            else:
                no_new_content_count += 1
                print(f"No new content for {no_new_content_count} attempts")
                
                # If no new content for several attempts, we're probably done
                if no_new_content_count >= 5:
                    print("No new content found after multiple attempts. Stopping.")
                    break
            
            # Scroll to bottom of page
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            
            # Alternative scrolling method - scroll by a large amount
            # driver.execute_script("window.scrollBy(0, 3000);")
            
            # Wait for new content to load
            time.sleep(2)
            
            # Sometimes you need to wait for a specific loading indicator
            # Try to detect if there's a loading spinner or "Load More" button
            try:
                # Look for common loading indicators
                loading_indicators = driver.find_elements(By.CSS_SELECTOR, 
                    ".loading, .spinner, .load-more, [class*='loading'], [class*='spinner']")
                if loading_indicators:
                    print("Found loading indicator, waiting...")
                    time.sleep(3)
            except:
                pass
            
            scroll_attempts += 1
            
            # Safety check - if we have a lot of cards, we might be done
            if current_count > 1000:  # Adjust this number based on expected results
                print(f"Found {current_count} cards, that seems like enough!")
                break
        
        # Final count
        final_cards = driver.find_elements(By.CLASS_NAME, "team-name-card")
        print(f"✅ Finished scrolling. Total team cards found: {len(final_cards)}")
        
        # Get the final page source
        soup = BeautifulSoup(driver.page_source, "html.parser")
        driver.quit()
        
    except Exception as e:
        print(f"❌ Selenium with scroll failed: {e}")
        print("Falling back to simple request...")
        
        response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if response.status_code != 200:
            print(f"Request failed with status {response.status_code}")
            return []
        soup = BeautifulSoup(response.text, "html.parser")

    # Extract data
    dataset = []
    team_cards = soup.select("div.team-name-card")
    print(f"Processing {len(team_cards)} team cards...")
    
    for i, card in enumerate(team_cards):
        # Get the fantasy team name
        team_name_elem = card.select_one("h3.team-name-card__team-name")
        team_name = team_name_elem.get_text(strip=True) if team_name_elem else None

        # Get all players linked to that team name
        players = [a.get_text(strip=True) for a in card.select("p.team-name-card__player-names a")]

        if team_name:
            dataset.append({"players": players, "team_name": team_name})
            
            # Show progress every 50 entries
            if (i + 1) % 50 == 0:
                print(f"Processed {i + 1} entries...")

    print(f"✅ Successfully extracted {len(dataset)} team names")
    
    # Save to CSV
    if dataset:
        with open(csv_out, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["players", "team_name"])
            writer.writeheader()
            writer.writerows(dataset)
        print(f"Data saved to {csv_out}")
    else:
        print("No data to save")

    return dataset

# Alternative: Look for the "Load More" button approach
def scrape_with_load_more_button(url, csv_out="fantasypros_teamnames_loadmore.csv"):
    """
    Alternative approach if there's a "Load More" button instead of infinite scroll
    """
    try:
        from selenium import webdriver
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        from selenium.webdriver.chrome.options import Options
        from selenium.webdriver.chrome.service import Service
        from webdriver_manager.chrome import ChromeDriverManager
        
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        driver.get(url)
        
        # Wait for initial load
        wait = WebDriverWait(driver, 20)
        wait.until(EC.presence_of_element_located((By.CLASS_NAME, "team-name-card")))
        
        # Look for and click "Load More" buttons
        load_more_attempts = 0
        max_load_more = 50
        
        while load_more_attempts < max_load_more:
            try:
                # Common selectors for load more buttons
                load_more_selectors = [
                    "button[class*='load-more']",
                    "button[class*='show-more']",
                    ".load-more-btn",
                    ".show-more-btn",
                    "button:contains('Load More')",
                    "button:contains('Show More')",
                    "[data-testid*='load']",
                    "[data-testid*='more']"
                ]
                
                load_more_button = None
                for selector in load_more_selectors:
                    try:
                        load_more_button = driver.find_element(By.CSS_SELECTOR, selector)
                        if load_more_button.is_displayed() and load_more_button.is_enabled():
                            break
                    except:
                        continue
                
                if load_more_button:
                    print(f"Clicking load more button (attempt {load_more_attempts + 1})")
                    driver.execute_script("arguments[0].click();", load_more_button)
                    time.sleep(3)  # Wait for new content
                    load_more_attempts += 1
                else:
                    print("No more 'Load More' buttons found")
                    break
                    
            except Exception as e:
                print(f"Error clicking load more: {e}")
                break
        
        # Get final content
        soup = BeautifulSoup(driver.page_source, "html.parser")
        driver.quit()
        
        # Process the same way as before
        dataset = []
        for card in soup.select("div.team-name-card"):
            team_name_elem = card.select_one("h3.team-name-card__team-name")
            team_name = team_name_elem.get_text(strip=True) if team_name_elem else None
            players = [a.get_text(strip=True) for a in card.select("p.team-name-card__player-names a")]
            
            if team_name:
                dataset.append({"players": players, "team_name": team_name})
        
        print(f"Load More approach found {len(dataset)} team names")
        return dataset
        
    except Exception as e:
        print(f"Load More approach failed: {e}")
        return []

# Main function
def main():
    url = "https://www.fantasypros.com/nfl/myplaybook/team-names"
    
    print("Trying infinite scroll approach...")
    data = scrape_fantasypros_with_scroll(url, max_scrolls=30)
    
    if len(data) <= 25:
        print("\nScroll approach didn't get much data. Trying Load More button approach...")
        data2 = scrape_with_load_more_button(url)
        if len(data2) > len(data):
            data = data2
    
    print(f"\n🎉 Final result: {len(data)} team names scraped!")
    print("\nFirst 5 entries:")
    for d in data[:5]:
        print(f"  {d['team_name']}: {d['players'][:3]}...")

if __name__ == "__main__":
    main()