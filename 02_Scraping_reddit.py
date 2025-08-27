import requests
import csv
import time
import re

def scrape_reddit_simple(subreddits, csv_out="reddit_team_names_simple.csv"):
    """
    Simple Reddit scraper - leaves quotes as-is for manual cleanup
    """
    print("🏈 Scraping Reddit for fantasy football team names...")
    
    headers = {
        'User-Agent': 'fantasy_football_scraper/1.0'
    }
    
    all_team_names = []
    
    for subreddit in subreddits:
        print(f"\nScraping r/{subreddit}...")
        
        # Search terms that find team name posts
        search_queries = [
            "share your team name",
            "what's your team name", 
            "team name ideas",
            "creative team names",
            "funny team names",
            "best team names",
            "team name thread",
            "post your team name",
            "my team name is"
        ]
        
        for query in search_queries:
            try:
                print(f"  Searching: '{query}'")
                
                url = f"https://www.reddit.com/r/{subreddit}/search.json"
                params = {
                    'q': query,
                    'restrict_sr': 'on',
                    'sort': 'relevance',
                    'limit': 25,
                    't': 'all'
                }
                
                response = requests.get(url, headers=headers, params=params)
                
                if response.status_code == 200:
                    data = response.json()
                    posts = data['data']['children']
                    
                    for post in posts:
                        post_data = post['data']
                        title = post_data.get('title', '')
                        selftext = post_data.get('selftext', '')
                        
                        # Extract team names - keep it simple
                        names_from_post = extract_team_names_simple(title, selftext)
                        
                        if names_from_post:
                            all_team_names.extend(names_from_post)
                            print(f"    Found {len(names_from_post)} names from: '{title[:50]}...'")
                        
                        # Get comments from team name posts
                        if any(keyword in title.lower() for keyword in ['team name', 'what do you call', 'my team']):
                            comment_names = get_comments_simple(subreddit, post_data['id'], headers)
                            all_team_names.extend(comment_names)
                
                time.sleep(1)  # Rate limiting
                
            except Exception as e:
                print(f"    Error with query '{query}': {e}")
                continue
    
    # Simple deduplication - case insensitive
    seen = set()
    unique_names = []
    for name in all_team_names:
        name_clean = name.strip()
        if name_clean and name_clean.lower() not in seen and len(name_clean) >= 3:
            unique_names.append(name_clean)
            seen.add(name_clean.lower())
    
    # Save to CSV with quotes preserved
    dataset = []
    for name in unique_names:
        dataset.append({
            "team_name": name, 
            "source": "reddit",
            "needs_quote_fix": "YES" if ('""' in name or "''" in name) else "NO"
        })
    
    with open(csv_out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["team_name", "source", "needs_quote_fix"])
        writer.writeheader()
        writer.writerows(dataset)
    
    print(f"\n✅ Found {len(unique_names)} unique team names!")
    
    # Show which ones need manual fixing
    needs_fixing = [item for item in dataset if item["needs_quote_fix"] == "YES"]
    if needs_fixing:
        print(f"\n⚠️  {len(needs_fixing)} names need manual quote fixing:")
        for item in needs_fixing[:10]:  # Show first 10
            print(f"  • {item['team_name']}")
        if len(needs_fixing) > 10:
            print(f"  ... and {len(needs_fixing) - 10} more")
    
    return dataset

def extract_team_names_simple(title, content):
    """
    Simple extraction - minimal processing
    """
    team_names = []
    full_text = f"{title} {content}"
    
    if not full_text or len(full_text) < 10:
        return []
    
    # Pattern 1: "My team name is X" - keep it simple
    direct_patterns = [
        r'(?:my team (?:name )?is|team name(?::|is)?|i call(?:ed)?|named)[:\s]+([^.\n!?]{3,50})',
        r'(?:going with|decided on|chose)[:\s]+([^.\n!?]{3,50})',
    ]
    
    for pattern in direct_patterns:
        matches = re.findall(pattern, full_text, re.IGNORECASE)
        for match in matches:
            clean_match = match.strip()
            if is_probably_team_name(clean_match):
                team_names.append(clean_match)
    
    # Pattern 2: Quoted text (keep quotes as-is)
    if any(keyword in full_text.lower() for keyword in ['team name', 'called', 'named']):
        # Simple quote patterns - don't try to fix them
        quote_patterns = [
            r'"([^"]{3,50})"',  # Regular quotes
            r"'([^']{3,50})'",  # Single quotes
        ]
        
        for pattern in quote_patterns:
            matches = re.findall(pattern, full_text)
            for match in matches:
                if is_probably_team_name(match):
                    team_names.append(match)  # Keep as-is
    
    return team_names

def get_comments_simple(subreddit, post_id, headers):
    """
    Get comments - simple version
    """
    try:
        comments_url = f"https://www.reddit.com/r/{subreddit}/comments/{post_id}.json"
        response = requests.get(comments_url, headers=headers)
        
        if response.status_code != 200:
            return []
        
        data = response.json()
        if len(data) < 2:
            return []
        
        comments = data[1]['data']['children']
        team_names = []
        
        for comment in comments[:20]:  # First 20 comments
            if comment['kind'] == 't1':
                comment_body = comment['data'].get('body', '')
                
                # Look for short comments that might just be team names
                if 5 < len(comment_body) < 100:
                    # If it looks like just a team name
                    if (not comment_body.lower().startswith(('i ', 'you ', 'that ', 'this ')) and
                        not any(word in comment_body.lower() for word in ['http', 'reddit', 'edit', 'thanks'])):
                        
                        clean_comment = comment_body.strip()
                        if is_probably_team_name(clean_comment):
                            team_names.append(clean_comment)
                
                # Also try regular extraction
                extracted = extract_team_names_simple("", comment_body)
                team_names.extend(extracted)
        
        time.sleep(0.5)
        return team_names
        
    except Exception:
        return []

def is_probably_team_name(name):
    """
    Very basic check - just filter out obvious junk
    """
    if not name or len(name.strip()) < 3 or len(name.strip()) > 60:
        return False
    
    name = name.strip()
    
    # Skip obvious non-names
    junk_words = [
        'team name', 'my team', 'the team', 'reddit', 'thanks', 'edit',
        'removed', 'deleted', 'moderator', 'automod'
    ]
    
    if name.lower() in junk_words:
        return False
    
    # Must have at least one letter
    if not re.search(r'[a-zA-Z]', name):
        return False
    
    return True

def main():
    # Fantasy football subreddits
    subreddits = [
        'fantasyfootball',
        'FFCommish',
        'DynastyFF'
    ]
    
    print("Starting simple Reddit scraping (quotes preserved for manual fixing)...")
    
    # Scrape Reddit
    data = scrape_reddit_simple(subreddits)
    
    print(f"\n🎉 Final results: {len(data)} team names")
    print("\nSample names (first 15):")
    for item in data[:15]:
        status = "⚠️ " if item['needs_quote_fix'] == 'YES' else "✅ "
        print(f"  {status}{item['team_name']}")
    
    print(f"\n📁 Results saved to: reddit_team_names_simple.csv")
    print("💡 TIP: Filter by 'needs_quote_fix' column to find names that need manual cleanup!")

if __name__ == "__main__":
    main()