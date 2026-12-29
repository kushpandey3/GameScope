import traceback, time, psycopg, os, json, requests, pandas as pd
from nba_api.stats.static import players, teams
from nba_api.stats.endpoints import leaguegamefinder, playergamelog
from nba_api.stats.library.parameters import SeasonAll, SeasonTypeAllStar

def initializeDB():
    conn = connectDB()
    try: 
        #createTables(conn) #complete
        #addPlayers(conn) #completed
        #addTeams(conn) #completed
        #addLogs(conn) #completed 
        #addGames(conn) #completed
        #addTeamConnections(conn)
        #addHistoricalTeams(conn) #for later
        loadPlayerImages(conn)
        #debug(conn)
    except Exception as e:
        print("Initialization failed: ", e)
        traceback.print_exc()
    finally:
        conn.close()

def connectDB():
    try:
        conn = psycopg.connect(dbname=os.getenv("DB_NAME"), user=os.getenv("DB_USER"), host=os.getenv("DB_HOST"), port=os.getenv("DB_PORT"))
        return conn
    except Exception as e:
        print("Connection failed: ", e)
        return None

def createTables(conn):
    with conn.cursor() as cursor:
        cursor.execute("CREATE TABLE players (player_id INT PRIMARY KEY, first_name TEXT, last_name TEXT)")
        cursor.execute("CREATE TABLE teams (team_id INT PRIMARY KEY, team_name TEXT, abbreviation TEXT)")
        cursor.execute("CREATE TABLE games (game_id INT PRIMARY KEY, game_date DATE, home_id INT, away_id INT, home_score INT, away_score INT)")
        cursor.execute("""CREATE TABLE player_game_stats (player_id INT, game_id INT, min INT, fgm INT, fga INT, 
        fg3m INT, fg3a INT, ftm INT, fta INT, oreb INT, dreb INT, pts INT, reb INT, ast INT, stl INT, blk INT, tov INT, pf INT, plus_minus INT, PRIMARY KEY (player_id, game_id))""")
        conn.commit()
        print("Table created.")
    
def addPlayers(conn):
    data = pd.DataFrame(players.get_active_players())
    with conn.cursor() as cursor:
        for i in range(data.shape[0]):
            print(data.iloc[i][["id", "first_name", "last_name"]])
            cursor.execute("INSERT INTO players (player_id, first_name, last_name) VALUES (%s, %s, %s) ON CONFLICT (player_id) DO NOTHING", (data.iloc[i]["id"], data.iloc[i]["first_name"], data.iloc[i]["last_name"]))
        conn.commit()

def addTeams(conn):
    data = pd.DataFrame(teams.get_teams())
    with conn.cursor() as cursor:
        for i in range(data.shape[0]):
            cursor.execute("INSERT INTO teams (team_id, team_name, abbreviation) VALUES (%s, %s, %s)", (data.iloc[i]["id"], data.iloc[i]["full_name"], data.iloc[i]["abbreviation"]))
        conn.commit()
        print("Teams inserted")

def addLogs(conn):
    with conn.cursor() as cursor:
        cursor.execute("SELECT player_id FROM players")
        player_ids = cursor.fetchall()
        for id in player_ids:
            player_data = playergamelog.PlayerGameLog(player_id = id, season = "2026", season_type_all_star = "Regular Season").get_data_frames()[0]
            for row in range(player_data.shape[0]):
                rowData = player_data.iloc[row]
                cursor.execute("""INSERT INTO player_game_stats (player_id, game_id, min, fgm, fga, fg3m, fg3a, ftm, 
                fta, oreb, dreb, pts, reb, ast, stl, blk, tov, pf, plus_minus) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""", 
                (rowData["Player_ID"], rowData["Game_ID"], rowData["MIN"], rowData["FGM"], rowData["FGA"], rowData["FG3M"], rowData["FG3A"], rowData["FTM"],
                 rowData["FTA"], rowData["OREB"], rowData["DREB"], rowData["PTS"], rowData["REB"], rowData["AST"], rowData["STL"], rowData["BLK"], rowData["TOV"], rowData["PF"], rowData["PLUS_MINUS"]))
            print(id, "done")
            time.sleep(2)
        conn.commit()

