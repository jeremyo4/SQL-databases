import sqlite3
import datetime
from getpass import getpass
import sys

import misc
import database

import student
import instructors
import admins

def main():

    conn = database.get_connection(sys.argv[1])
    cur = conn.cursor()

    while True: # If someone logs out, we want to display the login menu again

        # Login menu

        print(
"""
 _____   _____   _   _   _____   _      _   _____   _   _
|  ___| |  _  | | | | | |  ___| | \    / | |  _  | | \ | |
| |     | |_| | | | | | | |__   |  \  /  | | |_| | |  \| |
| |     |  _  | \ \ / / |  __|  |   \/   | |  _  | |     |
| |___  | | | |  \ V /  | |___  | |\  /| | | | | | | |\  |
|_____| |_| |_|   \_/   |_____| |_| \/ |_| |_| |_| |_| \_|

"""
        )

        print("CavebearTracks (Me Caveman)")

        # Repeatedly try to login until success is achieved
        while True:

            choice = misc.caveman_menu("Welcome", ["Login", "Register", "Exit"])

            if choice == 1: # Login

                # Attempt to login
                uid = input("UngabungaID: ")
                pwd = getpass("Password: ")
                res = cur.execute("SELECT * FROM users WHERE uid = ? AND pwd = ? LIMIT 1", (uid, pwd))
                user = res.fetchone()

                if user is None:
                    print("Incorrect UID or password")
                    continue

                else:
                    break # Login successful


            elif choice == 2: # Register

                # Attempt to register
                name = input("Name: ")

                # Ask for email and check if it already exists
                email = input("Email: ")
                res = cur.execute("SELECT * FROM users WHERE email = ? LIMIT 1", (email,))
                user = res.fetchone()
                if user is not None:
                    print("That email is already in use")
                    continue

                pwd = getpass("Password: ")
                pwd2 = getpass("Confirm password: ")

                if pwd != pwd2:
                    print("Passwords do not match")
                    continue

                cur.execute("INSERT INTO users (name, email, pwd, role) VALUES (?, ?, ?, ?)",
                    (name, email, pwd, 'Student')
                )
                conn.commit()
                uid = cur.lastrowid

                res = cur.execute("SELECT * FROM users WHERE uid = ? LIMIT 1", (uid,))
                user = res.fetchone()

                break

            else:
                print("Goodbye")
                conn.close()
                return

        if user['role'] == 'Student':
            choice = student.student_menu(conn, cur, user)

        elif user['role'] == 'Instructor':
            # Groupmate forgot to validate input. On invalid input, restart instructor menu instead of crashing program.
            while True:
                try:
                    choice = instructors.instructor_menu(conn, user['uid'])
                except ValueError: # Invalid input that would otherwise have caused a crash
                    print("Invalid input")
                    continue
                break

        else:
            choice = admins.admin_menu(conn, cur, user['uid'])

        if choice == 'logout':
            continue # Return to login menu
        elif choice == 'exit':
            break # Break out of loop

    conn.close()
    print("Goodbye")
    return

if __name__ == '__main__':
    main()
