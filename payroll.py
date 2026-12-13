# payroll.py - validation and calculations only
import math
from datetime import datetime

REGULAR_HOURS = 8
OVERTIME_RATE = 1.25
# Simplified sample percentages for this project, not official computations
DEDUCTIONS = {"SSS": 0.05, "PhilHealth": 0.025, "Pag-IBIG": 0.02}


def validate_guard(name, post, rate_text):
    name = name.strip()
    post = post.strip()
    if name == "" or post == "":
        raise ValueError("Name and post are required.")
    if "," in name or "," in post:
        raise ValueError("Name and post must not contain commas.")
    try:
        rate = float(rate_text)
    except ValueError:
        raise ValueError("Hourly rate must be a number.")
    if not math.isfinite(rate) or rate <= 0:
        raise ValueError("Hourly rate must be greater than 0.")
    return (name, post, rate)


def next_guard_id(guards):
    biggest = 1000  # the first guard ID is 1001
    for guard in guards:
        if guard["guard_id"] > biggest:
            biggest = guard["guard_id"]
    return biggest + 1


def find_guard(guards, guard_id):
    for guard in guards:
        if guard["guard_id"] == guard_id:
            return guard
    return None


def time_to_hours(text):
    if (len(text) != 5 or text[2] != ":"
            or not text[:2].isdigit() or not text[3:].isdigit()):
        raise ValueError("Time must be in HH:MM format, like 08:30.")
    hour = int(text[:2])
    minute = int(text[3:])
    if hour > 23 or minute > 59:
        raise ValueError("Time must be between 00:00 and 23:59.")
    return hour + minute / 60


def check_date(text):
    try:
        datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        raise ValueError("That date does not exist. Use YYYY-MM-DD.")


def calculate_hours(time_in, time_out):
    start = time_to_hours(time_in)
    end = time_to_hours(time_out)
    if end <= start:
        raise ValueError("Time out must be later than time in.")
    return end - start


def split_hours(hours):
    # returns (regular, overtime)
    regular = min(hours, REGULAR_HOURS)
    return (regular, hours - regular)


def validate_shift(guards, shifts, guard_id, date, time_in, time_out):
    time_in = time_in.strip()
    time_out = time_out.strip()
    if find_guard(guards, guard_id) is None:
        raise ValueError("Please choose a guard.")
    check_date(date)
    calculate_hours(time_in, time_out)
    for shift in shifts:
        if shift[0] == guard_id and shift[1] == date:
            raise ValueError("This guard already has a shift on that date.")
    return (guard_id, date, time_in, time_out)


def compute_pay(guard, shifts):
    # Totals for one guard, returned as a dictionary
    total = {"shifts": 0, "hours": 0, "gross": 0}
    for guard_id, date, time_in, time_out in shifts:
        if guard_id == guard["guard_id"]:
            hours = calculate_hours(time_in, time_out)
            regular, overtime = split_hours(hours)
            total["shifts"] += 1
            total["hours"] += hours
            total["gross"] += (regular + overtime * OVERTIME_RATE) * guard["rate"]
    total["deductions"] = {}
    for name, percent in DEDUCTIONS.items():
        total["deductions"][name] = round(total["gross"] * percent, 2)
    total["deducted"] = sum(total["deductions"].values())
    total["net"] = total["gross"] - total["deducted"]
    return total


def build_payslip(guard, shifts, start, end):
    total = compute_pay(guard, shifts)
    lines = ["PAYSLIP", f"Period: {start} to {end}",
             f"Guard ID: {guard['guard_id']}",
             f"Name: {guard['name']}", f"Post: {guard['post']}",
             f"Rate per hour: {guard['rate']:.2f}", "-" * 34,
             f"{'Date':<12}{'In':<7}{'Out':<7}{'Hours':>8}"]
    for guard_id, date, time_in, time_out in shifts:
        if guard_id == guard["guard_id"]:
            hours = calculate_hours(time_in, time_out)
            lines.append(f"{date:<12}{time_in:<7}{time_out:<7}{hours:>8.2f}")
    lines += ["-" * 34,
             f"{'Total hours':<20}{total['hours']:>14.2f}",
             f"{'Gross pay':<20}{total['gross']:>14.2f}"]
    for name, amount in total["deductions"].items():
        lines.append(f"{'Less ' + name:<20}{amount:>14.2f}")
    lines.append("-" * 34)
    lines.append(f"{'NET PAY':<20}{total['net']:>14.2f}")
    lines += ["", "", "Prepared by: _____________________", "",
              "Received by: _____________________"]
    return lines


def build_report_lines(guards, shifts, start, end):
    line = "-" * 68
    lines = ["PAYROLL SUMMARY", f"Period: {start} to {end}", line,
             f"{'Guard':<20}{'Shifts':>7}{'Hours':>8}{'Gross':>11}{'Deduct':>11}{'Net':>11}", line]
    count = hours = gross = net = 0
    for guard in guards:
        t = compute_pay(guard, shifts)
        if t["shifts"] > 0:
            lines.append(f"{guard['name'][:19]:<20}{t['shifts']:>7}{t['hours']:>8.2f}"
                         f"{t['gross']:>11.2f}{t['deducted']:>11.2f}{t['net']:>11.2f}")
            count += t["shifts"]
            hours += t["hours"]
            gross += t["gross"]
            net += t["net"]
    lines += [line, f"Total shifts: {count}", f"Total hours: {hours:.2f}",
              f"Total gross pay: {gross:.2f}", f"Total net pay: {net:.2f}"]
    return lines