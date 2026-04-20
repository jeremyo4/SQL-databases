from datetime import datetime
from misc import caveman_menu, show_paginated 
import sqlite3


def mask_card(card_number):
    digits = "".join(c for c in str(card_number) if c.isdigit())
    return "*" * 12 + digits[-4:]


def expiry_is_future(expiry):
    try:
        month, year = expiry.split("/")
        month = int(month)
        year = int(year)
        now = datetime.now()

        if year > now.year:
            return True
        if year == now.year and month > now.month:
            return True
        return False
    except:
        return False


def is_actively_enrolled(cursor, uid, cid):
    cursor.execute("""
        SELECT 1
        FROM enrollments
        WHERE uid = ?
          AND cid = ?
          AND role = 'Student'
          AND CURRENT_TIMESTAMP BETWEEN start_ts AND end_ts
        LIMIT 1
    """, (uid, cid))
    return cursor.fetchone() is not None


def student_menu(conn, cursor, user):
    uid = user["uid"]

    while True:
        choice = caveman_menu("Student Menu", [
            "Search courses",
            "View enrolled courses",
            "See past payments",
            "Logout",
            "Exit"
        ])

        if choice == 1:
            search_courses(conn, cursor, uid)
        elif choice == 2:
            view_enrolled_courses(conn, cursor, uid)
        elif choice == 3:
            see_past_payments(cursor, uid)
        elif choice == 4:
            return "logout"
        elif choice == 5:
            return "exit"


def search_courses(conn, cursor, uid):
    keyword = input("Keyword: ").strip()
    category = input("Category filter (blank for none): ").strip()
    min_price = input("Min price (blank for none): ").strip()
    max_price = input("Max price (blank for none): ").strip()

    where_clauses = []
    params = []

    if keyword:
        where_clauses.append("(LOWER(c.title) LIKE ? OR LOWER(c.description) LIKE ?)")
        kw = f"%{keyword.lower()}%"
        params.extend([kw, kw])

    if category:
        where_clauses.append("c.category = ?")
        params.append(category)

    if min_price:
        try:
            min_price = float(min_price)
            where_clauses.append("c.price >= ?")
            params.append(min_price)
        except ValueError:
            print("Invalid minimum price.")
            return

    if max_price:
        try:
            max_price = float(max_price)
            where_clauses.append("c.price <= ?")
            params.append(max_price)
        except ValueError:
            print("Invalid maximum price.")
            return

    where_sql = " AND ".join(where_clauses) if where_clauses else "1=1"

    query = f"""
        SELECT
            c.cid,
            c.title,
            c.description,
            c.category,
            c.price,
            c.pass_grade,
            c.max_students,
            (
                SELECT COUNT(*)
                FROM enrollments e
                WHERE e.cid = c.cid
                  AND e.role = 'Student'
                  AND CURRENT_TIMESTAMP BETWEEN e.start_ts AND e.end_ts
            ) AS current_enrollment
        FROM courses c
        WHERE {where_sql}
        ORDER BY c.cid
    """

    cursor.execute(query, tuple(params))
    rows = cursor.fetchall()

    if not rows:
        print("No courses found.")
        return
        
    cursor.execute(query, tuple(params))
    show_paginated(cursor, 5)

    cid_input = input("Enter a cid to view course details, or press Enter to return: ").strip()
    if cid_input.isdigit():
        course_details(conn, cursor, uid, int(cid_input))


def course_details(conn, cursor, uid, cid):
    cursor.execute("""
        SELECT
            c.cid,
            c.title,
            c.description,
            c.category,
            c.price,
            c.pass_grade,
            c.max_students,
            (
                SELECT COUNT(*)
                FROM enrollments e
                WHERE e.cid = c.cid
                  AND e.role = 'Student'
                  AND CURRENT_TIMESTAMP BETWEEN e.start_ts AND e.end_ts
            ) AS current_enrollment
        FROM courses c
        WHERE c.cid = ?
    """, (cid,))
    row = cursor.fetchone()

    if row is None:
        print("Course not found.")
        return

    print("cid | title | description | category | price | pass_grade | max_students | current_enrollment")
    print(f"{row['cid']} | {row['title']} | {row['description']} | {row['category']} | "
          f"{row['price']} | {row['pass_grade']} | {row['max_students']} | {row['current_enrollment']}")

    if is_actively_enrolled(cursor, uid, cid):
        print("You are already actively enrolled in this course.")
        return

    choice = caveman_menu("Course Options", [
        "Enroll",
        "Back"
    ])

    if choice == 1:
        enroll_in_course(conn, cursor, uid, cid)


