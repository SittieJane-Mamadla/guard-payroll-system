# Main.py - the window (run this file)
import calendar
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, timedelta

import payroll
import storage

PERIOD_DAYS = {"Weekly": 7, "Bi-Weekly": 14, "Monthly": 30}
TIMES = [f"{h:02d}:{m}" for h in range(24) for m in ("00", "30")]


class DatePicker(ttk.Frame):
    # Three drop-down lists: month, day, year
    def __init__(self, parent, start, on_change=None):
        super().__init__(parent)
        self.on_change = on_change
        self.month = ttk.Combobox(self, values=list(calendar.month_name)[1:], width=10, state="readonly")
        self.day = ttk.Combobox(self, width=3, state="readonly")
        self.year = ttk.Combobox(self, values=list(range(2020, 2036)), width=5, state="readonly")
        for box in (self.month, self.day, self.year):
            box.pack(side="left", padx=1)
            box.bind("<<ComboboxSelected>>", self.changed)
        self.set(start)

    def set(self, value):
        self.month.current(value.month - 1)
        self.year.set(value.year)
        self.day.set(value.day)
        self.fix_days()

    def fix_days(self):
        # Only show days that exist in the chosen month
        last = calendar.monthrange(int(self.year.get()), self.month.current() + 1)[1]
        self.day["values"] = list(range(1, last + 1))
        if int(self.day.get()) > last:
            self.day.set(last)

    def changed(self, event):
        self.fix_days()
        if self.on_change:
            self.on_change()

    def get(self):
        return date(int(self.year.get()), self.month.current() + 1, int(self.day.get()))


def make_table(parent, columns, height):
    frame = ttk.Frame(parent)
    table = ttk.Treeview(frame, columns=columns, show="headings", height=height)
    for column in columns:
        table.heading(column, text=column)
        table.column(column, width=85, anchor="center")
    bar = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
    table.configure(yscrollcommand=bar.set)
    table.pack(side="left", fill="both", expand=True)
    bar.pack(side="right", fill="y")
    return frame, table


def current_guard():
    guards = storage.load_guards()
    if employee.current() < 0:
        return None
    return guards[employee.current()]


def period():
    end = period_end.get()
    start = end - timedelta(days=PERIOD_DAYS[frequency.get()] - 1)
    return str(start), str(end)


def period_shifts():
    start, end = period()
    return [s for s in storage.load_shifts() if start <= s[1] <= end]


def load_employees(index=0):
    guards = storage.load_guards()
    employee["values"] = [f"{g['guard_id']} - {g['name']}" for g in guards]
    if guards:
        employee.current(index)
    else:
        employee.set("")
    refresh()


def refresh(event=None):
    daily.delete(*daily.get_children())
    details.delete(*details.get_children())
    guard = current_guard()
    preview.config(state="normal")
    preview.delete("1.0", "end")
    if guard:
        preview.insert("1.0", "\n".join(payroll.build_payslip(guard, period_shifts(), *period())))
    preview.config(state="disabled")
    name_text.set(guard["name"] if guard else "")
    post_text.set(guard["post"] if guard else "")
    rate_text.set(f"{guard['rate']:.2f}" if guard else "")
    if guard is None:
        for box in totals.values():
            box.set("")
        return
    shifts = period_shifts()
    for guard_id, day, time_in, time_out in shifts:
        if guard_id != guard["guard_id"]:
            continue
        hours = payroll.calculate_hours(time_in, time_out)
        regular, overtime = payroll.split_hours(hours)
        daily.insert("", "end", values=(day, f"{hours:.2f}", f"{regular:.2f}", f"{overtime:.2f}"))
        rows = [("Regular", regular, guard["rate"])]
        if overtime > 0:
            rows.append(("Overtime", overtime, guard["rate"] * payroll.OVERTIME_RATE))
        for kind, amount, rate in rows:
            details.insert("", "end", values=(day, time_in, time_out, kind,
                           f"{amount:.2f}", f"{rate:.2f}", f"{amount * rate:.2f}"))
    total = payroll.compute_pay(guard, shifts)
    totals["Shifts"].set(total["shifts"])
    totals["Hours"].set(f"{total['hours']:.2f}")
    totals["Gross Pay"].set(f"{total['gross']:.2f}")
    totals["Deductions"].set(f"{total['deducted']:.2f}")
    totals["Net Pay"].set(f"{total['net']:.2f}")
    status.set(f"Ready   |   Pay period: {period()[0]} to {period()[1]}")


def add_guard():
    guard_window()


def edit_guard():
    guard = current_guard()
    if guard:
        guard_window(guard)


