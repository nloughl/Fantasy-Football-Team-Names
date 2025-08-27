import requests
import csv
import time
import re
import json

def scrape_reddit_team_names(subreddits, csv_out="reddit_team_names.csv"):
    """
     Redit scraper that looks for specific team name posts and patterns
    """
    print("🏈 Scraping Reddit for fantasy football team names...")
    
    headers = {
        'User-Agent': 'fantasy_football_scraper/1.0'
    }
    
    all_team_names = []
    
    for subreddit in subreddits:
        print(f"\nScraping r/{subreddit}...")
        
        # More specific search terms that are likely to return actual team name posts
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
                
                # Search Reddit
                url = f"https://www.reddit.com/r/{subreddit}/search.json"
                params = {
                    'q': query,
                    'restrict_sr': 'on',
                    'sort': 'relevance',
                    'limit': 25,
                    't': 'all'  # All time
                }
                
                response = requests.get(url, headers=headers, params=params)
                
                if response.status_code == 200:
                    data = response.json()
                    posts = data['data']['children']
                    
                    for post in posts:
                        post_data = post['data']
                        title = post_data.get('title', '')
                        selftext = post_data.get('selftext', '')
                        
                        # Extract team names from this specific post
                        names_from_post = extract_team_names_smart(title, selftext)
                        
                        if names_from_post:
                            all_team_names.extend(names_from_post)
                            print(f"    Found {len(names_from_post)} names from: '{title[:50]}...'")
                        
                        # Get comments from promising posts
                        if any(keyword in title.lower() for keyword in ['team name', 'what do you call', 'my team']):
                            comment_names = get_comments_with_team_names(subreddit, post_data['id'], headers)
                            all_team_names.extend(comment_names)
                
                time.sleep(1)  # Rate limiting
                
            except Exception as e:
                print(f"    Error with query '{query}': {e}")
                continue
    
    # Clean and deduplicate
    cleaned_names = clean_team_names(all_team_names)
    
    # Save to CSV
    dataset = [{"team_name": name, "source": "reddit"} for name in cleaned_names]
    
    with open(csv_out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["team_name", "source"])
        writer.writeheader()
        writer.writerows(dataset)
    
    print(f"\n✅ Found {len(cleaned_names)} unique team names!")
    return dataset

def extract_team_names_smart(title, content):
    """
    Much smarter team name extraction focused on actual team names
    """
    team_names = []
    
    # Combine title and content
    full_text = f"{title} {content}"
    
    if not full_text or len(full_text) < 10:
        return []
    
    # Pattern 1: "My team name is X" variations
    patterns_direct = [
        r'(?:my team (?:name )?is|team name(?::|is)?|i call(?:ed)? (?:my team|them)|named (?:my team|it))[:\s]*["\']?([^"\'.\n!?]{3,40})["\']?',
        r'(?:going with|decided on|chose)[:\s]*["\']?([^"\'.\n!?]{3,40})["\']?',
    ]
    
    for pattern in patterns_direct:
        matches = re.findall(pattern, full_text, re.IGNORECASE)
        for match in matches:
            cleaned = match.strip()
            if is_valid_team_name(cleaned):
                team_names.append(cleaned)
    
    # Pattern 2: Look for quoted team names in context
    if any(keyword in full_text.lower() for keyword in ['team name', 'called', 'named']):
        quoted_patterns = [
            r'"([^"]{5,40})"',
            r"'([^']{5,40})'",
            r'«([^»]{5,40})»',
            r'"([^"]{5,40})"'  # Smart quotes
        ]
        
        for pattern in quoted_patterns:
            matches = re.findall(pattern, full_text)
            for match in matches:
                if is_valid_team_name(match.strip()):
                    team_names.append(match.strip())
    
    # Pattern 3: Team names after numbers (like in lists)
    if 'team name' in full_text.lower():
        list_pattern = r'(?:^\s*\d+\.?\s*|[-•*]\s*)([A-Z][^.\n!?]{4,39})(?:\n|$|\.)'
        matches = re.findall(list_pattern, full_text, re.MULTILINE)
        for match in matches:
            if is_valid_team_name(match.strip()):
                team_names.append(match.strip())
    
    return team_names

