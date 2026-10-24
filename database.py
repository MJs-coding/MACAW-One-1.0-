
import sqlite3
from pathlib import Path

# Store the database inside our PMJ folder
DB_PATH = Path(__file__).parent / "reservations.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=30)

    # Wait up to 30 seconds if another connection is writing
    conn.execute("PRAGMA busy_timeout = 30000")

    return conn



def create_database():
    with get_connection() as conn:

        # Improve simultaneous database access
        conn.execute("PRAGMA journal_mode=WAL")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS reservations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reservation_date TEXT NOT NULL,
                table_name TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                phone TEXT,
                guests INTEGER NOT NULL,
                package TEXT NOT NULL,
                notes TEXT DEFAULT '',
                UNIQUE(reservation_date, table_name)
            )
        """)

        # Check whether the notes column already exists
        columns = conn.execute(
            "PRAGMA table_info(reservations)"
        ).fetchall()

        column_names = [column[1] for column in columns]

        # Add notes to existing databases
        if "notes" not in column_names:
            conn.execute(
                "ALTER TABLE reservations ADD COLUMN notes TEXT DEFAULT ''"
            )

       
        # Add reservation status only if it does not exist
        current_columns = conn.execute(
            "PRAGMA table_info(reservations)"
        ).fetchall()

        current_column_names = [
            column[1] for column in current_columns
        ]

        
        if "status" not in current_column_names:
            conn.execute("""
                ALTER TABLE reservations
                ADD COLUMN status TEXT NOT NULL
                DEFAULT 'reserved'
                CHECK (status IN ('reserved', 'checked_in'))
            """)

        # Add table details and payment fields
        new_columns = {
            "waiter": "TEXT DEFAULT ''",
            "bottle_beer_selection": "TEXT DEFAULT ''",
            "charge": "REAL DEFAULT 0",
            "deposit": "REAL DEFAULT 0",
            "cash": "REAL DEFAULT 0",
            "credit": "REAL DEFAULT 0",
        }

        for column_name, column_definition in new_columns.items():
            if column_name not in current_column_names:
                conn.execute(
                    f"ALTER TABLE reservations "
                    f"ADD COLUMN {column_name} {column_definition}"
                )




def add_reservation(date, table, name, phone, guests, package, notes=""):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO reservations
            (reservation_date, table_name, customer_name,
             phone, guests, package, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (date, table, name, phone, guests, package, notes))



def get_reservation(date, table):
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        result = conn.execute("""
            SELECT * FROM reservations
            WHERE reservation_date = ?
            AND table_name = ?
        """, (date, table)).fetchone()

        return dict(result) if result else None


def cancel_reservation(date, table):
    with get_connection() as conn:
        conn.execute("""
            DELETE FROM reservations
            WHERE reservation_date = ?
            AND table_name = ?
        """, (date, table))


def count_reservations(date):
    with get_connection() as conn:
        result = conn.execute("""
            SELECT COUNT(*) FROM reservations
            WHERE reservation_date = ?
        """, (date,)).fetchone()

        return result[0]


def get_reservations_by_date(date):
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row

        results = conn.execute("""
            SELECT
                table_name AS "Table",
                customer_name AS "Customer",
                phone AS "Phone",
                guests AS "Guests",
                package AS "Package",
                status AS "Status"
            FROM reservations
            WHERE reservation_date = ?
            ORDER BY table_name
        """, (date,)).fetchall()

        return [dict(row) for row in results]


def update_reservation(date, table, name, phone, guests, package):
    with get_connection() as conn:
        conn.execute("""
            UPDATE reservations
            SET customer_name = ?,
                phone = ?,
                guests = ?,
                package = ?
            WHERE reservation_date = ?
              AND table_name = ?
        """, (name, phone, guests, package, date, table))



def move_reservation(date, old_table, new_table):
    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE reservations
            SET table_name = ?
            WHERE reservation_date = ?
              AND table_name = ?
              AND status = 'reserved'
        """, (new_table, date, old_table))

        if cursor.rowcount == 0:
            raise ValueError(
                "Reservation not found or already checked in. "
                "Undo check-in before moving this reservation."
            )


def update_reservation_notes(date, table, notes):
    with get_connection() as conn:
        conn.execute("""
            UPDATE reservations
            SET notes = ?
            WHERE reservation_date = ?
              AND table_name = ?
        """, (notes, date, table))


def create_backup():
    from io import BytesIO

    backup_file = BytesIO()

    # Create a consistent SQLite backup
    with get_connection() as source:
        backup = sqlite3.connect(":memory:")
        try:
            source.backup(backup)

            # Export the backup as database bytes
            backup.serialize(name="main")
            backup_file.write(backup.serialize())
        finally:
            backup.close()

    backup_file.seek(0)
    return backup_file.getvalue()


def check_in_reservation(date, table):
    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE reservations
            SET status = 'checked_in'
            WHERE reservation_date = ?
              AND table_name = ?
              AND status = 'reserved'
        """, (date, table))

        return cursor.rowcount == 1


def undo_check_in(date, table):
    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE reservations
            SET status = 'reserved'
            WHERE reservation_date = ?
              AND table_name = ?
              AND status = 'checked_in'
        """, (date, table))

        return cursor.rowcount == 1

def update_reservation_payment_details(
    date, table, waiter, bottle_beer_selection,
    charge, deposit, cash, credit
):
    with get_connection() as conn:
        conn.execute("""
            UPDATE reservations
            SET waiter = ?,
                bottle_beer_selection = ?,
                charge = ?,
                deposit = ?,
                cash = ?,
                credit = ?
            WHERE reservation_date = ?
              AND table_name = ?
        """, (
            waiter,
            bottle_beer_selection,
            charge,
            deposit,
            cash,
            credit,
            date,
            table
        ))

def update_reservation_guests(date, table, guests):
    with get_connection() as conn:
        conn.execute("""
            UPDATE reservations
            SET guests = ?
            WHERE reservation_date = ?
              AND table_name = ?
        """, (guests, date, table))