# CS 26 Exam – Technical Documentation

**Student:** Sittie Jane Mamadla
**Program:** Security Guard Attendance and Salary System (Guard Management and Payroll)
**Status of project:** Working graphical version.

---

## A. Program Title and Overview

**Program name:** Security Guard Attendance and Salary System (Tkinter desktop program)

**Intended users:** A security agency administrator or payroll clerk who needs to keep a list of guards, record each guard's shifts, and produce payslips and a payroll summary.

**Main purpose:** The program stores guard details (name, post, hourly rate), records shifts (date, time in, time out), validates the input, computes regular and overtime hours, gross pay, deductions and net pay, and shows payslips and a payroll summary.

The program runs as a window (`python Main.py`). Records are saved in an SQLite database, and text files are used for importing guards, saving reports and keeping an activity log.

---

## B. Problem Description

Security agencies track guard attendance and salary by hand or in notebooks. This causes mistakes: wrong hour counts, missing shifts, and slow payroll computation. The program records the data once, validates it, and computes the pay automatically and consistently.

### Inputs
- Guard details: name, post, hourly rate
- Shift details: guard (chosen from a list), date (month, day and year drop-downs), time in and time out (`HH:MM`)
- Pay period ending date and pay frequency (Weekly, Bi-Weekly, Monthly)
- Menu and button clicks
- Optional `guards.txt` file to import guards

### Processing
- Validate all input
- Generate the next guard ID, starting at 1001
- Compute hours worked (`time out - time in`), split into regular and overtime
- Compute gross pay, deductions and net pay
- Add up shifts, hours and pay for the selected period

### Outputs
- Daily hours table, pay details table and total boxes
- Guard Details panel (printable-looking payslip; there is no print button)
- All Guards, All Shifts, Payslip and Payroll Summary windows
- Error and information pop-ups
- `payroll_report.txt` and `activity_log.txt`

---

## C. Program Objectives

| # | Objective | Status |
|---|---|---|
| 1 | Store guard details (name, post, hourly rate) in a database. | **Done** |
| 2 | Record and validate each guard's shift date, time in, and time out. | **Done** |
| 3 | Calculate hours worked, separating regular and overtime hours. | **Done** |
| 4 | Compute each guard's gross pay, deductions, and net pay. | **Done** |
| 5 | Display payslips and a payroll summary in a graphical interface. | **Done** |

---

## D. Program Requirements and Features

### Implemented features
- Tkinter window with a menu bar (File, Process, View)
- Add, edit and delete guards, with automatic ID numbering
- Add, update and delete shifts
- Drop-down lists for dates that only offer days that exist in the month
- View all guards and all shifts (with guard names)
- First 8 hours are regular; extra hours are overtime, paid at 1.25 times the rate
- Deductions stored in a dictionary, and net pay
- Payslip and payroll summary
- Import guards from a text file, export the report, open the saved report
- Sample data is added when there are no guards
- Data persists between runs (SQLite database)

### Assumptions and limitations
- A shift cannot cross midnight.
- A guard can have only one shift per date.
- Names and posts cannot contain commas, because `guards.txt` uses commas to separate fields.
- Deductions are simplified percentages of gross pay (SSS 5%, PhilHealth 2.5%, Pag-IBIG 2%). Salary brackets, minimums, maximums and withholding tax are not included.
- Past shifts are computed with the guard's current hourly rate.
- Monthly pay frequency means the 30 days ending on the chosen date.

---

## E. Program Structure and Modules

```
project_folder/
├── Main.py            (window and user interaction)
├── payroll.py         (validation and calculations)
├── storage.py         (database and files)
├── guards.db          (created automatically)
├── activity_log.txt   (created automatically)
├── payroll_report.txt (created by Export Report)
└── guards.txt         (optional, made by the user for importing)
```

| File | Purpose |
|---|---|
| `Main.py` | Builds the window, reads what the user chooses, and calls the other modules. |
| `payroll.py` | Checks input and does calculations. It never reads or writes files. |
| `storage.py` | Does all database and file work. |

**How the modules work together:** `Main.py` imports `payroll` and `storage`. `Main.py` is the only file that talks to the user, `payroll.py` decides what is valid and computes results, and `storage.py` is the only file that touches the disk.

```python
import payroll
import storage
```

---

## F. Data Structures and Database

### List
`load_guards()` builds a list of guards. A list fits because the number of guards grows and the program loops through them in order. Payslip and report text are also lists of lines.

### Tuple
A shift is a tuple: `(guard_id, date, time_in, time_out)`. A shift has a fixed set of four values that should not be changed accidentally.

```python
(1001, "2026-11-03", "08:00", "16:00")
```

### Dictionary
Each guard is a dictionary, so details are read by name. The deductions are also a dictionary.

