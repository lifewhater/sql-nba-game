# NBA Salary vs. Wins
CSCI 126 Semester Project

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
python main.py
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
