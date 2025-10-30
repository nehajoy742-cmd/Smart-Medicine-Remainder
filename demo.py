import sqlite3
from datetime import datetime, timedelta

# =============================================
# DATABASE & TABLES
# =============================================
conn = sqlite3.connect("medicine_reminder.db")
cur = conn.cursor()

# Users
cur.execute("""CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password TEXT,
    email    TEXT,
    phone    TEXT
)""")

# Reminders (no doctor)
cur.execute("""CREATE TABLE IF NOT EXISTS reminders (
    id       INTEGER,
    username TEXT,
    medicine TEXT,
    dosage   TEXT,
    time     TEXT,
    PRIMARY KEY (id, medicine)
)""")

# Admin
cur.execute("""CREATE TABLE IF NOT EXISTS admin (
    username TEXT PRIMARY KEY,
    password TEXT
)""")

# Medicine stock
cur.execute("""CREATE TABLE IF NOT EXISTS medicine_stock (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    username    TEXT,
    medicine    TEXT,
    quantity    INTEGER,
    expiry_date TEXT
)""")

# Doctors (reference only)
cur.execute("""CREATE TABLE IF NOT EXISTS doctors (
    doc_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_name   TEXT,
    specialty  TEXT,
    phone      TEXT
)""")

# Community
cur.execute("""CREATE TABLE IF NOT EXISTS community_posts (
    post_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    username   TEXT,
    message    TEXT,
    timestamp  TEXT
)""")

conn.commit()

# Default admin
cur.execute("SELECT 1 FROM admin WHERE username='admin'")
if not cur.fetchone():
    cur.execute("INSERT INTO admin (username,password) VALUES(?,?)", ("admin", "1947"))
    conn.commit()
    print("Default admin: admin / 1947")

# Sample doctors
cur.execute("SELECT COUNT(*) FROM doctors")
if cur.fetchone()[0] == 0:
    sample = [
        ("Dr. Sharma", "General Physician", "9876543210"),
        ("Dr. Gupta",  "Cardiologist",      "9876543211"),
        ("Dr. Verma",  "Pediatrician",      "9876543212")
    ]
    for d in sample:
        cur.execute("INSERT INTO doctors (doc_name,specialty,phone) VALUES(?,?,?)", d)
    conn.commit()
    print("Sample doctors added.")

# =============================================
# HELPERS
# =============================================
def get_next_reminder_id() -> int:
    cur.execute("SELECT MAX(id) FROM reminders")
    row = cur.fetchone()
    return (row[0] + 1) if row[0] else 1

def iso_from_hhmm(hhmm: str) -> str:
    try:
        t = datetime.strptime(hhmm, "%H:%M")
    except ValueError:
        raise ValueError("Use HH:MM (24h)")

    now = datetime.now()
    cand = datetime(now.year, now.month, now.day, t.hour, t.minute)
    if cand <= now:
        cand += timedelta(days=1)
    return cand.strftime("%Y-%m-%dT%H:%M:%S")

def format_time(iso: str) -> str:
    try:
        return iso[11:16]
    except:
        return "??:??"

def add_stock_for_medicine(username: str, medicine: str):
    """Ask and add stock for a medicine"""
    add_stock = input(f"\nAdd stock for '{medicine}'? (yes/no): ").strip().lower()
    if add_stock != "yes":
        return

    qty_input = input("  Quantity: ").strip()
    if not qty_input.isdigit():
        print("  Invalid quantity. Skipped.")
        return
    qty = int(qty_input)

    expiry = input("  Expiry date (YYYY-MM-DD): ").strip()
    if len(expiry) != 10 or expiry[4] != '-' or expiry[7] != '-':
        print("  Invalid date format. Skipped.")
        return

    cur.execute(
        "INSERT INTO medicine_stock (username, medicine, quantity, expiry_date) VALUES (?, ?, ?, ?)",
        (username, medicine, qty, expiry)
    )
    conn.commit()
    print(f"  Stock added: {qty} × {medicine} (expires {expiry})")