def guard_window(old=None):
    window = tk.Toplevel(root)
    window.title("Edit Guard" if old else "Add Guard")
    entries = []
    for row, label in enumerate(["Name", "Post", "Hourly rate"]):
        ttk.Label(window, text=label).grid(row=row, column=0, padx=8, pady=4, sticky="w")
        entry = ttk.Entry(window, width=28)
        entry.grid(row=row, column=1, padx=8, pady=4)
        entries.append(entry)
    if old:
        for entry, key in zip(entries, ["name", "post", "rate"]):
            entry.insert(0, old[key])

    def save():
        try:
            name, post, rate = payroll.validate_guard(*[e.get() for e in entries])
        except ValueError as error:
            messagebox.showerror("Error", str(error), parent=window)
            return
        guards = storage.load_guards()
        guard = {"guard_id": old["guard_id"] if old else payroll.next_guard_id(guards),
                 "name": name, "post": post, "rate": rate}
        if old:
            storage.update_guard(guard)
            index = employee.current()
        else:
            storage.save_guard(guard)
            index = len(guards)
        window.destroy()
        load_employees(index)

    ttk.Button(window, text="Save", command=save).grid(row=3, column=1, pady=8, sticky="e")
    window.grab_set()


def add_shift():
    guard = current_guard()
    try:
        shift = payroll.validate_shift(
            storage.load_guards(), storage.load_shifts(),
            guard["guard_id"] if guard else None,
            str(shift_date.get()), time_in.get(), time_out.get())
    except ValueError as error:
        messagebox.showerror("Error", str(error))
        return
    storage.save_shift(shift)
    start, end = period()
    if not start <= shift[1] <= end:
        period_end.set(shift_date.get())  # move the period so the new shift shows
    refresh()


def selected_date():
    selected = details.selection()
    if not selected:
        messagebox.showinfo("Shift", "Click a row in the bottom table first.")
        return None
    return details.item(selected[0])["values"][0]


def fill_form(event=None):
    # Clicking a row copies that shift into the New shift boxes
    selected = details.selection()
    if selected:
        values = details.item(selected[0])["values"]
        shift_date.set(date.fromisoformat(values[0]))
        time_in.set(values[1])
        time_out.set(values[2])


def update_shift():
    old_date = selected_date()
    if old_date is None:
        return
    guard_id = current_guard()["guard_id"]
    others = [s for s in storage.load_shifts() if not (s[0] == guard_id and s[1] == old_date)]
    try:
        shift = payroll.validate_shift(storage.load_guards(), others, guard_id,
                                       str(shift_date.get()), time_in.get(), time_out.get())
    except ValueError as error:
        messagebox.showerror("Error", str(error))
        return
    storage.delete_shift(guard_id, old_date)
    storage.save_shift(shift)
    start, end = period()
    if not start <= shift[1] <= end:
        period_end.set(shift_date.get())
    refresh()


def delete_shift():
    day = selected_date()
    if day and messagebox.askyesno("Delete", f"Delete the shift on {day}?"):
        storage.delete_shift(current_guard()["guard_id"], day)
        refresh()


def delete_guard():
    guard = current_guard()
    if guard and messagebox.askyesno("Delete", f"Delete {guard['name']} and all their shifts?"):
        storage.delete_guard(guard["guard_id"])
        load_employees()


def import_guards():
    try:
        rows, bad = storage.read_guard_lines()
    except FileNotFoundError:
        messagebox.showerror("Error", "guards.txt was not found in the program folder.")
        return
    added = 0
    skipped = len(bad)
    for row in rows:
        try:
            name, post, rate = payroll.validate_guard(*row)
        except ValueError:
            skipped += 1
            continue
        guards = storage.load_guards()
        if any(g["name"] == name for g in guards):
            skipped += 1
            continue
        storage.save_guard({"guard_id": payroll.next_guard_id(guards),
                            "name": name, "post": post, "rate": rate})
        added += 1
    load_employees()
    messagebox.showinfo("Import", f"Added: {added}\nSkipped (bad or duplicate): {skipped}")


def open_report():
    try:
        show_text("Saved Report", storage.read_report())
    except FileNotFoundError:
        messagebox.showerror("Error", "No saved report yet. Use Export Report first.")


def all_guards():
    lines = [f"{'ID':<6}{'Name':<24}{'Post':<18}{'Rate':>8}", "-" * 56]
    for g in storage.load_guards():
        lines.append(f"{g['guard_id']:<6}{g['name']:<24}{g['post']:<18}{g['rate']:>8.2f}")
    show_text("All Guards", lines)


def all_shifts():
    guards = storage.load_guards()
    lines = [f"{'No.':<5}{'ID':<6}{'Name':<22}{'Date':<12}{'In':<7}{'Out':<7}", "-" * 59]
    for number, (guard_id, day, start, end) in enumerate(storage.load_shifts(), start=1):
        name = payroll.find_guard(guards, guard_id)["name"]
        lines.append(f"{number:<5}{guard_id:<6}{name[:21]:<22}{day:<12}{start:<7}{end:<7}")
    show_text("All Shifts", lines)


def show_text(title, lines):
    window = tk.Toplevel(root)
    window.title(title)
    box = tk.Text(window, font=("Courier New", 10), width=72, height=20)
    box.insert("1.0", "\n".join(lines))
    box.config(state="disabled")
    box.pack(padx=8, pady=8)


def show_payslip():
    guard = current_guard()
    if guard:
        show_text("Payslip", payroll.build_payslip(guard, period_shifts(), *period()))