def get_comments_with_team_names(subreddit, post_id, headers):
    """
    Get comments from a specific post and extract team names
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
        
        for comment in comments[:30]:  # First 30 comments
            if comment['kind'] == 't1':  # Comment type
                comment_body = comment['data'].get('body', '')
                
                # Look for team names in comments - they're often just the name itself
                if len(comment_body) < 200:  # Short comments more likely to be just team names
                    # Pattern for standalone team names (common in team name threads)
                    standalone_patterns = [
                        r'^["\']?([A-Z][^"\'.\n!?]{4,39})["\']?$',  # Just the team name
                        r'^([A-Z][^.\n!?]{4,39})(?:\s*[-–—]\s*\d+)?$',  # Team name with optional record
                    ]
                    
                    for pattern in standalone_patterns:
                        match = re.match(pattern, comment_body.strip(), re.MULTILINE)
                        if match and is_valid_team_name(match.group(1)):
                            team_names.append(match.group(1))
                
                # Also try regular extraction
                extracted = extract_team_names_smart("", comment_body)
                team_names.extend(extracted)
        
        time.sleep(0.5)  # Rate limiting
        return team_names
        
    except Exception as e:
        print(f"    Error getting comments: {e}")
        return []

def is_valid_team_name(name):
    """
    Check if a string looks like a real fantasy team name
    """
    if not name or len(name.strip()) < 4 or len(name.strip()) > 40:
        return False
    
    name = name.strip()
    
    # Remove common false positives
    false_positives = [
        'team name', 'my team', 'the team', 'what is', 'how do', 'i think',
        'you can', 'this is', 'it was', 'that is', 'we have', 'they are',
        'will be', 'could be', 'should be', 'would be', 'have been',
        'reddit', 'subreddit', 'upvote', 'comment', 'post', 'thread',
        'season', 'league', 'draft', 'waiver', 'pickup', 'drop',
        'start', 'bench', 'roster', 'lineup', 'points', 'score',
        'week', 'sunday', 'monday', 'fantasy', 'football',
        'quarterback', 'running back', 'wide receiver', 'tight end',
        'defense', 'kicker', 'qb', 'rb', 'wr', 'te', 'dst', 'k',
        'edit', 'update', 'thanks', 'please', 'sorry', 'deleted',
        'removed', 'moderator', 'automod', 'bot'
    ]
    
    if name.lower() in false_positives:
        return False
    
    # Must contain at least one letter
    if not re.search(r'[a-zA-Z]', name):
        return False
    
    # Shouldn't be mostly numbers
    if len(re.findall(r'\d', name)) > len(name) / 2:
        return False
    
    # Shouldn't start with common non-name words
    bad_starts = ['i ', 'you ', 'we ', 'they ', 'it ', 'this ', 'that ', 'what ', 'how ', 'why ', 'when ']
    if any(name.lower().startswith(start) for start in bad_starts):
        return False
    
    # Should look like a proper noun or creative name
    # Good team names often have capital letters or are creative phrases
    if (name[0].isupper() or 
        any(char.isupper() for char in name[1:]) or
        len(name.split()) >= 2):
        return True
    
    return False

def clean_team_names(names):
    """
    Clean and deduplicate team names
    """
    cleaned = []
    seen = set()
    
    for name in names:
        # Clean up
        clean_name = re.sub(r'["\'`]', '"', name)  # Normalize quotes
        clean_name = re.sub(r'[^\w\s\'"&!-]', '', clean_name)  # Remove weird chars
        clean_name = re.sub(r'\s+', ' ', clean_name)  # Normalize spaces
        clean_name = clean_name.strip()
        
        # Skip if we've seen it before (case-insensitive)
        if clean_name.lower() in seen:
            continue
        
        if is_valid_team_name(clean_name):
            cleaned.append(clean_name)
            seen.add(clean_name.lower())
    
    return sorted(cleaned)

# Test function to validate our extraction
def test_extraction():
    """
    Test the extraction with sample texts
    """
    test_cases = [
        'My team name is "Mahomes Alone"',
        'Going with Josh Garden Party this year',
        'I call my team The Touchdown Makers',
        'Team name: Cooper\'s Troopers',
        '1. Kelce Me Maybe\n2. CMC Hammer\n3. Josh Gordon\'s Angels',
        'Named it "Lamar My Way"',
        'Decided on Kyler Be Sorry',
        '"Swift Justice" is my team name',
        'Called them Jefferson Airplane'
    ]
    
    print("Testing extraction:")
    for test in test_cases:
        result = extract_team_names_smart("", test)
        print(f"'{test}' -> {result}")

def main():
    # Test extraction first
    print("=" * 50)
    print("Testing team name extraction:")
    print("=" * 50)
    test_extraction()
    
    print("\n" + "=" * 50)
    print("Starting Reddit scraping:")
    print("=" * 50)
    
    # Fantasy football subreddits
    subreddits = [
        'fantasyfootball',
        'FFCommish',
        'DynastyFF'
    ]
    
    # Scrape Reddit
    data = scrape_reddit_team_names(subreddits)
    
    print(f"\n🎉 Final results: {len(data)} team names")
    print("\nSample names:")
    for item in data[:15]:
        print(f"  • {item['team_name']}")

if __name__ == "__main__":
    main()