# =============================================
# AUTH (1=Admin, 2=User)
# =============================================
def login():
    print("\n" + "="*30)
    print("         LOGIN")
    print("="*30)
    print("1) Admin")
    print("2) User")
    role = input("Choose (1 or 2): ").strip()

    if role == "1":
        u = input("Admin username: ").strip()
        p = input("Password: ").strip()
        cur.execute("SELECT 1 FROM admin WHERE username=? AND password=?", (u, p))
        if cur.fetchone():
            print("Admin logged in.")
            admin_menu()
        else:
            print("Wrong credentials.")

    elif role == "2":
        u = input("Username: ").strip()
        p = input("Password: ").strip()
        cur.execute("SELECT 1 FROM users WHERE LOWER(username)=LOWER(?) AND password=?", (u, p))
        if cur.fetchone():
            print(f"Welcome {u}!")
            user_menu(u)
        else:
            print("User not found or wrong password.")

    else:
        print("Enter 1 or 2.")

def register():
    print("\n" + "="*30)
    print("        REGISTER")
    print("="*30)
    u = input("Username: ").strip()
    cur.execute("SELECT 1 FROM users WHERE LOWER(username)=LOWER(?)", (u,))
    if cur.fetchone():
        print("Username taken.")
        return
    email = input("Email: ")
    phone = input("Phone: ")
    p1 = input("Password: ")
    p2 = input("Confirm: ")
    if p1 != p2:
        print("Passwords don't match.")
        return
    cur.execute("INSERT INTO users VALUES(?,?,?,?)", (u, p1, email, phone))
    conn.commit()
    print(f"Registered {u}!")