def summary_lines():
    return payroll.build_report_lines(storage.load_guards(), period_shifts(), *period())


def export_report():
    storage.write_report(summary_lines())
    messagebox.showinfo("Exported", "Saved to " + storage.REPORT_FILE)


storage.setup()
root = tk.Tk()
root.title("Security Guard Attendance and Salary System")

menu = tk.Menu(root)
for title, items in [
        ("File", [("Add Guard", add_guard), ("Edit Guard", edit_guard), ("Delete Guard", delete_guard), ("Import Guards", import_guards), ("Exit", root.destroy)]),
        ("Process", [("Add Shift", add_shift), ("Update Shift", update_shift), ("Delete Shift", delete_shift), ("Export Report", export_report)]),
        ("View", [("All Guards", all_guards), ("All Shifts", all_shifts), ("Payslip", show_payslip), ("Saved Report", open_report), ("Payroll Summary", lambda: show_text("Summary", summary_lines()))])]:
    sub = tk.Menu(menu, tearoff=0)
    for label, command in items:
        sub.add_command(label=label, command=command)
    menu.add_cascade(label=title, menu=sub)
root.config(menu=menu)

# ----- right side: printable guard details -----
side = ttk.LabelFrame(root, text="Guard Details (print view)", padding=8)
side.pack(side="right", fill="y", padx=(0, 8), pady=8)
preview = tk.Text(side, width=36, font=("Courier New", 10), bg="white", fg="black",
                  padx=12, pady=12, state="disabled")
preview.pack(fill="y", expand=True)

# ----- top left: employee details -----
top = ttk.Frame(root, padding=8)
top.pack(fill="x")
info = ttk.Frame(top)
info.pack(side="left", anchor="n")

for row, label in enumerate(["Employee", "Period ending", "Name", "Post", "Hourly rate", "Pay frequency"]):
    ttk.Label(info, text=label + ":").grid(row=row, column=0, sticky="w", pady=2)

employee = ttk.Combobox(info, state="readonly", width=30)
employee.bind("<<ComboboxSelected>>", refresh)
employee.grid(row=0, column=1, sticky="w")
saved = storage.load_shifts()
latest = date.fromisoformat(saved[-1][1]) if saved else date.today()
period_end = DatePicker(info, latest, refresh)
period_end.grid(row=1, column=1, sticky="w")
name_text, post_text, rate_text = tk.StringVar(), tk.StringVar(), tk.StringVar()
for row, variable in enumerate([name_text, post_text, rate_text], start=2):
    ttk.Entry(info, textvariable=variable, state="readonly", width=33).grid(row=row, column=1, sticky="w")
frequency = ttk.Combobox(info, values=list(PERIOD_DAYS), state="readonly", width=12)
frequency.set("Bi-Weekly")
frequency.bind("<<ComboboxSelected>>", refresh)
frequency.grid(row=5, column=1, sticky="w")

# ----- top right: daily hours -----
daily_frame, daily = make_table(top, ["Date", "Daily Hours", "Regular", "Overtime"], 7)
daily_frame.pack(side="right", fill="both", expand=True, padx=(12, 0))

# ----- new shift -----
entry_box = ttk.LabelFrame(root, text="New shift", padding=6)
entry_box.pack(fill="x", padx=8)
shift_date = DatePicker(entry_box, date.today())
shift_date.pack(side="left")
ttk.Label(entry_box, text="  Time in:").pack(side="left")
time_in = ttk.Combobox(entry_box, values=TIMES, width=6)
time_in.set("08:00")
time_in.pack(side="left")
ttk.Label(entry_box, text="  Time out:").pack(side="left")
time_out = ttk.Combobox(entry_box, values=TIMES, width=6)
time_out.set("16:00")
time_out.pack(side="left")
ttk.Button(entry_box, text="Add Shift", command=add_shift).pack(side="left", padx=8)
ttk.Button(entry_box, text="Update Shift", command=update_shift).pack(side="left")
ttk.Button(entry_box, text="Delete Shift", command=delete_shift).pack(side="left", padx=8)

# ----- middle: pay details -----
details_frame, details = make_table(root, ["Date", "Time In", "Time Out", "Pay Type", "Hours", "Rate", "Pay"], 8)
details.bind("<<TreeviewSelect>>", fill_form)
details_frame.pack(fill="both", expand=True, padx=8, pady=8)

# ----- bottom: totals and status bar -----
bottom = ttk.Frame(root, padding=(8, 0, 8, 8))
bottom.pack(fill="x")
totals = {}
for column, label in enumerate(["Shifts", "Hours", "Gross Pay", "Deductions", "Net Pay"]):
    totals[label] = tk.StringVar()
    ttk.Label(bottom, text=label + ":").grid(row=0, column=column, sticky="w", padx=4)
    ttk.Entry(bottom, textvariable=totals[label], state="readonly", width=15).grid(row=1, column=column, padx=4)

status = tk.StringVar(value="Ready")
ttk.Label(root, textvariable=status, relief="sunken", padding=3).pack(fill="x", side="bottom")

load_employees()
root.mainloop()