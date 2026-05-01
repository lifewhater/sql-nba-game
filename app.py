import kagglehub, sqlite3
import pandas as pd 
"""
Make sure to have python installed and create a virtual env:
    python -m venv .venv 
    activate it on Windows: .venv\Scripts\activate
    Mac: idk?
    run:
        pip install -r requirements.txt
        and all good to go after
If you get issues regarding the "pylance module", open command palette and type "Python: Select Interpreter" 
and choose the `python.exe` from the .venv file 

To get the schema and output of the db:
    `sqlite3 nba.db .dump > db.sql`

To get the query the data:
- Open terminal in the root directory
- In the terminal, type sqlite3
- .open nba.db
- SELECT NICKNAME FROM teams;  <- don't forget semicolon
- or any data
"""

path = kagglehub.dataset_download("nathanlauga/nba-games") 
teams_df = pd.read_csv(f"{path}/teams.csv")
con = sqlite3.connect("nba.db")
cur = con.cursor()

# Automatically converts the csv to sql
teams_df.to_sql("teams", con, if_exists="replace", index=False)

con.close()