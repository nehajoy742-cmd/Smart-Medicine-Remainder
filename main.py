import sqlite3
from datetime import datetime

conn = sqlite3.connect("medicine_reminder.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password TEXT,
    email TEXT,
    phone TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS reminders (
    id INTEGER PRIMARY KEY,
    username TEXT,
    medicine TEXT,
    dosage TEXT,
    time TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS admin (
    username TEXT PRIMARY KEY,
    password TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS medicine_stock (
    id INTEGER PRIMARY KEY,
    username TEXT,
    medicine TEXT,
    quantity INTEGER,
    expiry_date TEXT
)
""")
conn.commit()


cur.execute("SELECT * FROM admin WHERE username='admin'")
if not cur.fetchone():
    cur.execute("INSERT INTO admin (username, password) VALUES (?, ?)", ("admin", "1947"))
    conn.commit()
    print(" Default admin created (username: admin, password: 1947)")

def get_smallest_available_id():
    cur.execute("SELECT id FROM reminders ORDER BY id ASC")
    ids = [row[0] for row in cur.fetchall()]
    new_id = 1
    for i in ids:
        if i == new_id:
            new_id += 1
        else:
            break
    return new_id

def add_medicine_stock(username):
    while True:
        med = input(" Medicine Name: ").strip()
        qty = int(input(" Quantity: ").strip())
        expiry = input(" Expiry Date (YYYY-MM-DD): ").strip()

        cur.execute(
            "INSERT INTO medicine_stock (username, medicine, quantity, expiry_date) VALUES (?, ?, ?, ?)",
            (username, med, qty, expiry)
        )
        conn.commit()
        print(f" {qty} units of {med} added for {username} with expiry {expiry}.")

        more = input(" Add more medicines? (yes/no): ").strip().lower()
        if more != "yes":
            break

def check_stock_alerts(username):
    today = datetime.today().date()
    cur.execute("SELECT medicine, quantity, expiry_date FROM medicine_stock WHERE LOWER(username)=LOWER(?)", (username,))
    meds = cur.fetchall()

    for med, qty, expiry in meds:
        expiry_date = datetime.strptime(expiry, "%Y-%m-%d").date()
        if expiry_date <= today:
            print(f" ⚠ Medicine {med} has expired!")
        elif qty <= 3:
            print(f" ⚠ Only {qty} units of {med} left. Refill soon!")


def login():
    print("\n ...LOGIN ... ")
    role = input(" Login as admin or user: ").strip().lower()

    if role == "admin":
        user = input(" Username: ").strip()
        pwd = input(" Password: ").strip()
        cur.execute("SELECT * FROM admin WHERE username=? AND password=?", (user, pwd))
        if cur.fetchone():
            print(" ✅ Welcome Admin!")
            admin_menu()
        else:
            print(" ❌ Wrong admin credentials!")

    elif role == "user":
        user = input(" Username: ").strip()
        pwd = input(" Password: ").strip()
        cur.execute("""
            SELECT * FROM users 
            WHERE LOWER(username)=LOWER(?) AND password=?
        """, (user, pwd))
        if cur.fetchone():
            print(f" ✅ Welcome {user}!")
            user_menu(user)
        else:
            print(" ❌ User not found or wrong password. Please register first.")
    else:
        print(" Choose admin or user only!")

def register():
    print("\n ...REGISTER ... ")
    user = input(" Username: ").strip()
    email = input(" Email: ").strip()
    phone = input(" Phone: ").strip()
    pwd = input(" Password: ").strip()
    cpwd = input(" Confirm Password: ").strip()

    while cpwd != pwd:
        print(" ⚠ Passwords do not match!")
        cpwd = input(" Confirm Password: ").strip()

    cur.execute("SELECT * FROM users WHERE LOWER(username)=LOWER(?)", (user,))
    if cur.fetchone():
        print(" ⚠ Username already exists!")
        return

    cur.execute("INSERT INTO users VALUES (?, ?, ?, ?)", (user, pwd, email, phone))
    conn.commit()
    print(f" ✅ Registered {user} successfully!")


def user_menu(username):
    while True:
        print(f"\n {username.upper()}'S DASHBOARD ")
        print("1.  Add Reminder")
        print("2.  View Reminders")
        print("3.  Delete Reminder")
        print("4.  Manage Medicine Stock")
        print("5.  Logout")
        print("6.  Exit")
        ch = input(" Choose: ").strip()

        
        if ch == "1":
            while True:
                med = input(" Medicine: ").strip()
                dose = input(" Dosage: ").strip()
                time_input = input(" Enter time (HH:MM in 24hr format): ").strip()

                
                try:
                    now = datetime.now()
                    reminder_time = datetime.strptime(time_input, "%H:%M").replace(
                        year=now.year, month=now.month, day=now.day
                    )
                    iso_time = reminder_time.strftime("%Y-%m-%dT%H:%M:%S")
                except ValueError:
                    print(" ⚠ Invalid time format! Use HH:MM (24hr). Example: 20:00")
                    continue

                cur.execute("SELECT username FROM users WHERE LOWER(username)=LOWER(?)", (username,))
                if cur.fetchone():
                    new_id = get_smallest_available_id()
                    cur.execute(
                        "INSERT INTO reminders (id, username, medicine, dosage, time) VALUES (?, ?, ?, ?, ?)",
                        (new_id, username, med, dose, iso_time)
                    )
                    conn.commit()
                    print(f" ✅ Reminder added successfully with ID {new_id} at {iso_time}")
                else:
                    print(" ❌ User does not exist. Cannot add reminder.")
                    break

                more = input(" Add another reminder? (yes/no): ").strip().lower()
                if more != "yes":
                    break

        
        elif ch == "2":
            cur.execute("""
                SELECT id, medicine, dosage, time 
                FROM reminders 
                WHERE LOWER(username)=LOWER(?) 
                ORDER BY id
            """, (username,))
            reminders = cur.fetchall()
            if reminders:
                print("\n  Your Reminders:")
                for r in reminders:
                    print(f"ID:{r[0]} • {r[1]} - {r[2]} - {r[3]}")
            else:
                print(" ⚠ No reminders found.")

        
        elif ch == "3":
            cur.execute("""
                SELECT id, medicine, dosage, time 
                FROM reminders 
                WHERE LOWER(username)=LOWER(?) 
                ORDER BY id
            """, (username,))
            reminders = cur.fetchall()
            if not reminders:
                print("  No reminders to delete.")
                continue

            print("\n Your Reminders:")
            for r in reminders:
                print(f"ID:{r[0]} • {r[1]} - {r[2]} - {r[3]}")

            try:
                rem_id = int(input(" Enter ID of reminder to delete: ").strip())
                cur.execute("DELETE FROM reminders WHERE id=? AND LOWER(username)=LOWER(?)", (rem_id, username))
                if cur.rowcount > 0:
                    conn.commit()
                    print(" ✅ Reminder deleted successfully!")
                else:
                    print(" ❌ Invalid ID. Please try again.")
            except ValueError:
                print("  Please enter a valid numeric ID.")

        
        elif ch == "4":
            print("\n Medicine Stock Menu")
            print("1. Add Medicine")
            print("2. Check Alerts")
            sub = input(" Choose: ").strip()
            if sub == "1":
                add_medicine_stock(username)
            elif sub == "2":
                check_stock_alerts(username)
            else:
                print(" ⚠ Invalid choice!")

        elif ch == "5":
            print("  Logged out!")
            break

        elif ch == "6":
            print(" Goodbye!")
            conn.close()
            exit()

        else:
            print(" Invalid choice!")


def admin_menu():
    while True:
        print("\n ADMIN DASHBOARD ")
        print("1.  View Users")
        print("2.  Delete User")
        print("3.  View All Reminders")
        print("4.  Logout")
        print("5.  Exit")
        ch = input(" Choose: ").strip()

        if ch == "1":
            cur.execute("SELECT username, email, phone FROM users")
            all_users = cur.fetchall()
            if all_users:
                print("\n  Registered Users:")
                for u in all_users:
                    print(f"• {u[0]} | {u[1]} | {u[2]}")
            else:
                print(" No users yet.")

        elif ch == "2":
            uname = input(" Enter username to delete: ").strip()
            cur.execute("SELECT * FROM users WHERE LOWER(username)=LOWER(?)", (uname,))
            if cur.fetchone():
                cur.execute("DELETE FROM reminders WHERE LOWER(username)=LOWER(?)", (uname,))
                cur.execute("DELETE FROM medicine_stock WHERE LOWER(username)=LOWER(?)", (uname,))
                cur.execute("DELETE FROM users WHERE LOWER(username)=LOWER(?)", (uname,))
                conn.commit()
                print(f" ✅ User '{uname}' and their data deleted successfully!")
            else:
                print(" ❌ User not found!")

        elif ch == "3":
            cur.execute("SELECT id, username, medicine, dosage, time FROM reminders ORDER BY id")
            all_rem = cur.fetchall()
            if all_rem:
                print("\n  All Reminders:")
                for r in all_rem:
                    print(f"ID:{r[0]} • {r[1]} ➜ {r[2]} - {r[3]} - {r[4]}")
            else:
                print("  No reminders found.")

        elif ch == "4":
            print("  Logged out!")
            break

        elif ch == "5":
            print("  Goodbye!")
            conn.close()
            exit()

        else:
            print("  Invalid choice!")


def main_menu():
    while True:
        print("\n ---WELCOME TO SMART MEDICINE REMAINDER--- ")
        print("1. Login")
        print("2. Register")
        print("3. Exit")
        choice = input(" Choose: ").strip()

        if choice == "1":
            login()
        elif choice == "2":
            register()
        elif choice == "3":
            print("  Goodbye!")
            conn.close()
            break
        else:
            print("  Enter 1, 2, or 3 only!")


main_menu()
conn.close()