# =============================================
# USER MENU
# =============================================
def user_menu(username: str):
    while True:
        print(f"\n{'='*60}")
        print(f" {username.upper()}'S DASHBOARD ".center(60))
        print("="*60)
        print("1. Add Reminder + Stock")
        print("2. View My Reminders")
        print("3. Delete Reminder")
        print("4. Medicine Stock")
        print("5. Community")
        print("6. View Doctors")
        print("7. Logout")
        print("8. Exit")
        ch = input("Choose: ").strip()

        # --- ADD REMINDER + STOCK ---
        if ch == "1":
            print("\n" + "-"*50)
            print(" ADD NEW REMINDER")
            print("-"*50)
            time_input = input("Time (HH:MM): ").strip()
            try:
                iso_time = iso_from_hhmm(time_input)
            except ValueError as e:
                print(e); continue

            reminder_id = get_next_reminder_id()
            print(f"\nReminder ID: {reminder_id} | Time: {format_time(iso_time)}")

            while True:
                med = input("\nMedicine name: ").strip()
                if not med:
                    print("Required.")
                    continue
                dose = input("Dosage: ").strip()

                try:
                    cur.execute(
                        "INSERT INTO reminders (id, username, medicine, dosage, time) VALUES (?, ?, ?, ?, ?)",
                        (reminder_id, username, med, dose, iso_time)
                    )
                    conn.commit()
                    print(f"Added: {med} – {dose}")
                except sqlite3.IntegrityError:
                    print("Already added in this reminder.")

                # Ask to add stock
                add_stock_for_medicine(username, med)

                more = input("\nAdd another medicine? (yes/no): ").strip().lower()
                if more != "yes":
                    break

            print(f"\nReminder #{reminder_id} saved with stock!")

        # --- VIEW REMINDERS (BEAUTIFUL TABLE) ---
        elif ch == "2":
            cur.execute(
                "SELECT id, time FROM reminders WHERE LOWER(username)=LOWER(?) GROUP BY id ORDER BY id",
                (username,)
            )
            groups = cur.fetchall()
            if not groups:
                print("\nNo reminders.")
                continue

            print(f"\n{'='*70}")
            for gid, gtime in groups:
                print(f" REMINDER #{gid}  @  {format_time(gtime)} ".center(70, "="))
                print(f"{'Medicine':<25} {'Dosage':<15} {'Stock Status'}")
                print("-" * 70)

                cur.execute(
                    "SELECT medicine, dosage FROM reminders WHERE id=? AND LOWER(username)=LOWER(?)",
                    (gid, username)
                )
                for med, dose in cur.fetchall():
                    # Check stock
                    cur.execute(
                        "SELECT quantity, expiry_date FROM medicine_stock WHERE LOWER(username)=LOWER(?) AND LOWER(medicine)=LOWER(?)",
                        (username, med)
                    )
                    stock_row = cur.fetchone()
                    if stock_row:
                        qty, exp = stock_row
                        today = datetime.today().date()
                        exp_date = datetime.strptime(exp, "%Y-%m-%d").date()
                        if exp_date <= today:
                            status = "EXPIRED"
                        elif qty <= 3:
                            status = f"LOW ({qty})"
                        else:
                            status = f"{qty} left"
                    else:
                        status = "No stock"
                    print(f"{med:<25} {dose:<15} {status}")
                print("-" * 70)
            print(f"{'='*70}")

        # --- DELETE REMINDER ---
        elif ch == "3":
            cur.execute("SELECT DISTINCT id FROM reminders WHERE LOWER(username)=LOWER(?)", (username,))
            ids = [r[0] for r in cur.fetchall()]
            if not ids:
                print("No reminders.")
                continue
            print("Your Reminder IDs:", ", ".join(map(str, ids)))
            rid = input("Delete ID: ").strip()
            if not rid.isdigit() or int(rid) not in ids:
                print("Invalid.")
                continue
            cur.execute("DELETE FROM reminders WHERE id=? AND LOWER(username)=LOWER(?)", (int(rid), username))
            conn.commit()
            print(f"Reminder #{rid} deleted.")

        # --- STOCK MENU ---
        elif ch == "4":
            print("\n1) Add Stock  2) View Alerts")
            sub = input("Choose: ")
            if sub == "1":
                med = input("Medicine: ")
                qty = input("Qty: ")
                if not qty.isdigit(): print("Number!"); continue
                exp = input("Expiry (YYYY-MM-DD): ")
                cur.execute("INSERT INTO medicine_stock(username,medicine,quantity,expiry_date) VALUES(?,?,?,?)",
                            (username,med,int(qty),exp))
                conn.commit()
                print("Added.")
            elif sub == "2":
                today = datetime.today().date()
                cur.execute("SELECT medicine,quantity,expiry_date FROM medicine_stock WHERE LOWER(username)=LOWER(?)", (username,))
                print("\nStock Alerts:")
                for m,q,e in cur.fetchall():
                    try:
                        ed = datetime.strptime(e,"%Y-%m-%d").date()
                        if ed <= today: print(f"EXPIRED → {m}")
                        elif q <= 3: print(f"LOW → {m} ({q} left)")
                    except: pass

        # --- COMMUNITY ---
        elif ch == "5":
            print("\n1) Post  2) View")
            sub = input("Choose: ")
            if sub == "1":
                msg = input("Message: ").strip()
                if msg:
                    cur.execute("INSERT INTO community_posts(username,message,timestamp) VALUES(?,?,?)",
                                (username,msg,datetime.now().strftime("%Y-%m-%d %H:%M")))
                    conn.commit()
                    print("Posted.")
            elif sub == "2":
                cur.execute("SELECT username,message,timestamp FROM community_posts ORDER BY post_id DESC LIMIT 10")
                print("\nRecent Posts:")
                for u,m,t in cur.fetchall():
                    print(f"[{t[11:16]}] {u}: {m}")

        # --- VIEW DOCTORS ---
        elif ch == "6":
            cur.execute("SELECT doc_name,specialty,phone FROM doctors WHERE doc_name IS NOT NULL")
            docs = cur.fetchall()
            if not docs:
                print("No doctors.")
                continue
            print("\nDOCTORS")
            print("-"*50)
            print(f"{'Name':<20} {'Specialty':<18} {'Phone'}")
            print("-"*50)
            for d in docs:
                n = d[0].strip() if d[0] else "?"
                s = d[1].strip() if d[1] else "?"
                p = d[2].strip() if d[2] else "—"
                print(f"{n:<20} {s:<18} {p}")
            print("-"*50)

        # --- LOGOUT / EXIT ---
        elif ch == "7":
            print("Logged out.")
            break
        elif ch == "8":
            print("Thank you!")
            conn.close()
            exit()
        else:
            print("Invalid.")