def enroll_in_course(conn, cursor, uid, cid):
    if is_actively_enrolled(cursor, uid, cid):
        print("You already have an active enrollment in this course.")
        return

    cursor.execute("""
        SELECT cid, title, price, max_students
        FROM courses
        WHERE cid = ?
    """, (cid,))
    course = cursor.fetchone()

    if course is None:
        print("Course not found.")
        return

    cursor.execute("""
        SELECT COUNT(*) AS current_enrollment
        FROM enrollments
        WHERE cid = ?
          AND role = 'Student'
          AND CURRENT_TIMESTAMP BETWEEN start_ts AND end_ts
    """, (cid,))
    count_row = cursor.fetchone()

    if count_row["current_enrollment"] >= course["max_students"]:
        print("Course is full.")
        return

    card_number = input("Card number: ").strip()
    digits = "".join(ch for ch in card_number if ch.isdigit())
    if len(digits) != 16:
        print("Card number must have 16 digits.")
        return

    cvv = input("CVV: ").strip()
    if not (cvv.isdigit() and len(cvv) == 3):
        print("CVV must be 3 digits.")
        return

    expiry_date = input("Expiry date (MM/YYYY): ").strip()
    if not expiry_is_future(expiry_date):
        print("Expiry date must be in the future.")
        return

    cursor.execute("""
        INSERT INTO enrollments(cid, uid, start_ts, end_ts, role)
        VALUES (?, ?, CURRENT_TIMESTAMP, datetime('now', '+1 year'), 'Student')
    """, (cid, uid))

    cursor.execute("""
        INSERT INTO payments(uid, cid, ts, credit_card_no, expiry_date)
        VALUES (?, ?, CURRENT_TIMESTAMP, ?, ?)
    """, (uid, cid, digits, expiry_date))

    conn.commit()

    cursor.execute("""
        SELECT ts
        FROM payments
        WHERE uid = ? AND cid = ?
        ORDER BY ts DESC
        LIMIT 1
    """, (uid, cid))
    payment = cursor.fetchone()

    print("Enrollment successful.")
    print("cid | title | price | payments.ts | masked card number")
    print(f"{course['cid']} | {course['title']} | {course['price']} | {payment['ts']} | {mask_card(digits)}")


def view_enrolled_courses(conn, cursor, uid):
    query = """
        SELECT
            c.cid,
            c.title,
            c.category,
            e.start_ts,
            c.pass_grade
        FROM enrollments e
        JOIN courses c ON c.cid = e.cid
        WHERE e.uid = ?
          AND e.role = 'Student'
          AND CURRENT_TIMESTAMP BETWEEN e.start_ts AND e.end_ts
        ORDER BY c.cid
    """

    cursor.execute(query, (uid,))
    rows = cursor.fetchall()

    if not rows:
        print("No active enrolled courses.")
        return

    cursor.execute(query, (uid,))
    show_paginated(cursor, 5)

    cid_input = input("Enter a cid to open course, or press Enter to return: ").strip()
    if cid_input.isdigit():
        selected_course_menu(conn, cursor, uid, int(cid_input))


def selected_course_menu(conn, cursor, uid, cid):
    if not is_actively_enrolled(cursor, uid, cid):
        print("You are not actively enrolled in that course.")
        return

    while True:
        choice = caveman_menu("Selected Course Menu", [
            "See all modules",
            "See grades",
            "See certificate",
            "Back"
        ])

        if choice == 1:
            list_modules(conn, cursor, uid, cid)
        elif choice == 2:
            see_grades(cursor, uid, cid)
        elif choice == 3:
            see_certificate(cursor, uid, cid)
        elif choice == 4:
            return


def list_modules(conn, cursor, uid, cid):
    query = """
        SELECT mid, name, weight, summary
        FROM modules
        WHERE cid = ?
        ORDER BY mid
    """

    cursor.execute(query, (cid,))
    rows = cursor.fetchall()

    if not rows:
        print("No modules found.")
        return

    cursor.execute(query, (cid,))
    show_paginated(cursor, 5)

    mid_input = input("Enter a mid to see lessons, or press Enter to return: ").strip()
    if mid_input.isdigit():
        list_lessons(conn, cursor, uid, cid, int(mid_input))


