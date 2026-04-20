#import sqlite3
from datetime import datetime, timedelta
from database import get_connection
from misc import caveman_menu, _show_rows


def instructor_menu(conn, uid):
    while True:
        option = caveman_menu("Instructor Menu",["Update course","Override enrollment","Course statistics","Logout","Exit"])
        
        if option == 1:
            update_course(conn, uid)
        elif option == 2:
            override_enroll(conn, uid)
        elif option == 3:
            course_stats(conn, uid)
        elif option == 4:
            return "logout"
        elif option == 5:
            return "exit"
        else:
            print("Invalid option")
                
#Update course function

def update_course(conn, uid):
    c = conn.cursor()
    
    c.execute("""SELECT co.cid, co.title, co.category, co.price, co.pass_grade, co.max_students, 
                  COUNT(e2.uid) as current_enrollment
              FROM courses co
              JOIN enrollments e ON co.cid = e.cid 
              LEFT JOIN enrollments e2 ON co.cid = e2.cid AND e2.role='Student' 
                  AND CURRENT_TIMESTAMP BETWEEN e2.start_ts AND e2.end_ts 
              WHERE e.uid = ? AND e.role = 'Instructor'
              GROUP BY co.cid """, (uid,))
    courses = c.fetchall()
    
    if not courses:
        print("You do not teach any courses yet")
        return
    
    print("\nYou teach these courses:")
    _show_rows(courses, courses[0].keys())
#    for course in courses:
#        print(course)
        
    #Select the course and update the course
    cid = int(input("\nEnter the course to update by course id: "))

    # Verify that the course is taught by this instructor
    course_cids = [course['cid'] for course in courses]
    if cid not in course_cids:
        print("You do not teach that course")
        return

    c.execute("SELECT price, pass_grade, max_students FROM courses WHERE cid=? LIMIT 1", (cid,))
    price, pass_grade, max_students = c.fetchone()

    new_price = input("New price [press Enter to skip]: ")
    if len(new_price) == 0:
        new_price = price
    else:
        new_price = float(new_price)

    updated_pass_grade = False
    new_pass_grade = input("New pass grade [press Enter to skip]: ")
    if len(new_pass_grade) == 0:
        new_pass_grade = pass_grade
    else:
        new_pass_grade = float(new_pass_grade)
        updated_pass_grade = True

    new_max_students = input("New maximum students [press Enter to skip]: ")
    if len(new_max_students) == 0:
        new_max_students = max_students
    else:
        new_max_students = int(new_max_students)
    
    c.execute("""UPDATE courses
              SET price=?, pass_grade=?, max_students=? 
              WHERE cid=? """, (new_price,new_pass_grade,new_max_students,cid))
              
    conn.commit()
    
    if updated_pass_grade:
        added_cert, removed_cert = update_certificates(conn, cid)
    else:
        added_cert = 'N/A'
        removed_cert = 'N/A'

    print("\nUpdate Summary")
    print("cid:", cid)
    print("price:", new_price)
    print("pass_grade:", new_pass_grade)
    print("max_students:", new_max_students)
    print("certificates_added:", added_cert)
    print("certificates_removed:", removed_cert)
    
  

