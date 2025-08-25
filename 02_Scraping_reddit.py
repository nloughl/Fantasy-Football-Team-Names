# Scraping from Reddit -- Fantasy Football Team Names (r/fantasyfootball) using reddit API
import praw
import csv

# Create a Reddit app at https://www.reddit.com/prefs/apps to get these
reddit = praw.Reddit(
    client_id="YOUR_CLIENT_ID",
    client_secret="YOUR_CLIENT_SECRET",
    user_agent="fantasy-teamname-scraper"
)

def scrape_reddit(subreddit="fantasyfootball", query="team name", limit=50, csv_out="reddit_teamnames.csv"):
    posts = reddit.subreddit(subreddit).search(query, limit=limit)
    
    dataset = []
    for post in posts:
        post.comments.replace_more(limit=0)
        for comment in post.comments.list():
            text = comment.body.strip()
            if len(text.split()) > 1 and len(text) < 100:  # filter out noise
                dataset.append({"players": [], "team_name": text})

    with open(csv_out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["players", "team_name"])
        writer.writeheader()
        for row in dataset:
            writer.writerow(row)

    return dataset

# Example usage
data = scrape_reddit(limit=20)
print(data[:10])
