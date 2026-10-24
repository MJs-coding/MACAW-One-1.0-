
# Margarita Jones Reservation System

tables = {
    "VIP A1": False,
    "VIP A2": False,
    "VIP B1": True,
    "VIP B2": False,
    "VIP C1": False
}

print("================================")
print("   MARGARITA JONES RESERVATIONS")
print("================================")

# Display all tables
for table, reserved in tables.items():
    if reserved:
        status = "RESERVED"
    else:
        status = "AVAILABLE"

    print(f"{table:<8} | {status}")

# Ask the user to select a table
print()
selected_table = input("Which table would you like to reserve? ")

# Check whether the table exists
if selected_table in tables:

    if tables[selected_table] == False:
        tables[selected_table] = True
        print(f"{selected_table} has been reserved!")

    else:
        print("Sorry, that table is already reserved.")

else:
    print("That table does not exist.")