def addGames(conn):
    with conn.cursor() as cursor:
        data = leaguegamefinder.LeagueGameFinder(season_nullable="2026-27", season_type_nullable="Regular Season").get_data_frames()[0].sort_values(by="GAME_ID").reset_index()
        for i in range(data.shape[0]//2):
            firstLog = data.iloc[2*i]
            secondLog = data.iloc[2*i + 1]
            matchup = firstLog["MATCHUP"]
            vsIndex = matchup.find("vs.")
            if vsIndex is not -1:
                homeTeam = matchup[:vsIndex].strip()
            else:
                atIndex = matchup.find("@")
                homeTeam = matchup[atIndex+1:].strip()
            if(firstLog["TEAM_ABBREVIATION"]==homeTeam):
                homeTeamId = firstLog["TEAM_ID"]
                homeScore = firstLog["PTS"]
                awayTeamId = secondLog["TEAM_ID"]
                awayScore = secondLog["PTS"]
            else:
                homeTeamId = secondLog["TEAM_ID"]
                homeScore = secondLog["PTS"]
                awayTeamId = firstLog["TEAM_ID"]
                awayScore = firstLog["PTS"]  
            cursor.execute("INSERT INTO games (game_id, game_date, home_id, away_id, home_score, away_score) VALUES (%s, %s, %s, %s, %s, %s)", 
                           (firstLog["GAME_ID"], firstLog["GAME_DATE"], homeTeamId, awayTeamId, homeScore, awayScore))
            print(homeTeam, "game added")
        conn.commit()

def teamDates():
    rsLog = playergamelog.PlayerGameLog(player_id=2544, season=SeasonAll.all, season_type_all_star=SeasonTypeAllStar.regular).player_game_log.get_data_frame()
    poLog = playergamelog.PlayerGameLog(player_id=2544, season=SeasonAll.all, season_type_all_star=SeasonTypeAllStar.playoffs).player_game_log.get_data_frame()
    preLog = playergamelog.PlayerGameLog(player_id=2544, season=SeasonAll.all, season_type_all_star=SeasonTypeAllStar.preseason).player_game_log.get_data_frame()
    df = pd.concat([rsLog,poLog, preLog])
    df["GAME_DATE"] = pd.to_datetime(df["GAME_DATE"])
    df = df.sort_values("GAME_DATE").reset_index(drop=True)
    df["MATCHUP"] = df["MATCHUP"].map(lambda x: x[:3])
    lastGames = df[df["MATCHUP"]!=df["MATCHUP"].shift(-1)]
    firstGames = df[df["MATCHUP"]!=df["MATCHUP"].shift(1)]
    for i in range(len(firstGames)):
        print(firstGames.iloc[i].MATCHUP, firstGames.iloc[i].GAME_DATE, lastGames.iloc[i].GAME_DATE)

def addTeamConnections(conn):
    #MANUALLY do 1642850, THOMAS SORBER. CHECK 1629026, KENRICH WILLIAMS. REVIEW #510, 511. CHECK 1643411, DARIUS ACUFF JR. RESTART @ 511. Ended @ 624.
    last = 623
    counter = 0
    wait = .5 #initial delay for a player's requests is .5 seconds
    historical_teams = [ #compiled with ChatGPT since NBA API lacks an endpoint for this
        (1610612760, "SEA", "Seattle SuperSonics"),
        (1610612740, "NOH", "New Orleans Hornets"),
        (1610612740, "NOK", "New Orleans/Oklahoma City Hornets"),
        (1610612751, "NJN", "New Jersey Nets"),
        (1610612763, "VAN", "Vancouver Grizzlies"),
        (1610612766, "CHA", "Charlotte Bobcats"),
        (1610612766, "CHH", "Charlotte Hornets")]
    season_types = [
        SeasonTypeAllStar.regular,
        SeasonTypeAllStar.playoffs,
        SeasonTypeAllStar.preseason
    ]
    with conn.cursor() as cursor:
        cursor.execute("SELECT player_id FROM players")
        player_ids = cursor.fetchall()
        maxLen = len(player_ids)
        cursor.execute("CREATE TABLE IF NOT EXISTS player_team_history (player_id INTEGER, team_id INTEGER, first_game_date DATE, last_game_date DATE, PRIMARY KEY (player_id, team_id, first_game_date))")
        #convert tuple into a map: {(ABBR) -> (TEAM ID)}
        cursor.execute("SELECT team_id, abbreviation FROM teams")
        teamsTuple = cursor.fetchall()
        teamsMap = {}
        for (team_id, abbr) in teamsTuple:
            teamsMap[abbr] = team_id
        for (team_id, abbr, name) in historical_teams:
            teamsMap[abbr] = team_id
        for (id,) in player_ids:
            if(counter<last):
                counter+=1
                print("Skipping",id,",@",counter)
                continue
            logs = []
            failed = False
            for s_t in season_types: 
                for att in range(4): #4 attempts per type of log, else skip + log
                    try:
                        log = playergamelog.PlayerGameLog(player_id=id, season=SeasonAll.all, season_type_all_star=s_t, timeout=60).player_game_log.get_data_frame()
                        logs.append(log)
                        time.sleep(wait)
                        break
                    except json.decoder.JSONDecodeError:
                            log = playergamelog.PlayerGameLog(player_id=id, season="2026", season_type_all_star=s_t,timeout=60).player_game_log.get_data_frame()
                            logs.append(log)
                            time.sleep(wait)
                            print("Corrected JSONDecodeError for player", id)
                            break
                    except Exception as e:
                        wait = min(wait + .5, 3) #max wait is 3 s, increment wait by .5 if fails
                        print(id, "failed attempt", att+1, "new delay of", wait, "Error:", e)
                        if att == 3:
                           failed = True
                        else: 
                            time.sleep(wait * 2)
                if failed: 
                    break
            if failed:
                print("Skipping", id)
                continue 

            df = pd.concat(logs, ignore_index=True)
            if df.empty:
                continue
            df["GAME_DATE"] = pd.to_datetime(df["GAME_DATE"])
            if id==101108: #CP3's preseason game against the hawks is causing problems.
                df.iloc[-1,4]="NOK"
            df = df.sort_values("GAME_DATE").reset_index(drop=True)
            df["MATCHUP"] = df["MATCHUP"].map(lambda x: x[:3])
            lastGames = df[df["MATCHUP"]!=df["MATCHUP"].shift(-1)]
            firstGames = df[df["MATCHUP"]!=df["MATCHUP"].shift(1)]
            for i in range(len(firstGames)):
                try: 
                    team_id = teamsMap[firstGames.iloc[i]["MATCHUP"]]
                    #print(id, team_id, firstGames.iloc[i].GAME_DATE, lastGames.iloc[i].GAME_DATE)
                    cursor.execute("""INSERT INTO player_team_history (player_id, team_id, first_game_date, last_game_date) VALUES (%s, %s, %s, %s)""", (id, team_id, firstGames.iloc[i].GAME_DATE, lastGames.iloc[i].GAME_DATE))
                except Exception as e:
                    print(id, "has a wrong abbreviation:", firstGames.iloc[i].MATCHUP, e)
                    traceback.print_exc()
            counter+=1
            print(id, "completed,", counter, "/", maxLen)
            if(counter%30==0):
                conn.commit()
                print("changes commited @", id, ", total complete =", counter)
        conn.commit()

def addHistoricalTeams(conn):
    #do this later, duplicate IDs currently. 
    historical_teams = [ #compiled with ChatGPT since NBA API lacks an endpoint for this
    (1610612760, "SEA", "Seattle SuperSonics"),
    (1610612740, "NOH", "New Orleans Hornets"),
    (1610612740, "NOK", "New Orleans/Oklahoma City Hornets"),
    (1610612751, "NJN", "New Jersey Nets"),
    (1610612763, "VAN", "Vancouver Grizzlies"),
    (1610612766, "CHA", "Charlotte Bobcats"),
    (1610612766, "CHH", "Charlotte Hornets")]
    with conn.cursor() as cursor: 
        for (id, abbr, name) in historical_teams:
            cursor.execute("INSERT INTO teams (team_id, team_name, abbreviation) VALUES (%s, %s, %s)", (id, name, abbr))
    conn.commit()

def dailyUpdate(conn, date_from):
    #Update game logs. https://github.com/swar/nba_api/blob/master/docs/nba_api/stats/endpoints/playergamelog.md
    #Update players/check for trades. https://stats.nba.com/js/data/playermovement/NBA_Player_Movement.json?utm_source=chatgpt.com
    #Add games. https://github.com/swar/nba_api/blob/master/docs/nba_api/stats/endpoints/leaguegamelog.md

    print("TEST")

def debug(conn):
    with conn.cursor() as cursor:
        # cursor.execute("SELECT player_id FROM players")
        # player_ids = cursor.fetchall()
        # counter = 0
        # maxLen = len(player_ids)
        # for (player_id,) in player_ids:
        #     print(player_id, ":",counter+1,"/",maxLen)
        #     counter+=1
        # #EXTRACTED: 101108 is the problem
        logs = []
        season_types = [
        SeasonTypeAllStar.regular,
        SeasonTypeAllStar.playoffs,
        SeasonTypeAllStar.preseason
        ]
        try:
            log = playergamelog.PlayerGameLog(player_id=1629026, season=SeasonAll.all, season_type_all_star=season_types[1], timeout=60).player_game_log.get_data_frame()
            print(log) 
        except json.decoder.JSONDecodeError:
            log = playergamelog.PlayerGameLog(player_id=1629026, season="2026", season_type_all_star=season_types[1],timeout=60).player_game_log.get_data_frame()
            print(log) 
        # for s_t in season_types:
        #     log = playergamelog.PlayerGameLog(player_id=1643411, season=SeasonAll.all, season_type_all_star=s_t, timeout=60)
        #     print(log)
            #log = playergamelog.PlayerGameLog(player_id=1643411, season=SeasonAll.all, season_type_all_star=s_t, timeout=60).player_game_log.get_data_frame()
            #logs.append(log)
        #print(logs)
        # df = pd.concat(logs, ignore_index=True)
        # df["GAME_DATE"] = pd.to_datetime(df["GAME_DATE"])
        # df = df.sort_values("GAME_DATE").reset_index(drop=True)
        # df["MATCHUP"] = df["MATCHUP"].map(lambda x: x[:3])
        # lastGames = df[df["MATCHUP"]!=df["MATCHUP"].shift(-1)]
        # firstGames = df[df["MATCHUP"]!=df["MATCHUP"].shift(1)]
        # print(df)

def loadPlayerImages(conn):
    player_ids = []
    counter = 0
    with conn.cursor() as cursor:
        cursor.execute("SELECT player_id FROM players")
        player_ids = cursor.fetchall()
        print("IDS FETCHED", player_ids)
    tot = len(player_ids)
    filepath = "./frontend/public/images/players"
    os.makedirs(filepath, exist_ok=True)
    for (id,) in player_ids:
        endpoint = f"https://cdn.nba.com/headshots/nba/latest/260x190/{id}.png"
        response = requests.get(endpoint,timeout=15)
        if response.status_code == 200:
            with open(f"{filepath}/{id}.png", "wb") as file:
                file.write(response.content)
            counter+=1
            print(id, "completed.",counter,"/",tot,"completed")

initializeDB()
#teamDates()