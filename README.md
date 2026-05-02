# NBA Player Efficiency
CSCI 126 Semester Project: Database is built around the NBA Games dataset from Kaggle and took the messy  NBA game/player data and cleaned and graphed it for better insight about player performance and efficiency.

### Charts Includes:
1. Top Scorers
2. Average Points per Game Trend
3. Home Court Advantage
4. Assist to Turnover Ratio
5. Conference Comparison
6. Stats Correlation

---


---

## Setup

Make sure Python is installed, then create a virtual environment:

```bash
python -m venv .venv
```

Activate it:

```bash
# Windows
.venv\Scripts\activate

# Mac/Linux
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

## Run

```bash
python app.py
```

This downloads the dataset from Kaggle and loads it into `nba.db`.

---

## Query the Database

Open a terminal in the project root:

```bash
sqlite3
.open nba.db
SELECT NICKNAME FROM teams;
```

Don't forget the semicolon at the end of every SQL statement.

---

## Dataset

[NBA Games -- nathanlauga](https://www.kaggle.com/datasets/nathanlauga/nba-games)

---

## Requirements

- Python 3.9+
- kagglehub
- pandas
