import pandas as pd 
import re

reddit_df = pd.read_csv("team_name_player_matches_manual.csv")
print(len(reddit_df))

fantasy_pros_df = pd.read_csv("fantasypros_teamnames_full.csv")
print(len(fantasy_pros_df))

# Strip fantasy pros df of emojis and special characters 
def clean_text(text):
    """
    Clean text for better matching
    """
    # Remove emojis and special characters but keep letters/numbers/spaces
    cleaned = re.sub(r'[^\w\s]', ' ', text)
    # Remove extra spaces
    cleaned = ' '.join(cleaned.split())
    return cleaned

fantasy_pros_df['team_name'] = fantasy_pros_df['team_name'].apply(clean_text)
print(len(fantasy_pros_df))
print(fantasy_pros_df[:3])

# Combine the Reddit scraped and web-scraped datasets 
combined_df = pd.concat([reddit_df, fantasy_pros_df], ignore_index=True)
print(len(combined_df))

combined_df = combined_df.drop_duplicates(subset='team_name').reset_index(drop=True)
print(len(combined_df))

# Save as .csv
combined_df.to_csv("combined_reddit_web_team_names.csv", index=False)

# Format data for model trainging
with open("fantasy_teamnames.txt", "w", encoding="utf-8") as f:
    for _, row in combined_df.iterrows():
        players = ", ".join(eval(row["players"]))  # turn list string into names
        team_name = row["team_name"]
        f.write(f"PLAYERS: {players} → TEAMNAME: {team_name}\n")
