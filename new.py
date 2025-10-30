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
    id INTEGER PRIMARY KEY AUTOINCREMENT,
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
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    medicine TEXT,
    quantity INTEGER,
    expiry_date TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    specialization TEXT,
    contact TEXT,
    email TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS community (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    message TEXT,
    timestamp TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS doctor_consultations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    doctor_id INTEGER,
    message TEXT,
    timestamp TEXT
)
""")

conn.commit()

cur.execute("SELECT * FROM admin WHERE username='admin'")
if not cur.fetchone():
    cur.execute("INSERT INTO admin (username, password) VALUES (?, ?)", ("admin", "1947"))
    conn.commit()
    print(" Default admin created (username: admin, password: 1947)")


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
    print("1. Admin")
    print("2. User")
    role = input(" Choose (1 or 2): ").strip()

    if role == "1":
        user = input(" Username: ").strip()
        pwd = input(" Password: ").strip()
        cur.execute("SELECT * FROM admin WHERE username=? AND password=?", (user, pwd))
        if cur.fetchone():
            print(" ✅ Welcome Admin!")
            admin_menu()
        else:
            print(" ❌ Wrong admin credentials!")

    elif role == "2":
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
        print(" ⚠ Invalid choice! Enter 1 or 2.")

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
        print("1. Add Reminder")
        print("2. View Reminders")
        print("3. Delete Reminder")
        print("4. Manage Medicine Stock")
        print("5. Check & Consult Doctors")
        print("6. Community")
        print("7. Logout")
        print("8. Exit")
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

                cur.execute(
                    "INSERT INTO reminders (username, medicine, dosage, time) VALUES (?, ?, ?, ?)",
                    (username, med, dose, iso_time)
                )
                conn.commit()
                print(f" ✅ Reminder added successfully for '{med}' at {iso_time}")

                print("\n Add Medicine Stock Details for this Reminder:")
                qty = int(input(" Quantity: ").strip())
                expiry = input(" Expiry Date (YYYY-MM-DD): ").strip()

                cur.execute("""
                    SELECT id, quantity FROM medicine_stock
                    WHERE LOWER(username)=LOWER(?) AND LOWER(medicine)=LOWER(?)
                """, (username, med))
                result = cur.fetchone()
                if result:
                    stock_id, old_qty = result
                    new_qty = old_qty + qty
                    cur.execute("""
                        UPDATE medicine_stock
                        SET quantity=?, expiry_date=?
                        WHERE id=?
                    """, (new_qty, expiry, stock_id))
                    conn.commit()
                    print(f" ✅ Medicine stock updated! New quantity of '{med}': {new_qty}")
                else:
                    cur.execute("""
                        INSERT INTO medicine_stock (username, medicine, quantity, expiry_date)
                        VALUES (?, ?, ?, ?)
                    """, (username, med, qty, expiry))
                    conn.commit()
                    print(f" ✅ Medicine stock for '{med}' added successfully!")

                more = input("\n Add another reminder? (yes/no): ").strip().lower()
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
            print("1. Check Alerts")
            sub = input(" Choose: ").strip()
            if sub == "1":
                check_stock_alerts(username)
            else:
                print(" ⚠ Invalid choice!")

        
        elif ch == "5":
            cur.execute("SELECT * FROM doctors")
            docs = cur.fetchall()
            if docs:
                print("\n Registered Doctors:")
                for d in docs:
                    print(f"ID:{d[0]} • {d[1]} ({d[2]}) - {d[3]} | {d[4]}")
                consult = input("\n Do you want to consult a doctor? (yes/no): ").strip().lower()
                if consult == "yes":
                    try:
                        did = int(input(" Enter Doctor ID to consult: ").strip())
                        cur.execute("SELECT * FROM doctors WHERE id=?", (did,))
                        doc = cur.fetchone()
                        if doc:
                            issue = input(" Describe your issue/symptoms: ").strip()
                            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                            cur.execute("""
                                INSERT INTO doctor_consultations (username, doctor_id, message, timestamp)
                                VALUES (?, ?, ?, ?)
                            """, (username, did, issue, timestamp))
                            conn.commit()
                            print(f" ✅ Consultation request sent to Dr. {doc[1]} ({doc[2]})")
                        else:
                            print(" ❌ Invalid Doctor ID.")
                    except ValueError:
                        print(" ⚠ Enter a valid numeric Doctor ID.")
            else:
                print(" No doctors available right now.")


        elif ch == "6":
            community_menu(username)

        elif ch == "7":
            print("  Logged out!")
            break
        elif ch == "8":
            print(" Goodbye!")
            conn.close()
            exit()
        else:
            print(" Invalid choice!")


def community_menu(username):
    while True:
        print("\n COMMUNITY ")
        print("1. Post a Message")
        print("2. View All Posts")
        print("3. Back")
        choice = input(" Choose: ").strip()
        if choice == "1":
            msg = input(" Enter your message: ").strip()
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cur.execute("INSERT INTO community (username, message, timestamp) VALUES (?, ?, ?)",
                        (username, msg, timestamp))
            conn.commit()
            print(" ✅ Message posted!")
        elif choice == "2":
            cur.execute("SELECT username, message, timestamp FROM community ORDER BY id DESC")
            posts = cur.fetchall()
            if posts:
                print("\n --- COMMUNITY POSTS ---")
                for p in posts:
                    print(f"[{p[2]}] {p[0]}: {p[1]}")
            else:
                print(" No posts yet.")
        elif choice == "3":
            break
        else:
            print(" Invalid choice!")

def admin_menu():
    while True:
        print("\n ADMIN DASHBOARD ")
        print("1. View Users")
        print("2. Delete User")
        print("3. View All Reminders")
        print("4. Manage Doctors")
        print("5. View Community Posts")
        print("6. View Consultation Requests")
        print("7. Logout")
        print("8. Exit")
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
            manage_doctors()
        elif ch == "5":
            view_community_posts()
        elif ch == "6":
            view_consultations()
        elif ch == "7":
            print(" Logged out!")
            break
        elif ch == "8":
            print(" Goodbye!")
            conn.close()
            exit()
        else:
            print(" Invalid choice!")

def manage_doctors():
    while True:
        print("\n Doctor Management")
        print("1. Add Doctor")
        print("2. View Doctors")
        print("3. Delete Doctor")
        print("4. Back")
        choice = input(" Choose: ").strip()
        if choice == "1":
            name = input(" Doctor Name: ").strip()
            spec = input(" Specialization: ").strip()
            contact = input(" Contact: ").strip()
            email = input(" Email: ").strip()
            cur.execute("INSERT INTO doctors (name, specialization, contact, email) VALUES (?, ?, ?, ?)",
                        (name, spec, contact, email))
            conn.commit()
            print(" ✅ Doctor added successfully!")
        elif choice == "2":
            cur.execute("SELECT * FROM doctors")
            docs = cur.fetchall()
            if docs:
                print("\n Registered Doctors:")
                for d in docs:
                    print(f"ID:{d[0]} • {d[1]} ({d[2]}) - {d[3]} | {d[4]}")
            else:
                print(" No doctors yet.")
        elif choice == "3":
            did = input(" Enter Doctor ID to delete: ").strip()
            cur.execute("DELETE FROM doctors WHERE id=?", (did,))
            conn.commit()
            print(" ✅ Doctor deleted successfully!")
        elif choice == "4":
            break
        else:
            print(" Invalid choice!")

def view_community_posts():
    cur.execute("SELECT username, message, timestamp FROM community ORDER BY id DESC")
    posts = cur.fetchall()
    if posts:
        print("\n --- COMMUNITY POSTS ---")
        for p in posts:
            print(f"[{p[2]}] {p[0]}: {p[1]}")
    else:
        print(" No community posts yet.")


def view_consultations():
    cur.execute("""
        SELECT dc.id, dc.username, d.name, d.specialization, dc.message, dc.timestamp
        FROM doctor_consultations dc
        JOIN doctors d ON dc.doctor_id = d.id
        ORDER BY dc.id DESC
    """)
    requests = cur.fetchall()
    if requests:
        print("\n --- CONSULTATION REQUESTS ---")
        for r in requests:
            print(f"[{r[5]}] {r[1]} → Dr. {r[2]} ({r[3]}): {r[4]}")
    else:
        print(" No consultation requests yet.")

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
            print(" Goodbye!")
            conn.close()
            break
        else:
            print(" Enter 1, 2, or 3 only!")

main_menu()
conn.close()
