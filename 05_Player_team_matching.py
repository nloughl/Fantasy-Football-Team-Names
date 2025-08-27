import csv
import re
import pandas as pd
from difflib import SequenceMatcher
from collections import defaultdict
import string

# NOTES: this will result in a lot more players being associated with a team name, also consider adding inital recognition. Could also filter NFL player database to star players to improve run time (most team names are based around the besst players)

def load_nfl_players(player_file):
    """
    Load NFL players from CSV file
    Expected columns: player_name (or similar)
    """
    try:
        # Try different possible column names
        df = pd.read_csv(player_file)
        
        # Look for player name column
        player_col = 'name'
        
        players = df[player_col].dropna().tolist()
        print(f"✅ Loaded {len(players)} NFL players")
        
        # Also create name variations for better matching
        player_variations = create_player_variations(players)
        
        return players, player_variations
        
    except Exception as e:
        print(f"Error loading player file: {e}")
        return [], {}

def create_player_variations(players):
    """
    Create variations of player names for better matching
    """
    variations = defaultdict(list)
    
    for player in players:
        full_name = player.strip()
        variations[full_name].append(full_name)
        
        # Split into parts
        parts = full_name.split()
        if len(parts) >= 2:
            first_name = parts[0]
            last_name = parts[-1]
            
            # Add variations
            variations[full_name].extend([
                first_name,  # Just first name
                last_name,   # Just last name
                f"{first_name} {last_name}",  # First + Last
                last_name.lower(),  # Lowercase last name
                first_name.lower(), # Lowercase first name
            ])
            
            # Add nickname variations
            if len(parts) > 2:  # Has middle name/initial
                variations[full_name].append(f"{first_name} {parts[-1]}")
        
        # Remove duplicates
        variations[full_name] = list(set(variations[full_name]))
    
    return variations

def match_players_to_team_names(team_names, players, player_variations):
    """
    Match NFL players to fantasy team names using various techniques
    """
    results = []
    
    print(f"Analyzing {len(team_names)} team names...")
    
    for i, team_name in enumerate(team_names):
        if i % 100 == 0:
            print(f"  Processed {i}/{len(team_names)} team names...")
        
        matched_players = find_player_matches(team_name, players, player_variations)
        
        results.append({
            'team_name': team_name,
            'players': matched_players
        })
    
    return results

def find_player_matches(team_name, players, player_variations):
    """
    Find all players that might be referenced in a team name
    """
    matched_players = []
    team_name_clean = clean_text_for_matching(team_name)
    team_name_lower = team_name.lower()
    
    # Method 1: Direct substring matching
    for player in players:
        player_matches = check_direct_matches(team_name_lower, player, player_variations[player])
        matched_players.extend(player_matches)
    
    # Method 2: Phonetic/sound-alike matching
    phonetic_matches = find_phonetic_matches(team_name_clean, players, player_variations)
    matched_players.extend(phonetic_matches)
    
    # Method 3: Partial name matching (for puns)
    pun_matches = find_pun_matches(team_name_clean, players, player_variations)
    matched_players.extend(pun_matches)
    
    # Remove duplicates while preserving order
    unique_matches = []
    seen = set()
    for player in matched_players:
        if player not in seen:
            unique_matches.append(player)
            seen.add(player)
    
    return unique_matches

def check_direct_matches(team_name_lower, player, variations):
    """
    Check for direct substring matches
    """
    matches = []
    
    for variation in variations:
        if len(variation) >= 3 and variation.lower() in team_name_lower:
            matches.append(player)
            break  # Don't add same player multiple times
    
    return matches

def find_phonetic_matches(team_name_clean, players, player_variations):
    """
    Find players whose names sound similar to parts of the team name
    """
    matches = []
    words_in_team_name = team_name_clean.split()
    
    for player in players:
        parts = player.split()
        
        for part in parts:
            if len(part) >= 4:  # Only check longer name parts
                for word in words_in_team_name:
                    if len(word) >= 4:
                        # Check similarity
                        similarity = SequenceMatcher(None, part.lower(), word.lower()).ratio()
                        if similarity >= 0.7:  # 70% similarity threshold
                            matches.append(player)
                            break
    
    return matches

def find_pun_matches(team_name_clean, players, player_variations):
    """
    Find players referenced in puns/wordplay
    """
    matches = []
    
    # Common pun patterns
    pun_patterns = {
        # Examples: "McCaffrey" -> "McCaff", "Mahomes" -> "Mahome"
        'shortened': lambda name: name[:-2] if len(name) > 4 else name,
        'extended': lambda name: name + 's' if not name.endswith('s') else name,
    }
    
    for player in players:
        parts = player.split()
        
        for part in parts:
            if len(part) >= 4:
                # Check various pun transformations
                for pattern_name, transform in pun_patterns.items():
                    transformed = transform(part.lower())
                    
                    if transformed in team_name_clean.lower():
                        matches.append(player)
                        break
                
                # Check for partial matches (common in puns)
                for i in range(3, len(part)):
                    partial = part[:i].lower()
                    if partial in team_name_clean.lower() and len(partial) >= 4:
                        matches.append(player)
                        break
    
    return matches

