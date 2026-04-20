from misc import caveman_menu

def admin_menu(conn, cursor, uid):
    while True:
        option = caveman_menu("Admin Menu",["Top 5 courses by active enrollment", "Payment counts per course", "Logout", "Exit"])
    
        if option == 1:
            top_5_courses(cursor)
        elif option == 2:
            payment_count(cursor)
        elif option == 3:
            return "logout"
        elif option == 4:
            return "exit"
    
#def platform_statistics():
    
def top_5_courses(cursor):
    
    cursor.execute("""SELECT c.cid, c.title, COUNT(e.uid) AS active_enrollment
                      FROM courses c 
                      LEFT JOIN enrollments e ON e.cid = c.cid AND e.role = 'Student' 
                          AND CURRENT_TIMESTAMP BETWEEN start_ts AND end_ts 
                      GROUP BY c.cid
                      ORDER BY active_enrollment DESC
                      LIMIT 5 """) 
    result = cursor.fetchall()
        
    print("\nTop 5 Courses By Active Enrollment")
    print(f"{'cid':<5} {'Title':<30} {'Active Enrollment':<15}")
    if result:
        for row in result:
            print(f"{row[0]:<5} {row[1]:<30} {row[2]:<15}")
        else:
            print("No courses found")
            
def payment_count(cursor):
    
    cursor.execute("""SELECT c.cid, c.title, COUNT(p.uid) AS payment_count
                   FROM courses c
                   LEFT JOIN payments p ON p.cid = c.cid
                   GROUP BY c.cid
                   ORDER BY payment_count DESC""")
    payments = cursor.fetchall()
    
    print("\nPayment Counts Per Course")
    print(f"{'cid':<5} {'Title':<30} {'Payment Count':<15}")
    
    if payments:
        for p in payments:
            print(f"{p[0]:<5} {p[1]:<30} {p[2]:<15}")
    else:
        print("No payment records found")