# Update certificates based on the updated pass grade rule, and return added & removed certificate count.
# This is Tommy's version of the function. Tommy wrote this because Hero's version was failing multiple tests.
def update_certificates(conn, cid):
    c = conn.cursor()

    c.execute("SELECT pass_grade FROM courses WHERE cid=? LIMIT 1", (cid, ))
    pass_grade = c.fetchone()[0]

    # Get certificates to add
    c.execute("""
WITH active_students AS (

    SELECT uid, cid, start_ts, end_ts
    FROM enrollments
    WHERE cid = ? AND role = 'Student'
    AND CURRENT_TIMESTAMP BETWEEN start_ts AND end_ts

), all_lessons_completed AS (

    -- Students who have completed all lessons
    -- All active students EXCEPT those who missed a lesson
    SELECT uid FROM active_students

    EXCEPT

    SELECT s.uid FROM active_students s, lessons l
    WHERE s.cid = l.cid
    AND NOT EXISTS (
        SELECT * FROM completion c
        WHERE c.uid = s.uid AND c.cid = l.cid AND c.mid = l.mid AND c.lid = l.lid
        AND c.ts BETWEEN s.start_ts AND s.end_ts -- Lesson completed during active enrollment
    )

), final_grades AS (

    -- Calculate each active student's final grade

    SELECT g.uid, SUM(g.grade * m.weight) / SUM(m.weight) AS final_grade
    FROM grades g, modules m, active_students s
    WHERE g.cid = m.cid AND g.mid = m.mid
      AND g.cid = s.cid AND g.uid = s.uid
      AND g.received_ts BETWEEN s.start_ts AND s.end_ts -- Grade received during active enrollment
    GROUP BY g.uid

)

-- All qualifying students who do not already have certificates

SELECT s.cid, s.uid, f.final_grade
FROM active_students s, all_lessons_completed lc, final_grades f
WHERE s.uid = lc.uid AND s.uid = f.uid
AND f.final_grade >= ?
AND NOT EXISTS (
    SELECT * FROM certificates ce
    WHERE ce.cid = s.cid AND ce.uid = s.uid
      AND ce.received_ts BETWEEN s.start_ts AND s.end_ts -- Certificate received during active enrollment
)

    """, (cid, pass_grade))
    certs_to_add = c.fetchall()

    # Get certificates to remove
    c.execute("""
WITH active_students AS (

    SELECT uid, cid, start_ts, end_ts
    FROM enrollments
    WHERE cid = ? AND role = 'Student'
    AND CURRENT_TIMESTAMP BETWEEN start_ts AND end_ts

), missed_lessons AS (

    -- Students who have missed lessons

    SELECT DISTINCT s.uid FROM active_students s, lessons l
    WHERE s.cid = l.cid
    AND NOT EXISTS (
        SELECT * FROM completion c
        WHERE c.uid = s.uid AND c.cid = l.cid AND c.mid = l.mid AND c.lid = l.lid
        AND c.ts BETWEEN s.start_ts AND s.end_ts -- Lesson completed during active enrollment
    )

), final_grades AS (

    -- Calculate each active student's final grade

    SELECT g.uid, SUM(g.grade * m.weight) / SUM(m.weight) AS final_grade
    FROM grades g, modules m, active_students s
    WHERE g.cid = m.cid AND g.mid = m.mid
      AND g.cid = s.cid AND g.uid = s.uid
      AND g.received_ts BETWEEN s.start_ts AND s.end_ts -- Grade received during active enrollment
    GROUP BY g.uid

), failed_students AS (

    -- Students who shouldn't have certificates
    -- Students who missed lessons UNION students who got a failing grade

    SELECT s.*
    FROM active_students s, missed_lessons lm
    WHERE s.uid = lm.uid

    UNION

    SELECT s.*
    FROM active_students s, final_grades f
    WHERE s.uid = f.uid AND final_grade < ?

)

-- Certificates belonging to students who shouldn't have them

SELECT ce.cid, ce.uid, ce.received_ts
FROM certificates ce, failed_students fs
WHERE fs.uid = ce.uid AND fs.cid = ce.cid
AND ce.received_ts BETWEEN fs.start_ts AND fs.end_ts -- During active enrollment period
    """, (cid, pass_grade))
    certs_to_remove = c.fetchall()

    for row in certs_to_add:
        c.execute("INSERT INTO certificates (cid, uid, final_grade) VALUES (?, ?, ?)", row)

    for row in certs_to_remove:
        c.execute("DELETE FROM certificates WHERE cid=? AND uid=? AND received_ts=?", row)

    conn.commit()

    return len(certs_to_add), len(certs_to_remove)


#Update the certificates based on the updated pass grade rule to get the number of added and removed certificates    
# This is the original version written by Hero.
#def update_certificates(conn, cid):
#    c = conn.cursor()
    
#    c.execute("""SELECT pass_grade FROM courses WHERE cid=?""", (cid, ))
#    pass_grade = c.fetchone()[0]
    
    #Get the list of active students
#    c.execute("""SELECT uid 
#              FROM enrollments
#              WHERE cid=? AND role='Student' 
#              AND CURRENT_TIMESTAMP BETWEEN start_ts AND end_ts""", (cid, ))
#    students = c.fetchall()
    
#    added_cert = 0
#    removed_cert = 0
    
#    for s in students:
#        uid = s[0]
#        final_grade = calculate_final_grade(conn, uid,cid)
        
#        if final_grade is None:
#            continue
        
#        if final_grade>= pass_grade:
#            c.execute("""SELECT 1 FROM certificates WHERE cid=? AND uid=?""", (cid,uid))
#            if c.fetchone() is None :
#                c.execute("""INSERT INTO certificates (cid, uid, received_ts, final_grade)
#                          VALUES (?, ?, CURRENT_TIMESTAMP, ?)""", (cid, uid, final_grade))
#                added_cert += 1

#        else:
#            c.execute("""DELETE FROM certificates 
#                      WHERE cid=? AND uid=?""", (cid,uid))
                      
#            if c.rowcount > 0:
#                removed_cert += 1
                
#    conn.commit()
    
#    return added_cert, removed_cert

#Calculate the final grade which is used to get the certificates above
def calculate_final_grade(conn, uid,cid):
    c = conn.cursor()
    
    c.execute("""SELECT g.grade, m.weight
              FROM grades g JOIN modules m ON g.cid = m.cid AND g.mid = m.mid
              WHERE g.uid=? AND g.cid=?""", (uid,cid))
    rows = c.fetchall()
    
    if not rows:
        return None
    
    total = 0
    weight_sum = 0
    
    for grade, weight in rows:
        total += grade * weight
        weight_sum += weight


    if weight_sum == 0:
        return None

    return total / weight_sum
    
