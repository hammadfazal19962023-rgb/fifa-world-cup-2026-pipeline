import pandas as pd
import duckdb
from datetime import datetime

print("=" * 55)
print("   FIFA WORLD CUP 2026 — PLAYER PERFORMANCE PIPELINE")
print("=" * 55)

# ══════════════════════════════════════════
# STEP 1 — EXTRACT
# ══════════════════════════════════════════
def extract():
    print("\n⏳ Step 1: Loading FIFA data...")
    df = pd.read_csv(
        "/Users/hammadfazal/Desktop/Main.py/fifa_players.csv"
    )
    print(f"✅ Loaded {len(df)} rows and {len(df.columns)} columns")
    return df

# ══════════════════════════════════════════
# STEP 2 — TRANSFORM
# ══════════════════════════════════════════
def transform(df):
    print("\n⏳ Step 2: Cleaning and transforming...")
    rows_before = len(df)

    # Fix date column
    df["match_date"] = pd.to_datetime(
        df["match_date"], errors="coerce"
    )

    # Fill missing numeric columns with 0
    numeric_cols = [
        "goals", "assists", "shots", "shots_on_target",
        "minutes_played", "expected_goals_xg",
        "expected_assists_xa", "key_passes",
        "successful_passes", "total_passes", "pass_accuracy",
        "dribbles_attempted", "successful_dribbles",
        "crosses", "successful_crosses", "tackles",
        "interceptions", "clearances", "blocks",
        "aerial_duels_won", "yellow_cards", "red_cards",
        "offsides", "saves", "save_percentage",
        "clean_sheet", "goals_conceded", "penalty_saves",
        "distance_covered_km", "sprint_distance_km",
        "top_speed_kmh", "accelerations", "decelerations",
        "stamina_score", "player_rating", "performance_score",
        "offensive_contribution", "defensive_contribution",
        "possession_impact", "pressure_resistance",
        "creativity_score", "consistency_score",
        "clutch_performance_score", "total_goals_tournament",
        "total_assists_tournament", "total_minutes_tournament",
        "player_of_match_awards", "tournament_rating",
        "market_value_eur"
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(
                df[col], errors="coerce"
            ).fillna(0)

    # Fill missing text columns
    for col in ["nationality", "team", "position",
                "preferred_foot", "club_name",
                "tournament_stage", "match_result",
                "stadium", "city"]:
        if col in df.columns:
            df[col] = df[col].fillna("Unknown")

    # Remove rows with no player name
    df = df.dropna(subset=["player_name"])

    # Remove duplicates
    df = df.drop_duplicates()

    print(f"✅ Rows before: {rows_before}")
    print(f"✅ Rows after : {len(df)}")
    print(f"✅ Removed    : {rows_before - len(df)} dirty rows")
    return df

# ══════════════════════════════════════════
# STEP 3 — QUALITY CHECKS
# ══════════════════════════════════════════
def quality_check(df):
    print("\n🔍 Step 3: Quality checks...")
    errors = []
    warnings = []

    # Check 1 — row count
    if len(df) < 100:
        errors.append(f"❌ Only {len(df)} rows — expected more")
    else:
        print(f"  ✅ Check 1: {len(df)} rows found")

    # Check 2 — no missing player names
    if df["player_name"].isnull().sum() > 0:
        errors.append("❌ Missing player names found")
    else:
        print("  ✅ Check 2: No missing player names")

    # Check 3 — no negative minutes played
    if (df["minutes_played"] < 0).sum() > 0:
        errors.append("❌ Negative minutes played found")
    else:
        print("  ✅ Check 3: No negative minutes played")

    # Check 4 — no duplicate player+match combinations
    dupes = df.duplicated(
        subset=["player_id", "match_id"]
    ).sum()
    if dupes > 0:
        warnings.append(
            f"⚠️  {dupes} duplicate player+match rows"
        )
    else:
        print("  ✅ Check 4: No duplicate player+match rows")

    # Check 5 — ratings are in valid range
    invalid_ratings = (
        (df["player_rating"] < 0) |
        (df["player_rating"] > 10)
    ).sum()
    if invalid_ratings > 0:
        warnings.append(
            f"⚠️  {invalid_ratings} ratings outside 0-10"
        )
    else:
        print("  ✅ Check 5: All ratings in valid range")

    if warnings:
        for w in warnings:
            print(f"  {w}")
    if errors:
        for e in errors:
            print(f"  {e}")
        raise ValueError("Pipeline stopped — quality checks failed")

    print("  ✅ All quality checks passed!")
    return True

# ══════════════════════════════════════════
# STEP 4 — LOAD INTO DUCKDB
# ══════════════════════════════════════════
def load(df):
    print("\n⏳ Step 4: Loading into DuckDB...")
    con = duckdb.connect("fifa_warehouse.db")
    con.execute("DROP TABLE IF EXISTS players")
    con.execute("""
        CREATE TABLE players AS SELECT * FROM df
    """)
    count = con.execute(
        "SELECT COUNT(*) FROM players"
    ).fetchone()[0]
    print(f"✅ Loaded {count} rows into fifa_warehouse.db")
    return con

# ══════════════════════════════════════════
# STEP 5 — ANALYSE
# ══════════════════════════════════════════
def analyse(con):
    print("\n📊 FIFA WORLD CUP 2026 — INSIGHTS")
    print("=" * 55)

    # Top 10 scorers
    print("\n⚽ Top 10 goal scorers")
    scorers = con.execute("""
        SELECT
            player_name,
            nationality,
            position,
            SUM(goals)              AS total_goals,
            SUM(assists)            AS total_assists,
            ROUND(AVG(player_rating), 2) AS avg_rating
        FROM players
        GROUP BY player_name, nationality, position
        ORDER BY total_goals DESC
        LIMIT 10
    """).df()
    print(scorers.to_string(index=False))

    # Top teams
    print("\n🏆 Top 10 teams by goals scored")
    teams = con.execute("""
        SELECT
            team,
            COUNT(DISTINCT match_id) AS matches_played,
            SUM(goals)               AS total_goals,
            SUM(assists)             AS total_assists,
            ROUND(AVG(player_rating), 2) AS avg_rating
        FROM players
        GROUP BY team
        ORDER BY total_goals DESC
        LIMIT 10
    """).df()
    print(teams.to_string(index=False))

    # Best performers by position
    print("\n🎯 Best player rating by position")
    positions = con.execute("""
        SELECT
            position,
            player_name,
            nationality,
            ROUND(AVG(player_rating), 2)  AS avg_rating,
            SUM(goals)                     AS goals,
            SUM(assists)                   AS assists
        FROM players
        GROUP BY position, player_name, nationality
        QUALIFY ROW_NUMBER() OVER (
            PARTITION BY position
            ORDER BY AVG(player_rating) DESC
        ) = 1
        ORDER BY avg_rating DESC
    """).df()
    print(positions.to_string(index=False))

    # Tournament stage analysis
    print("\n📅 Goals by tournament stage")
    stages = con.execute("""
        SELECT
            tournament_stage,
            COUNT(DISTINCT match_id) AS matches,
            SUM(goals)               AS total_goals,
            ROUND(AVG(goals), 2)     AS avg_goals_per_player
        FROM players
        GROUP BY tournament_stage
        ORDER BY total_goals DESC
    """).df()
    print(stages.to_string(index=False))

    # Preferred foot analysis
    print("\n🦵 Left foot vs Right foot")
    foot = con.execute("""
        SELECT
            preferred_foot,
            COUNT(DISTINCT player_name) AS players,
            SUM(goals)                  AS total_goals,
            SUM(assists)                AS total_assists,
            ROUND(AVG(player_rating), 2) AS avg_rating
        FROM players
        WHERE preferred_foot != 'Unknown'
        GROUP BY preferred_foot
        ORDER BY total_goals DESC
    """).df()
    print(foot.to_string(index=False))

    # Highest market value players
    print("\n💰 Top 10 highest market value players")
    market = con.execute("""
        SELECT DISTINCT
            player_name,
            nationality,
            club_name,
            position,
            market_value_eur,
            total_goals_tournament,
            tournament_rating
        FROM players
        WHERE market_value_eur > 0
        ORDER BY market_value_eur DESC
        LIMIT 10
    """).df()
    print(market.to_string(index=False))

    # Fastest players
    print("\n💨 Top 10 fastest players (top speed)")
    speed = con.execute("""
        SELECT DISTINCT
            player_name,
            nationality,
            position,
            ROUND(MAX(top_speed_kmh), 1) AS top_speed_kmh,
            ROUND(MAX(sprint_distance_km), 2) AS sprint_km
        FROM players
        WHERE top_speed_kmh > 0
        GROUP BY player_name, nationality, position
        ORDER BY top_speed_kmh DESC
        LIMIT 10
    """).df()
    print(speed.to_string(index=False))

    # Save results
    scorers.to_csv("fifa_top_scorers.csv", index=False)
    teams.to_csv("fifa_top_teams.csv", index=False)
    print("\n✅ Results saved to CSV files")

# ══════════════════════════════════════════
# STEP 6 — RUN THE PIPELINE
# ══════════════════════════════════════════
if __name__ == "__main__":
    start = datetime.now()
    print(f"\n🚀 Pipeline started at {start.strftime('%H:%M:%S')}")

    try:
        df  = extract()
        df  = transform(df)
        quality_check(df)
        con = load(df)
        analyse(con)

        duration = (datetime.now() - start).seconds
        print(f"\n✅ Pipeline complete in {duration} seconds!")
        print(f"   Files created:")
        print(f"   → fifa_warehouse.db")
        print(f"   → fifa_top_scorers.csv")
        print(f"   → fifa_top_teams.csv")
        print("=" * 55)

    except ValueError as e:
        print(f"\n❌ Pipeline stopped: {e}")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")