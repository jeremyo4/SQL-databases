import sqlite3

def caveman_menu(title, option_list):
    """
    Displays a menu with a list of options, and returns which option was selected by the user.

    Example usage:
    >>> caveman_menu("Caveman Database Manager", ["Login", "Register", "Exit"])
    Caveman Database Manager
    1. Login
    2. Register
    3. Exit
    Enter a number: 2
    [caveman_menu returns 2]

    If you set one of the options to be None, then that option will not be shown.
    >>> caveman_menu("Navigation", ["Next", None, "Return to menu"])

    Navigation
    1. Next
    3. Return to menu
    Enter a number:
    """

    all_none = True
    for option in option_list:
        if option is not None:
            all_none = False
            break
    if all_none:
        raise ValueError("Cannot have all options be None")

    print(title)

    for i, item in enumerate(option_list):
        if item is not None:
            print(f"{i+1}. {item}")

    # Try to get input until valid input is received
    while True:
        choice = input("Enter a number: ")
        try:
            choice = int(choice)
        except ValueError:
            print("Please enter one of the numbers in the list")
            continue
        if choice < 1 or choice > len(option_list) or option_list[choice - 1] is None:
            print("Please enter one of the numbers in the list")
            continue
        break

    return choice


def _show_rows(rows, col_names):
    """
    Helper function used by show_paginated that pretty-prints rows fetched from a query.

    Example output:

    mid    name              weight  summary
    12345  Introduction      0.00    Unga bunga
    24680  Smash with Rock   0.10    How smash with rock
    38447  Smash with Stick  0.10    How smash with big stick
    56789  Hunting           0.15    Smash animal with rock and stick
    76773  Fire              0.15    Smash rock with rock
    44352  Caveman on fire   0.20    Help
    31991  Dead              0.30    
    """

    # Figure out how wide each column should be

    col_widths = []
    for col_name in col_names:
        col_widths.append(len(col_name))

    for row in rows:
        for i in range(len(row)):
            if row[i] is not None: # Ignore empty entries
                item_width = len(str(row[i]))
                if item_width > col_widths[i]:
                    col_widths[i] = item_width

    # Print the column names
    for i in range(len(col_names)):
        print(f"{col_names[i]:<{col_widths[i]}}", end="  ")
    print("\n", end="")

    # Print the rows
    for row in rows:
        for i in range(len(row)):
            if row[i] is None:
                print(" "*col_widths[i], end="  ") # Avoid passing None to format string
            else:
                print(f"{row[i]:<{col_widths[i]}}", end="  ")
        print("\n", end="")


def show_paginated(cursor, rows_per_page = 5):
    """
    Pretty-prints query results in a paginated format, with Next and Prev navigation. Returns nothing.

    Example usage:
    >>> res = cur.execute("SELECT mid, name, weight, summary FROM modules WHERE cid = ?", (cid,))
    >>> show_paginated(res)

    mid    name              weight  summary
    12345  Introduction      0.00    Unga bunga
    24680  Smash with Rock   0.10    How smash with rock
    38447  Smash with Stick  0.10    How smash with big stick
    56789  Hunting           0.15    Smash animal with rock and stick
    76773  Fire              0.15    Smash rock with rock

    1. Next
    3. Return to menu
    Enter a number: 2

    mid    name              weight  summary
    44352  Caveman on fire   0.20    Help
    31991  Dead              0.30    

    2. Prev
    3. Return to menu
    Enter a number: 3
    [show_paginated returns]

    Note: If you pass rows_per_page = 0, all results will be displayed in a single page without pagination.
    """

    if rows_per_page < 0:
        raise ValueError("rows_per_page argument cannot be negative")

    # Fetch first page of rows, and put them in a buffer
    # Rather than fetch all rows at once, we will fetch them as needed as the user presses Next
    if rows_per_page > 0:
        rows = cursor.fetchmany(rows_per_page)
    else:
        rows = cursor.fetchall()

    col_names = [d[0] for d in cursor.description]

    page_top = 0 # Index of 1st row on page

    end_reached = False # Whether we've fetched the last row yet
    if rows_per_page == 0:
        end_reached = True

    while True:

        # Fetch next page in advance so that we can tell whether Next button should be disabled.
        if (not end_reached) and page_top + rows_per_page >= len(rows):
            new_rows = cursor.fetchmany(rows_per_page)
            if len(new_rows) == 0:
                end_reached = True
            else:
                rows += new_rows

        # Get this page of results, and pretty-print them using the helper function
        page = rows[page_top:page_top+rows_per_page]
        _show_rows(page, col_names)
        print("\n", end="")

        # Disable previous and next buttons if necessary
        option_list = ["Next", "Prev", "Return to menu"]
        if page_top == 0:
            option_list[1] = None
        if end_reached and page_top + rows_per_page >= len(rows):
            option_list[0] = None

        # Display the navigation menu and perform the selected action
        choice = caveman_menu("Navigation", option_list)
        print("\n", end="")
        if choice == 1:
            page_top += rows_per_page # Next
        elif choice == 2:
            page_top -= rows_per_page # Prev
        else:
            return