# =============================================
# ADMIN MENU
# =============================================
def admin_menu():
    while True:
        print("\n" + "="*30 + " ADMIN DASHBOARD " + "="*30)
        print("1) All Users")
        print("2) Delete User")
        print("3) All Reminders")
        print("4) Community")
        print("5) Add Doctor")
        print("6) Logout")
        print("7) Exit")
        ch = input("Choose: ").strip()

        if ch == "1":
            cur.execute("SELECT username,email,phone FROM users")
            rows = cur.fetchall()
            if rows:
                print("\nUSERS")
                print("-"*50)
                print(f"{'User':<15} {'Email':<25} {'Phone'}")
                print("-"*50)
                for r in rows:
                    print(f"{r[0]:<15} {r[1]:<25} {r[2]}")
                print("-"*50)
            else:
                print("No users.")

        elif ch == "2":
            u = input("Username: ").strip()
            cur.execute("SELECT 1 FROM users WHERE LOWER(username)=LOWER(?)", (u,))
            if cur.fetchone():
                cur.execute("DELETE FROM reminders WHERE LOWER(username)=LOWER(?)", (u,))
                cur.execute("DELETE FROM medicine_stock WHERE LOWER(username)=LOWER(?)", (u,))
                cur.execute("DELETE FROM users WHERE LOWER(username)=LOWER(?)", (u,))
                conn.commit()
                print(f"User {u} deleted.")
            else:
                print("Not found.")

        elif ch == "3":
            cur.execute("SELECT DISTINCT id, time FROM reminders ORDER BY id")
            groups = cur.fetchall()
            if not groups:
                print("No reminders.")
                continue
            for gid, gtime in groups:
                print(f"\nREMINDER #{gid} @ {format_time(gtime)}")
                print("-" * 70)
                print(f"{'User':<12} {'Medicine':<20} {'Dosage':<15} {'Stock'}")
                print("-" * 70)
                cur.execute("SELECT username, medicine, dosage FROM reminders WHERE id=?", (gid,))
                for u, m, d in cur.fetchall():
                    cur.execute("SELECT quantity FROM medicine_stock WHERE LOWER(username)=LOWER(?) AND LOWER(medicine)=LOWER(?)", (u, m))
                    stock = cur.fetchone()
                    stock_status = str(stock[0]) if stock else "—"
                    print(f"{u:<12} {m:<20} {d:<15} {stock_status}")
                print("-" * 70)

        elif ch == "4":
            cur.execute("SELECT username,message,timestamp FROM community_posts ORDER BY post_id DESC")
            for u,m,t in cur.fetchall():
                print(f"[{t[11:16]}] {u}: {m}")

        elif ch == "5":
            n = input("Name: ").strip()
            s = input("Specialty: ").strip()
            p = input("Phone: ").strip()
            if n:
                cur.execute("INSERT INTO doctors(doc_name,specialty,phone) VALUES(?,?,?)", (n,s,p))
                conn.commit()
                print("Doctor added.")
            else:
                print("Name required.")

        elif ch == "6":
            print("Admin logout.")
            break
        elif ch == "7":
            conn.close()
            exit()

# =============================================
# MAIN
# =============================================
def main_menu():
    print("\n" + "="*30 + " SMART MEDICINE REMINDER " + "="*30)
    while True:
        print("1) Login")
        print("2) Register")
        print("3) Exit")
        c = input("Choose: ").strip()
        if c == "1": login()
        elif c == "2": register()
        elif c == "3":
            print("Thank you for using Smart Medicine Reminder!")
            conn.close()
            break
        else: print("Enter 1, 2, or 3")

if __name__ == "__main__":
    main_menu()