#Override enrollment fucntion

def override_enroll(conn, uid):
    c = conn.cursor()

    c.execute("""SELECT cid
              FROM enrollments
              WHERE uid = ? AND role = 'Instructor'
              """, (uid,))
    courses = c.fetchall()
    if not courses:
        print("You do not teach any courses yet")
        return

    course_cids = [course['cid'] for course in courses]
    
    cid = int(input("Enter course id: "))
    if cid not in course_cids:
        print("You do not teach that course")
        return

    student_uid = input("Enter student uid: ")
    
    c.execute("""SELECT name FROM users WHERE uid=? AND role='Student'""", (student_uid, ))
    student = c.fetchone()
    if student is None:
        print("Invalid student id")
        return
    
    #Check for active enrollments
    c.execute("""SELECT 1 FROM enrollments WHERE cid=? AND uid=? AND role='Student'
              AND CURRENT_TIMESTAMP BETWEEN start_ts AND end_ts """, (cid, student_uid))
    if  c.fetchone():
        print("Student is already actively enrolled.")
        return
    
    start_ts = datetime.now()
    end_ts= start_ts + timedelta(days=365)
    
    c.execute("""INSERT INTO enrollments (cid, uid, start_ts, end_ts, role)
              VALUES (?, ?, ?, ?, 'Student') """, (cid, student_uid, start_ts, end_ts))
        
    c.execute("""INSERT INTO payments (uid, cid, ts, credit_card_no, expiry_date)
              VALUES (?, ?, CURRENT_TIMESTAMP, '0000000000000000', '12/2026')
              """, (student_uid, cid))
    
    conn.commit()
    
    c.execute("""SELECT title FROM courses WHERE cid=?""", (cid, ))
    course_title = c.fetchone()[0]
    
    print("\nOverride Successful")
    print("cid: ", cid)
    print("course_title: ", course_title)
    print("uid: ", student_uid)
    print("student_name: ", student[0])
    print("start_ts: ", start_ts)


#Course statistics function

def course_stats(conn, uid):
    c = conn.cursor()
    
    c.execute("""SELECT co.cid, co.title
              FROM courses co
              JOIN enrollments e ON co.cid=e.cid WHERE e.uid=? AND e.role='Instructor'  
              """, (uid, ))
    courses_taught = c.fetchall()
    
    for cid,title in courses_taught:
        
        active_courses = get_active_courses(conn,cid)
        completion_rate = get_completion_rate(conn,cid)
        avg_grade = calculate_average_grade(conn,cid)
        
        print("cid: ", (cid), "title: ", (title), "active_enrollment: ", (active_courses),
              "completion_rate: ", (completion_rate), "average_final_grade: ", (avg_grade))
        

        
#Get the number of active student enrollment courses
def get_active_courses(conn, cid):
    c = conn.cursor()
    
    c.execute("""SELECT COUNT(uid) FROM enrollments 
              WHERE cid=? AND role='Student' AND CURRENT_TIMESTAMP BETWEEN start_ts AND end_ts 
              """, (cid, ))
    
    number_of_active = c.fetchone()[0]
    

    return number_of_active

#Get the percentage of actively enrolled students who have completed all lessons inm the course
def get_completion_rate(conn, cid):          
    c = conn.cursor()
    
    #Get the total numebr of students
    c.execute("""SELECT COUNT(uid) FROM enrollments 
              WHERE cid=? AND role='Student' AND CURRENT_TIMESTAMP BETWEEN start_ts AND end_ts
              """, (cid, ))
              
    total_students = c.fetchone()[0]
    
    if total_students == 0:
        return 0
    
    #Get the number of all students who have completed all lessons in the course
    c.execute("""SELECT COUNT(DISTINCT com1.uid) 
              FROM completion com1 JOIN modules m ON com1.cid = m.cid
              WHERE com1.cid=? 
                  AND NOT EXISTS (
                   SELECT 1
                   FROM modules m2
                   LEFT JOIN completion com2 ON com2.uid = com1.uid AND com2.mid = m2.mid
                   WHERE m2.cid = ? AND com2.mid IS NULL)
                  """, (cid, cid))
    completed = c.fetchone()[0]
    
    
    percentage_complete = round((completed/total_students)*100, 2)
    return percentage_complete

#Get the average final grade of the students
def calculate_average_grade(conn, cid):
    c = conn.cursor()
    
    #Get all the grades for the specified course
    c.execute("""SELECT DISTINCT uid FROM grades WHERE cid=?""", (cid, ))
    students = c.fetchall()
    
    grades = []
    
    for s in students:
        g = calculate_final_grade(conn, s[0], cid)
        
        if g is not None:
            grades.append(g)
            
    
    if not grades:
        return "N/A"
    
    average = round(sum(grades)/len(grades), 2)
    return average
