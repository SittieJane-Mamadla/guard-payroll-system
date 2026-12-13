# storage.py - all database and file work
import os
import sqlite3

FOLDER = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(FOLDER, "guards.db")
REPORT_FILE = os.path.join(FOLDER, "payroll_report.txt")


GUARDS_FILE = os.path.join(FOLDER, "guards.txt")
LOG_FILE = os.path.join(FOLDER, "activity_log.txt")


def write_log(message):
    # Mode "a" adds to the end of the file and keeps the old lines
    with open(LOG_FILE, "a") as file:
        file.write(message + "\n")


def read_guard_lines():
    # Returns (good rows, bad lines) from guards.txt: id,name,post,rate
    good = []
    bad = []
    with open(GUARDS_FILE, "r") as file:
        for line in file:
            parts = line.strip().split(",")
            if len(parts) == 4:
                good.append((parts[1], parts[2], parts[3]))
            elif line.strip():
                bad.append(line.strip())
    return good, bad


def read_report():
    with open(REPORT_FILE, "r") as file:
        return file.read().splitlines()


def run(sql, values=()):
    # Opens the database, runs one command, saves, then closes.
    db = sqlite3.connect(DB_FILE)
    rows = db.execute(sql, values).fetchall()
    db.commit()
    db.close()
    return rows


def setup():
    run("CREATE TABLE IF NOT EXISTS guards (guard_id INTEGER PRIMARY KEY, name TEXT, post TEXT, rate REAL)")
    run("CREATE TABLE IF NOT EXISTS shifts (guard_id INTEGER, date TEXT, time_in TEXT, time_out TEXT)")
    # Change old IDs like 1, 2, 3 into 1001, 1002, 1003
    run("UPDATE shifts SET guard_id = guard_id + 1000 WHERE guard_id < 1000")
    run("UPDATE guards SET guard_id = guard_id + 1000 WHERE guard_id < 1000")
    if not load_guards():
        add_sample_data()


def load_guards():
    guards = []
    for row in run("SELECT guard_id, name, post, rate FROM guards ORDER BY guard_id"):
        guards.append({"guard_id": row[0], "name": row[1], "post": row[2], "rate": row[3]})
    return guards


def load_shifts():
    return run("SELECT guard_id, date, time_in, time_out FROM shifts ORDER BY date")


def save_guard(guard):
    run("INSERT INTO guards VALUES (?, ?, ?, ?)",
        (guard["guard_id"], guard["name"], guard["post"], guard["rate"]))
    write_log(f"Added guard {guard['name']}")


def save_shift(shift):
    run("INSERT INTO shifts VALUES (?, ?, ?, ?)", shift)
    write_log(f"Saved shift of guard {shift[0]} on {shift[1]}")


def update_guard(guard):
    run("UPDATE guards SET name = ?, post = ?, rate = ? WHERE guard_id = ?",
        (guard["name"], guard["post"], guard["rate"], guard["guard_id"]))


def delete_shift(guard_id, date):
    run("DELETE FROM shifts WHERE guard_id = ? AND date = ?", (guard_id, date))


def delete_guard(guard_id):
    run("DELETE FROM shifts WHERE guard_id = ?", (guard_id,))
    run("DELETE FROM guards WHERE guard_id = ?", (guard_id,))


def add_sample_data():
    names = [("Juan Dela Cruz", "Main Gate", 100), ("Maria Santos", "Lobby", 110),
             ("Pedro Reyes", "Parking Area", 95), ("Ana Lopez", "Back Gate", 105)]
    for number, (name, post, rate) in enumerate(names, start=1001):
        save_guard({"guard_id": number, "name": name, "post": post, "rate": rate})
    for shift in [(1001, "2026-11-03", "08:00", "16:00"), (1001, "2026-11-04", "08:00", "18:00"),
                  (1002, "2026-11-03", "08:00", "12:00"), (1003, "2026-11-05", "06:00", "18:00")]:
        save_shift(shift)


def write_report(lines):
    with open(REPORT_FILE, "w") as file:
        file.write("\n".join(lines))