def clean_text_for_matching(text):
    """
    Clean text for better matching
    """
    # Remove emojis and special characters but keep letters/numbers/spaces
    cleaned = re.sub(r'[^\w\s]', ' ', text)
    # Remove extra spaces
    cleaned = ' '.join(cleaned.split())
    return cleaned

def save_results(results, output_file="team_name_player_matches.csv"):
    """
    Save results to CSV file
    """
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['players', 'team_name'])
        writer.writeheader()
        
        for result in results:
            writer.writerow({
                'players': result['players'],
                'team_name': result['team_name']
            })
    
    print(f"✅ Results saved to {output_file}")

def analyze_results(results):
    """
    Show statistics about the matching results
    """
    total_teams = len(results)
    teams_with_matches = sum(1 for r in results if r['players'])
    total_matches = sum(len(r['players']) for r in results)
    
    print(f"\n📊 Matching Results:")
    print(f"  Total team names: {total_teams}")
    print(f"  Teams with player matches: {teams_with_matches}")
    print(f"  Match rate: {teams_with_matches/total_teams*100:.1f}%")
    print(f"  Total player-team associations: {total_matches}")
    
    # Show some examples
    print(f"\n✨ Sample matches:")
    examples = [r for r in results if r['players']][:10]
    for example in examples:
        players_str = ', '.join(example['players'])
        print(f"  • {example['team_name']} -> [{players_str}]")
    
    # Show teams without matches (for debugging)
    no_matches = [r for r in results if not r['players']]
    if no_matches:
        print(f"\n❓ Sample teams without matches (first 10):")
        for team in no_matches[:10]:
            print(f"  • {team['team_name']}")

def manual_matching_helper(results, players):
    """
    Interactive helper for manual matching of difficult cases
    """
    print(f"\n🔧 Manual matching helper")
    print("Enter player names for teams that weren't matched automatically")
    print("(Press Enter to skip, 'quit' to finish)")
    
    no_matches = [r for r in results if not r['players']]
    
    for i, result in enumerate(no_matches[:20]):  # Limit to first 20
        print(f"\nTeam {i+1}/{min(20, len(no_matches))}: '{result['team_name']}'")
        
        # Try to suggest players based on simple matching
        suggestions = []
        team_lower = result['team_name'].lower()
        for player in players:
            if any(part.lower() in team_lower for part in player.split() if len(part) >= 4):
                suggestions.append(player)
        
        if suggestions:
            print(f"  Possible matches: {suggestions[:3]}")
        
        manual_input = input("  Enter player name(s) (comma-separated) or press Enter to skip: ").strip()
        
        if manual_input.lower() == 'quit':
            break
        elif manual_input:
            # Parse input
            manual_players = [p.strip() for p in manual_input.split(',') if p.strip()]
            result['players'] = manual_players
            print(f"  ✅ Added: {manual_players}")

def main():
    print("🏈 NFL Player to Team Name Matcher")
    print("=" * 50)
    
    # Get file paths
    player_file = "NFL_player_database.csv" 
    team_file = 'combined_reddit_team_names.csv'
    
    # Load data
    print("\n1. Loading NFL players...")
    players, player_variations = load_nfl_players(player_file)
    
    if not players:
        print("❌ Could not load players. Exiting.")
        return
    
    print("\n2. Loading team names...")
    try:
        team_df = pd.read_csv(team_file)
        
        # Find team name column
        team_col = None
        possible_cols = ['team_name', 'name', 'Team Name', 'team', 'Name']
        for col in possible_cols:
            if col in team_df.columns:
                team_col = col
                break
        
        if not team_col:
            print(f"Available columns: {list(team_df.columns)}")
            team_col = input("Enter the column name that contains team names: ")
        
        team_names = team_df[team_col].dropna().tolist()
        print(f"✅ Loaded {len(team_names)} team names")
        
    except Exception as e:
        print(f"Error loading team names: {e}")
        return
    
    # Match players to team names
    print("\n3. Matching players to team names...")
    results = match_players_to_team_names(team_names, players, player_variations)
    
    # Analyze results
    analyze_results(results)
    
    # Save results
    print("\n4. Saving results...")
    save_results(results)
    
    # Optional: Manual matching for difficult cases
    manual = input("\nDo you want to manually match some unmatched teams? (y/n): ").lower().strip()
    if manual == 'y':
        manual_matching_helper(results, players)
        # Save updated results
        save_results(results, "team_name_player_matches_manual.csv")
    
    print("\n🎉 Done! Check the output CSV file.")

if __name__ == "__main__":
    main()