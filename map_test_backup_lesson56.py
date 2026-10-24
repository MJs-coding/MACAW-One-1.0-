import sqlite3
import streamlit as st
from auth import create_auth_database, authenticate
from datetime import date

from floorplan import (
    TABLES,
    create_floorplan,
    get_clicked_table
)


from database import (
    create_database,
    get_reservation,
    get_reservations_by_date,
    add_reservation,
    cancel_reservation,
    update_reservation,
    move_reservation,
    update_reservation_notes,
    create_backup
)



from streamlit_image_coordinates import streamlit_image_coordinates

st.set_page_config(
    page_title="Margarita Jones Floor Plan",
    layout="wide"
)

create_database()

# Initialize authentication
create_auth_database()

# Remember the logged-in user
if "user" not in st.session_state:
    st.session_state.user = None

# Show login screen if nobody is signed in
if st.session_state.user is None:
    st.title("🦜 Margarita Jones")
    st.subheader("Staff Login")

    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input(
            "Password",
            type="password"
        )

        login = st.form_submit_button("Sign In")

        if login:
            user = authenticate(username, password)

            if user:
                st.session_state.user = user
                st.rerun()
            else:
                st.error("Incorrect username or password.")

    st.stop()

# Current user's permission level
current_user = st.session_state.user
current_role = current_user["role"]


# Permission settings
can_manage_reservations = current_role in ("admin", "manager")
can_download_backups = current_role == "admin"


# Check permissions before changing reservations
def require_manager():
    if not can_manage_reservations:
        st.error("You do not have permission to modify reservations.")
        st.stop()


# Logout button
with st.sidebar:
    st.write(f"Signed in as: {current_user['username']}")
    st.write(f"Role: {current_role.title()}")

    if st.button("Log Out"):
        st.session_state.user = None
        st.rerun()

st.title("🦜 Margarita Jones")
st.subheader("Interactive Floor Plan Test")



# Download a backup of all reservations
if can_download_backups:
    with st.expander("💾 Database Backup"):
        from datetime import datetime

        backup_date = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

        st.download_button(
            label="⬇️ Download Database Backup",
            data=create_backup(),
            file_name=f"reservations_backup_{backup_date}.db",
            mime="application/octet-stream"
        )

        st.caption(
            "Save this file somewhere safe. "
            "It contains reservations for all dates."
        )



# Choose reservation night
selected_date = st.date_input(
    "Select Reservation Night",
    value=date(2026, 10, 30)
)


date_key = selected_date.isoformat()

# Remember which table is selected
if "selected_table" not in st.session_state:
    st.session_state.selected_table = None

# Detect when the reservation date changes
if st.session_state.get("previous_date") != date_key:
    st.session_state.previous_date = date_key
    st.session_state.selected_table = None
    st.session_state.map_version = (
        st.session_state.get("map_version", 0) + 1
    )




# Get all reservations for the selected night
nightly_reservations = get_reservations_by_date(date_key)

# Build a set of reserved table names
reserved_tables = {
    booking["Table"]
    for booking in nightly_reservations
}


# Reservation summary
total_tables = len(TABLES)
reserved_count = len(reserved_tables)
available_count = total_tables - reserved_count

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Total Tables", total_tables)

with col2:
    st.metric("Reserved", reserved_count)

with col3:
    st.metric("Available", available_count)

st.divider()


# Responsive layout
map_column, reservations_column = st.columns(
    [1.4, 1],
    gap="large"
)



# Draw the map
floorplan = create_floorplan(
    reserved_tables=reserved_tables,
    selected_table=st.session_state.selected_table
)



with map_column:
    st.subheader("Floor Plan")

    coordinates = streamlit_image_coordinates(
        floorplan,
        use_column_width=True,
        key=f"floorplan_{st.session_state.map_version}"
    )


# Live reservations — automatically refresh every 5 seconds
@st.fragment(run_every="5s")
def live_reservations_panel():
    with reservations_column:
        st.subheader("Live Reservations")

        live_bookings = get_reservations_by_date(date_key)


        # Search reservations for the selected night
        search_query = st.text_input(
            "Search Reservations",
            placeholder="Name, phone number, or table...",
            key="reservation_search"
        ).strip().lower()

        sections = {
            "VIP A": [f"VIP A{i}" for i in range(1, 7)],
            "VIP B": [f"VIP B{i}" for i in range(1, 7)],
            "VIP C": [f"VIP C{i}" for i in range(1, 5)],
            "VIP D": [f"VIP D{i}" for i in range(1, 4)],
            "VIP E": [f"VIP E{i}" for i in range(1, 3)],
            "M Tables": (
                [f"M{i}" for i in range(1, 5)]
                + [f"M{i}" for i in range(11, 18)]
            ),
        }

        # Organize reservations by table
        reservations_lookup = {
            booking["Table"]: booking
            for booking in live_bookings
        }

        
        for section_name, table_names in sections.items():

            # All reservations in this section
            all_section_bookings = [
                reservations_lookup[table]
                for table in table_names
                if table in reservations_lookup
            ]

            # Show only reservations matching the search
            section_bookings = [
                booking
                for booking in all_section_bookings
                if (
                    not search_query
                    or search_query in str(booking["Customer"]).lower()
                    or search_query in str(booking["Phone"] or "").lower()
                    or search_query in str(booking["Table"]).lower()
                )
            ]

            # Hide sections without matches during a search
            if search_query and not section_bookings:
                continue


            
            with st.expander(
                f"{section_name} — {len(section_bookings)}/{len(table_names)} Reserved",
                expanded=True
            ):
                if not section_bookings:
                    st.caption("No reservations yet.")
                else:
                    
                    for booking in section_bookings:
                        st.markdown(
                            f"**{booking['Table']} — {booking['Customer']}**  \n"
                            f"<small>{booking['Guests']} guests · "
                            f"{booking['Package']}</small>",
                            unsafe_allow_html=True
                        )


                    
