import pandas as pd, psycopg, os, json
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

def connectDB():
    try:
        conn = psycopg.connect(dbname=os.getenv("DB_NAME"), user=os.getenv("DB_USER"), host=os.getenv("DB_HOST"), port=os.getenv("DB_PORT"))
        return conn
    except Exception as e:
        print("Connection failed: ", e)
        return None

def fetchGameLog(firstName, lastName, season, conn):
    id = getPlayerID(firstName, lastName, conn)
    return pd.read_sql("SELECT min, pts, reb, ast, stl, blk, tov, pf, fgm, fga, fg3m, fg3a, ftm, fta, oreb, dreb, plus_minus FROM player_game_stats WHERE player_id = %s", conn, params=[id])

def getPlayerID(firstName, lastName, conn):
    with conn.cursor() as cursor:
        cursor.execute("SELECT player_id FROM players WHERE (first_name LIKE %s) AND (last_name LIKE %s)", (firstName, lastName))
        return cursor.fetchone()[0]

    
def viewGameLog(firstName, lastName, season, conn):
    gameLog = fetchGameLog(firstName, lastName, season, conn)
    print(gameLog)

def viewSummary(playerName, season):
    playerName = playerName.strip().title()
    gameLog = fetchPlayerData(playerName, season)
    commonAvgs = gameLog[["MIN", "FGM", "FGA", "FG_PCT", "FG3M", "FG3A", "FG3_PCT", "FTM", "FTA", "FT_PCT", "OREB", "DREB", "REB", "AST", "STL", "BLK", "TOV", "PF", "PTS", "PLUS_MINUS"]].mean()
    print(f"{playerName}'s {season} Season Summary\n{commonAvgs["PTS"]:.2f} | {commonAvgs["REB"]:.2f} | {commonAvgs["AST"]:.2f} | {commonAvgs["BLK"]:.2f}b | {commonAvgs["STL"]:.2f}s")
    print(f"Shooting Splits: {commonAvgs["FG_PCT"]*100:.2f} / {commonAvgs["FG3_PCT"]*100:.2f} / {commonAvgs["FT_PCT"]*100:.2f}")
    gameStats = ["MIN", "PTS", "REB", "AST", "STL", "BLK", "PLUS_MINUS", "TOV", "PF", "OREB", "DREB"]
    efficiencySingles = ["FG_PCT", "FG3_PCT", "FT_PCT"]
    efficiencyPairs = [["FGM", "FGA"], ["FG3M", "FG3A"], ["FTM", "FTA"]]
    print("Last 5 Games:\n#\tMATCHUP\t\tMIN\tPTS\tREB\tAST\tSTL\tBLK\t+/-\tTOV\tPF\tOREB\tDREB\tFG%\t3P%\tFT%\tFGM/A\t3PM/A\tFTM/A")
    for i in range(1, 6):
        print(f"{i}\t{gameLog.iloc[i]["MATCHUP"]}", end = "\t")
        for stat in gameStats:
            print(gameLog.iloc[i][stat], end = "\t")
        for single in efficiencySingles: 
                    print(f"{gameLog.iloc[i][single]*100:.0f}%", end = "\t")
        for shotPair in efficiencyPairs:
             print(f"{gameLog.iloc[i][shotPair[0]]}/{gameLog.iloc[i][shotPair[1]]}", end="\t")
        print()
    changeInPerformance = gameLog.head().mean(numeric_only=True) - gameLog.drop(columns = ["SEASON_ID", "Player_ID", "VIDEO_AVAILABLE", "Game_ID"]).mean(numeric_only=True)
    print("RECENT TRENDS\t\t", end="")
    for stat in gameStats:
         print(f"{changeInPerformance[stat] :+.2f}", end = "\t")
    for single in efficiencySingles:
        print(f"{changeInPerformance[single]*100 :+.2f}%", end = "\t")

#viewGameLog("Stephen curry", 2023)
#viewSummary("Stephen Curry", 2025)
#viewSummary("Al Horford", 2010)
# conn = connectDB()
# try: 
#     viewGameLog("LeBron", "James", 2025, conn)
# except Exception as e:
#      print("Operations failed: ", e)
# finally: 
#      conn.close()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/playerStats/{player_id}")
def getPlayerInfo(player_id: int):
    conn = connectDB()
    try: 
        with conn.cursor() as cursor:
            #change sql query to include g.opponent_team
            #add link between player and team 
            cursor.execute("""
            SELECT json_agg(row_to_json(t)) FROM  (
            SELECT 
                stats.min, stats.pts, stats.reb, stats.ast, stats.stl, stats.blk, stats.tov, stats.pf, stats.oreb, stats.dreb, stats.fgm, stats.fga, stats.fg3m, stats.fg3a, stats.ftm, stats.fta, stats.plus_minus
            FROM (
            SELECT pgs.*, g.game_date,
            CASE
                WHEN EXTRACT(MONTH FROM g.game_date) >= 10
                THEN EXTRACT(YEAR FROM g.game_date)
                ELSE EXTRACT(YEAR FROM g.game_date) - 1
            END AS season_start
            FROM player_game_stats pgs
            INNER JOIN games g ON pgs.game_id = g.game_id
            WHERE pgs.player_id = %s) stats WHERE season_start = %s) t;"""
                           , (player_id, 2026))
            return cursor.fetchone()[0]     
    except Exception as e:
         print("Error fetching player stats", e)
    finally: 
         conn.close()

@app.get("/searchPlayer/{player_name}")
def searchPlayers(player_name: str):
    conn = connectDB()
    try:
        with conn.cursor() as cursor:
            parts = player_name.strip().split(" ", 1)
            if len(parts) == 2:
                 firstName, lastName = parts
                 cursor.execute("SELECT player_id, first_name, last_name FROM players WHERE first_name ILIKE %s OR last_name ILIKE %s LIMIT 10", (f"%{firstName}%", f"%{lastName}%"))
            else: 
                firstName = parts[0]
                cursor.execute("SELECT player_id, first_name, last_name FROM players WHERE first_name ILIKE %s OR last_name ILIKE %s LIMIT 10", (f"%{firstName}%", f"%{firstName}%"))
            return cursor.fetchall()
    except Exception as e:
        print("Error fetching player id", e)
    finally:
        conn.close()


#turn it into a summary rather than a game log
#add opponents, links to games
#update with new season info
#style the dropdown
#order by correctness
#link players to teams, store most recent team. take them from playercareerstats.md