```python
guard = {"guard_id": 1001, "name": "Juan Dela Cruz", "post": "Main Gate", "rate": 100.0}
DEDUCTIONS = {"SSS": 0.05, "PhilHealth": 0.025, "Pag-IBIG": 0.02}
```

### Database (SQLite)

| Table | Columns |
|---|---|
| `guards` | `guard_id` (primary key), `name`, `post`, `rate` |
| `shifts` | `guard_id`, `date`, `time_in`, `time_out` |

Values are passed with `?` placeholders instead of being joined into the SQL text.

---

## G. Functions

### `payroll.py`

| Function | Returns | Purpose |
|---|---|---|
| `validate_guard` | tuple `(name, post, rate)` | Validates guard input. |
| `next_guard_id` | int | Biggest ID plus one (first is 1001). |
| `find_guard` | dictionary or `None` | Finds a guard by ID. |
| `time_to_hours` | float | Converts `"08:30"` to `8.5`. |
| `check_date` | nothing | Rejects dates that do not exist. |
| `calculate_hours` | float | Hours in one shift. |
| `split_hours` | tuple `(regular, overtime)` | Splits hours at 8. |
| `validate_shift` | tuple | Validates all shift input. |
| `compute_pay` | dictionary | Shifts, hours, gross, deductions and net for one guard. |
| `build_payslip` | list | Payslip text. |
| `build_report_lines` | list | Payroll summary text. |

### `storage.py`

| Function | Purpose |
|---|---|
| `run`, `setup` | Run SQL; create tables and sample data. |
| `load_guards`, `load_shifts` | Read records. |
| `save_guard`, `save_shift`, `update_guard` | Add or change records. |
| `delete_guard`, `delete_shift` | Remove records. |
| `write_log`, `write_report` | Write text files. |
| `read_guard_lines`, `read_report` | Read text files. |

### Code excerpt 1: regular and overtime hours

```python
def split_hours(hours):
    # returns (regular, overtime)
    regular = min(hours, REGULAR_HOURS)
    return (regular, hours - regular)
```

`min` keeps the regular hours at 8 or less, and whatever is left is overtime. A 10-hour shift gives 8 regular and 2 overtime.

### Code excerpt 2: generating the next guard ID

```python
def next_guard_id(guards):
    biggest = 1000  # the first guard ID is 1001
    for guard in guards:
        if guard["guard_id"] > biggest:
            biggest = guard["guard_id"]
    return biggest + 1
```

### Code excerpt 3: formatting with f-strings

```python
lines.append(f"{g['guard_id']:<6}{g['name']:<24}{g['post']:<18}{g['rate']:>8.2f}")
```

`:<6` left-aligns in 6 characters, `:>8` right-aligns in 8, and `.2f` shows 2 decimal places, so the columns line up.

---

## H. File Handling

| File | Format | Mode | Used by |
|---|---|---|---|
| `guards.txt` | `id,name,post,rate` | `"r"` | `read_guard_lines` (File > Import Guards) |
| `payroll_report.txt` | Formatted text | `"w"` and `"r"` | `write_report`, `read_report` |
| `activity_log.txt` | One message per line | `"a"` | `write_log` |

**Modes:** Append (`"a"`) keeps old lines and creates the file if it is missing. Write (`"w"`) replaces the old report. Read (`"r"`) needs the file to exist.

**`with open(...)`:** closes the file automatically when the block ends.

```python
with open(LOG_FILE, "a") as file:
    file.write(message + "\n")
```

**Absent file:** reading a missing `guards.txt` or report raises `FileNotFoundError`, which `Main.py` catches and shows as a pop-up.

**Malformed lines:** during import, lines without 4 parts, invalid values and duplicate names are skipped and counted. The ID in the file is ignored and a new one is given.

---

## I. Error Handling

`payroll.py` raises `ValueError` with a clear message. `Main.py` catches it with `try/except` and shows a pop-up, so the program keeps running.

| Situation | Where handled |
|---|---|
| Empty name or post, comma, rate not a number or not above 0 | `validate_guard` |
| No guard chosen, or a second shift on the same date | `validate_shift` |
| Date that does not exist | `check_date` |
| Wrong time format, impossible time, time out not later than time in | `time_to_hours`, `calculate_hours` |
| No row selected before update or delete | `selected_date` |
| Missing `guards.txt` or report | `except FileNotFoundError` in `Main.py` |

Only expected errors are caught, so real bugs still show a traceback.

---

## J. Testing, Debugging, and Results

### Function tests (run on the current `payroll.py` and `storage.py`)

