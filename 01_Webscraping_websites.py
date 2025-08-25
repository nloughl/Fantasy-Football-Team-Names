# Web Scraping From Websites -- Fantasy Football Team Names 

import requests
from bs4 import BeautifulSoup
import csv

def scrape_fantasypros(url, csv_out="fantasypros_teamnames.csv"):
    response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
    if response.status_code != 200:
        print(f"Request failed with status {response.status_code}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")

    # Select the <h3> inside divs that contain team names
    dataset = []
    for card in soup.select("div.team-name-card"):
        # Get the fantasy team name
        team_name = card.select_one("h3.team-name-card__team-name")
        team_name = team_name.get_text(strip=True) if team_name else None

        # Get all players linked to that team name
        players = [a.get_text(strip=True) for a in card.select("p.team-name-card__player-names a")]

        if team_name:
            dataset.append({"players": players, "team_name": team_name})

    
    with open(csv_out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["players", "team_name"])
        writer.writeheader()
        writer.writerows(dataset)

    return dataset

# Example usage
url = "https://www.fantasypros.com/nfl/myplaybook/team-names"
data = scrape_fantasypros(url)
print("Sample scraped names:")
for d in data[:5]:
    print(d)