live_reservations_panel()
# Reservation pop-up
@st.dialog("VIP Reservation")
def reservation_popup(table):
    booking = get_reservation(date_key, table)


    # Staff can only view reservation information
    if current_role == "staff":
        st.subheader(table)
        st.caption(f"Reservation Night: {selected_date}")

        if booking:
            st.success("This table is reserved.")
            st.write("Customer:", booking["customer_name"])
            st.write("Guests:", booking["guests"])
            st.write("Package:", booking["package"])

        else:
            st.info("This table is available.")

        return

    st.subheader(table)
    st.caption(f"Reservation Night: {selected_date}")

    
    if booking:
        st.success("This table is reserved.")

        st.write("Customer:", booking["customer_name"])
        st.write("Phone:", booking["phone"])
        st.write("Guests:", booking["guests"])
        st.write("Package:", booking["package"])

        # Reservation notes and special requests
        st.markdown("**📝 Reservation Notes**")

        with st.form("reservation_notes_form"):
            notes = st.text_area(
                "Special Requests / Instructions",
                value=booking["notes"] or "",
                placeholder="Birthday, bottle preference, arrival time...",
                height=100
            )

            save_notes = st.form_submit_button("💾 Save Notes")

           
            if save_notes:
                require_manager()

                update_reservation_notes(
                    date_key,
                    table,
                    notes
                )


                st.session_state.map_version += 1
                st.rerun()


        # Edit or cancel controls
        if st.button("✏️ Edit Reservation"):
            st.session_state.editing_table = table

        if st.session_state.get("editing_table") == table:
            with st.form("edit_booking_form"):
                name = st.text_input(
                    "Customer Name",
                    value=booking["customer_name"]
                )

                phone = st.text_input(
                    "Phone Number",
                    value=booking["phone"] or ""
                )

                guests = st.number_input(
                    "Number of Guests",
                    min_value=1,
                    value=booking["guests"]
                )

                packages = [
                    "Bottle Package",
                    "Beer Package",
                    "Other"
                ]

                current_package = booking["package"]
                if current_package not in packages:
                    packages.append(current_package)

                package = st.selectbox(
                    "Package",
                    packages,
                    index=packages.index(current_package)
                )

                
                if st.form_submit_button("💾 Save Changes"):
                    require_manager()

                    if not name.strip():
                        st.error("Please enter a customer name.")
                    else:
                        update_reservation(
                            date_key,
                            table,
                            name.strip(),
                            phone,
                            guests,
                            package
                        )

                        st.session_state.editing_table = None
                        st.session_state.selected_table = None
                        st.rerun()

        # Move reservation to another available table
        if st.button("🔄 Move Reservation"):
            st.session_state.moving_table = table

        if st.session_state.get("moving_table") == table:

            available_tables = sorted(
                [
                    table_name
                    for table_name in TABLES
                    if table_name not in reserved_tables
                ]
            )

            if not available_tables:
                st.warning("No available tables for this night.")
            else:
                with st.form("move_booking_form"):
                    new_table = st.selectbox(
                        "Move to Table",
                        available_tables
                    )

                    confirmed = st.form_submit_button(
                        "Confirm Table Move"
                    )

                    
                    if confirmed:
                        require_manager()
                        try:
                            move_reservation(
                                date_key,
                                table,
                                new_table
                            )

                            st.session_state.moving_table = None
                            st.session_state.editing_table = None
                            st.session_state.selected_table = None

                            # Reset map click state
                            st.session_state.map_version += 1

                            st.rerun()

                        except sqlite3.IntegrityError:
                            st.error(
                                "That table has already been reserved."
                            )

        
        if st.button("🗑️ Cancel Reservation"):
            require_manager()
            cancel_reservation(date_key, table)
            st.session_state.editing_table = None
            st.session_state.selected_table = None
            st.rerun()


    else:
        with st.form("popup_booking_form"):
            name = st.text_input("Customer Name")
            phone = st.text_input("Phone Number")
            guests = st.number_input(
                "Number of Guests",
                min_value=1,
                value=4
            )
            package = st.selectbox(
                "Package",
                ["Bottle Package", "Beer Package", "Other"]
            )

            notes = st.text_area(
                "📝 Special Requests / Notes",
                placeholder="Birthday, preferred bottle, arrival time...",
                height=100
            )

            submitted = st.form_submit_button(
                "Confirm Reservation"
            )

            if submitted:
                require_manager()

                if not name.strip():
                    st.error("Please enter a customer name.")
                else:

                    try:
                        
                        add_reservation(
                            date_key,
                            table,
                            name.strip(),
                            phone,
                            guests,
                            package,
                            notes
                        )
                        st.session_state.selected_table = None
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("This table is already reserved.")





if coordinates:
    displayed_width = coordinates.get("width")

    if displayed_width:
        scale = floorplan.width / displayed_width
    else:
        scale = 1

    original_x = coordinates["x"] * scale
    original_y = coordinates["y"] * scale

    clicked_table = get_clicked_table(
        original_x,
        original_y
    )

    if clicked_table:
        st.session_state.selected_table = clicked_table
        reservation_popup(clicked_table)