| ID | Scenario | Actual result | Status |
|---|---|---|---|
| T1 | Valid guard | `('Ana Cruz', 'Lobby', 105.0)` | Pass |
| T2 | 08:00–16:00; split 10 hours | 8.0 hours; 8 regular, 2 overtime | Pass |
| T3 | 00:00–23:59 | about 23.98 hours | Pass |
| T4 | Time out equals time in | `ValueError` | Pass |
| T5 | Comma in name | `ValueError` | Pass |
| T6 | Rate `abc`, `0`, `nan` | `ValueError` for each | Pass |
| T7 | Times `8:00`, `25:00`, `-1:00` | `ValueError` for each | Pass |
| T8 | Unknown or missing guard | `ValueError` | Pass |
| T9 | Dates `11-03-2026`, `2026-13-01`, `2026-02-31` | `ValueError` for each | Pass |
| T10 | Missing `guards.txt` | `FileNotFoundError` raised for `Main.py` to catch | Pass |
| T11 | One good and one bad line | 1 good row, 1 bad line | Pass |
| T12 | `setup()` run twice | Still 4 guards and 4 shifts | Pass |
| T13 | Second shift on the same date | `ValueError` | Pass |
| T14 | Summary of sample data, 2026-10-23 to 2026-11-05 | 34.00 hours, gross 3525.00, net 3190.12 | Pass |

### Window tests (run by hand)

| ID | Scenario | Actual result | Status |
|---|---|---|---|
| TC01 | Sample payslip for Juan | 18.00 hours, gross 1850.00, net 1674.25 | Pass |
| TC02 | Add guard Anna Cruz, Lobby, 105 | Saved with ID 1005 | Pass |
| TC03 | Comma in name | Comma error shown | Pass |
| TC04 | Rate `10yu` | Rate must be a number | Pass |
| TC05 | Rate `0` | Rate must be greater than 0 | Pass |
| TC06 | December 13, 08:00–18:30 | 8 regular, 2.5 overtime, gross 1112.50, net 1006.82 | Pass |
| TC07 | Same date again | Duplicate shift error | Pass |
| TC08 | 16:00–08:00 | Time out must be later than time in | Pass |
| TC09 | Time in `8:00` | HH:MM format error | Pass |
| TC10 | February 2026 day list | Stops at 28 | Pass |
| TC11 | Update shift to 08:00–16:00 | 8 hours, gross 800.00, net 724.00 | Pass |
| TC12 | Delete shift | Row removed, totals 0 | Pass |
| TC13 | Change Juan's post to Park | Post shows Park | Pass |
| TC14 | Import with no `guards.txt` | Not found pop-up | Pass |
| TC15 | Import one good and one bad line | Added 1, skipped 1 | Pass |
| TC16 | Export and open report (sample shifts) | 34.00 hours, gross 3525.00, net 3190.12 | Pass |
| TC17 | Saved data | Changed post and shifts still there | Pass |
| TC18 | Delete guard Anna Cruz | Removed from the list | Pass |

### Debugging observations
- **Impossible dates:** the console version accepted `2026-02-31` because it only checked that the day was 1–31. It was fixed with `datetime.strptime`, and T9 confirms it.
- **Shift count:** the old report counted skipped shifts. The summary now counts only the shifts it lists.
- **Empty import file:** the first import showed 0 added and 0 skipped because `guards.txt` was empty. After adding the two lines and saving, TC15 passed.
- **Old report:** View > Saved Report shows the last exported file, so the report must be exported again after records change.
- **Append mode:** renaming `activity_log.txt` did not cause an error, because mode `"a"` creates a new file. `FileNotFoundError` only appears when reading.

---

## K. Conclusion

**What the program achieves:** It meets the five objectives: guard details are stored in a database, shifts are validated, hours are split into regular and overtime, gross pay, deductions and net pay are computed, and payslips and a payroll summary are shown in a graphical interface.

**Limitations:** Shifts cannot cross midnight, deductions are simplified, and past shifts use the current hourly rate.

**Possible improvements:**
1. Use official contribution tables and withholding tax.
2. Support night shifts that cross midnight.
3. Add a print button.

---

## L. References

- Python documentation: `open()`, `int()`, `float()` and exceptions, https://docs.python.org/3/
- Python documentation: `datetime.strptime`, https://docs.python.org/3/library/datetime.html
- Python documentation: `sqlite3`, https://docs.python.org/3/library/sqlite3.html
- Python documentation: `tkinter`, https://docs.python.org/3/library/tkinter.html
- GeeksforGeeks, "File Handling in Python", https://www.geeksforgeeks.org/python/file-handling-python/
- Towards Data Science, "Formatting strings and numbers in python", https://towardsdatascience.com/formatting-strings-and-numbers-in-python-16a326a5d5b3/
- AI assistance: I used Claude (Anthropic) for this project. It explained my console program and pointed out its weak points. It helped and guided me throughout making the graphical version, including the Tkinter window, the SQLite storage and the new pay calculations, and helped write this report. I ran and tested the program in the window.