def list_lessons(conn, cursor, uid, cid, mid):
    query = """
        SELECT
            l.lid,
            l.title,
            l.duration,
            CASE
                WHEN EXISTS (
                    SELECT 1
                    FROM completion c
                    WHERE c.uid = ?
                      AND c.cid = l.cid
                      AND c.mid = l.mid
                      AND c.lid = l.lid
                )
                THEN 'Completed'
                ELSE 'Not Completed'
            END AS status
        FROM lessons l
        WHERE l.cid = ? AND l.mid = ?
        ORDER BY l.lid
    """

    cursor.execute(query, (uid, cid, mid))
    rows = cursor.fetchall()

    if not rows:
        print("No lessons found.")
        return

    cursor.execute(query, (uid, cid, mid))
    show_paginated(cursor, 5)

    lid_input = input("Enter a lid to view lesson details, or press Enter to return: ").strip()
    if lid_input.isdigit():
        lesson_detail(conn, cursor, uid, cid, mid, int(lid_input))


def lesson_detail(conn, cursor, uid, cid, mid, lid):
    cursor.execute("""
        SELECT cid, mid, lid, title, duration, content
        FROM lessons
        WHERE cid = ? AND mid = ? AND lid = ?
    """, (cid, mid, lid))
    row = cursor.fetchone()

    if row is None:
        print("Lesson not found.")
        return

    cursor.execute("""
        SELECT 1
        FROM completion
        WHERE uid = ? AND cid = ? AND mid = ? AND lid = ?
        LIMIT 1
    """, (uid, cid, mid, lid))
    completed = cursor.fetchone() is not None

    status = "Completed" if completed else "Not Completed"

    print("cid | mid | lid | title | duration | content | status")
    print(f"{row['cid']} | {row['mid']} | {row['lid']} | {row['title']} | "
          f"{row['duration']} | {row['content']} | {status}")

    if completed:
        print("This lesson is already completed.")
        return

    choice = caveman_menu("Lesson Options", [
        "Mark as complete",
        "Back"
    ])

    if choice == 1:
        cursor.execute("""
            INSERT INTO completion(uid, cid, mid, lid, ts)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (uid, cid, mid, lid))
        conn.commit()
        print("Lesson marked as complete.")


def see_grades(cursor, uid, cid):
    cursor.execute("""
        SELECT
            g.mid,
            m.name AS module_name,
            m.weight,
            g.grade,
            g.received_ts
        FROM grades g
        JOIN modules m
          ON m.cid = g.cid AND m.mid = g.mid
        JOIN (
            SELECT uid, cid, mid, MAX(received_ts) AS latest_ts
            FROM grades
            WHERE uid = ? AND cid = ?
            GROUP BY uid, cid, mid
        ) latest
          ON latest.uid = g.uid
         AND latest.cid = g.cid
         AND latest.mid = g.mid
         AND latest.latest_ts = g.received_ts
        WHERE g.uid = ? AND g.cid = ?
        ORDER BY g.mid
    """, (uid, cid, uid, cid))
    rows = cursor.fetchall()

    if not rows:
        print("final_grade = N/A")
        return

    print("mid | module_name | weight | grade | received_ts")
    total_weighted = 0
    total_weight = 0

    for row in rows:
        print(f"{row['mid']} | {row['module_name']} | {row['weight']} | {row['grade']} | {row['received_ts']}")
        total_weighted += row["grade"] * row["weight"]
        total_weight += row["weight"]

    if total_weight == 0:
        print("final_grade = N/A")
    else:
        final_grade = total_weighted / total_weight
        print(f"final_grade = {final_grade:.2f}")


def see_certificate(cursor, uid, cid):
    cursor.execute("""
        SELECT
            cert.cid,
            c.title AS course_title,
            cert.received_ts,
            cert.final_grade
        FROM certificates cert
        JOIN courses c ON c.cid = cert.cid
        WHERE cert.uid = ? AND cert.cid = ?
        ORDER BY cert.received_ts DESC
        LIMIT 1
    """, (uid, cid))
    row = cursor.fetchone()

    if row is None:
        print("No certificate found")
        return

    print("cid | course_title | received_ts | final_grade")
    print(f"{row['cid']} | {row['course_title']} | {row['received_ts']} | {row['final_grade']}")


def see_past_payments(cursor, uid):
    query = """
        SELECT
            p.ts,
            p.cid,
            c.title AS course_title,
            p.credit_card_no,
            p.expiry_date
        FROM payments p
        JOIN courses c ON c.cid = p.cid
        WHERE p.uid = ?
        ORDER BY p.ts DESC
    """

    cursor.execute(query, (uid,))
    rows = cursor.fetchall()

    if not rows:
        print("No payments found.")
        return

    print("ts | cid | course_title | masked card number | expiry_date")
    for row in rows:
        print(f"{row['ts']} | {row['cid']} | {row['course_title']} | "
              f"{mask_card(row['credit_card_no'])} | {row['expiry_date']}")
