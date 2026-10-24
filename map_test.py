import sqlite3
import streamlit as st
from html import escape
from auth import (
    create_auth_database,
    authenticate,
    create_login_session,
    validate_login_session,
    revoke_login_session,
)

from streamlit_cookies_controller import CookieController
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
    update_reservation_payment_details,
    check_in_reservation,
    undo_check_in,
    create_backup,
    update_reservation_guests,
)




from streamlit_image_coordinates import streamlit_image_coordinates

st.set_page_config(
    page_title="Margarita Jones Floor Plan",
    layout="wide"
)

create_database()

# Initialize authentication
create_auth_database()

# Browser cookies for persistent login
cookies = CookieController(key="pmj_login_cookies")

# Remember the logged-in user
if "user" not in st.session_state:
    st.session_state.user = None

# Restore login from browser cookie
if st.session_state.user is None:
    saved_token = cookies.get("pmj_login")

    if saved_token:
        restored_user = validate_login_session(saved_token)

        if restored_user:
            st.session_state.user = restored_user

if st.session_state.user is None:
    st.image("margarita_logo.png", width=340)
    st.subheader("VIP Reservation Management")
    st.caption("Authorized Staff Access")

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
                token = create_login_session(user["username"])

                cookies.set(
                    "pmj_login",
                    token,
                    max_age=12 * 60 * 60
                )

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
        token = cookies.get("pmj_login")

        if token:
            revoke_login_session(token)

        cookies.remove("pmj_login")
        st.session_state.user = None
        st.rerun()

st.image("margarita_logo.png", width=360)
st.subheader("VIP Reservation Management")
st.caption("Staff Reservation Dashboard")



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
st.caption(selected_date.strftime("%A, %B %d, %Y"))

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



# Reservation counters — refresh every 5 seconds
@st.fragment(run_every="5s")
def live_reservation_counters():

    # Get the latest reservations for the selected night
    current_reservations = get_reservations_by_date(date_key)

    # Count all VIP tables
    total_tables = len(TABLES)

    # Count tables reserved but not yet seated
    reserved_count = sum(
        1
        for booking in current_reservations
        if booking["Status"] == "reserved"
    )

    # Count tables with seated customers
    checked_in_count = sum(
        1
        for booking in current_reservations
        if booking["Status"] == "checked_in"
    )

    # Available tables have no reservation
    available_count = (
        total_tables - reserved_count - checked_in_count
    )

    # Display four dashboard counters
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Tables", total_tables)

    with col2:
        st.metric("Available", available_count)

    with col3:
        st.metric("Reserved", reserved_count)

    with col4:
        st.metric("Checked In", checked_in_count)


# Display the automatically updating counters
live_reservation_counters()



st.divider()


# Responsive layout
map_column, reservations_column = st.columns(
    [1.4, 1],
    gap="large"
)




# Floor plan — automatically update every 15 seconds
@st.fragment(run_every="15s")
def live_floorplan():
    # Read the latest reservations from the database
    fresh_reservations = get_reservations_by_date(date_key)

    fresh_reserved_tables = {
        booking["Table"]
        for booking in fresh_reservations
    }
    
    fresh_checked_in_tables = {
        booking["Table"]
        for booking in fresh_reservations
        if booking["Status"] == "checked_in"
    }

    floorplan = create_floorplan(
        reserved_tables=fresh_reserved_tables,
        selected_table=st.session_state.selected_table,
        checked_in_tables=fresh_checked_in_tables
    )


    with map_column:
        st.subheader("Floor Plan")

        st.markdown(
            """
            🟢 **Available** &nbsp;&nbsp;
            🟠 **Reserved** &nbsp;&nbsp;
            🔴 **Checked In**
            """,
            unsafe_allow_html=True
        )

        coordinates = streamlit_image_coordinates(
            floorplan,
            use_column_width=True,
            key=f"floorplan_{st.session_state.map_version}"
        )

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
                click_signature = (
                    st.session_state.map_version,
                    coordinates["x"],
                    coordinates["y"]
                )

                if st.session_state.get("last_map_click") != click_signature:
                    st.session_state.last_map_click = click_signature
                    st.session_state.selected_table = clicked_table
                    reservation_popup(clicked_table)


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

        section_colors = {
            "VIP A": "#F58F91",
            "VIP B": "#A6B7FF",
            "VIP C": "#B6E5A3",
            "VIP D": "#FFD18C",
            "VIP E": "#C4A6EB",
            "M Tables": "#E2B8E9",
        }

        sections = {
            "VIP A": [f"VIP A{i}" for i in range(1, 7)],
            "VIP B": [f"VIP B{i}" for i in range(1, 7)],
            "VIP C": [f"VIP C{i}" for i in range(1, 5)],
            "VIP D": [f"VIP D{i}" for i in range(1, 4)],
            "VIP E": [f"VIP E{i}" for i in range(1, 3)],
            "M Tables": [f"M{i}" for i in range(1, 18)],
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


            # Give each VIP section a stable styling target.
            section_key = section_name.lower().replace(" ", "_")
            header_color = section_colors[section_name]
            reserved_count = len(all_section_bookings)
            section_capacity = len(table_names)

            # Style only this section. The count sits on the right of the header.
            st.markdown(
                f"""
                <style>
                .st-key-vip_section_{section_key} {{
                    margin-bottom: -0.55rem;
                }}
                .st-key-vip_section_{section_key} [data-testid="stExpander"] summary {{
                    background-color: {header_color} !important;
                    border-radius: 6px;
                    padding-top: 0.55rem !important;
                    padding-bottom: 0.55rem !important;
                }}
                .st-key-vip_section_{section_key} [data-testid="stExpander"] summary * {{
                    color: #111111 !important;
                }}
                .st-key-vip_section_{section_key} [data-testid="stExpander"] summary [data-testid="stMarkdownContainer"] {{
                    flex: 1 1 auto;
                    min-width: 0;
                }}
                .st-key-vip_section_{section_key} [data-testid="stExpander"] summary p {{
                    display: flex;
                    align-items: center;
                    width: 100%;
                    margin: 0;
                }}
                .st-key-vip_section_{section_key} [data-testid="stExpander"] summary p::after {{
                    content: "{reserved_count}/{section_capacity} Reserved";
                    font-size: 0.85rem;
                    font-weight: 600;
                    margin-left: auto;
                    padding-left: 0.75rem;
                    white-space: nowrap;
                }}
                .st-key-vip_section_{section_key} [data-testid="stExpanderDetails"] {{
                    padding-top: 0.45rem;
                    padding-bottom: 0.45rem;
                }}
                </style>
                """,
                unsafe_allow_html=True
            )

            with st.container(key=f"vip_section_{section_key}"):
                # Sections with reservations start open; empty ones start closed.
                # Staff can still manually expand or collapse any section.
                with st.expander(
                    section_name,
                    expanded=bool(all_section_bookings)
                ):
                    if not section_bookings:
                        st.caption("No reservations yet.")
                    else:
                        for booking_index, booking in enumerate(section_bookings):
                            is_last_booking = booking_index == len(section_bookings) - 1
                            row_border = "none" if is_last_booking else "1px solid #35363C"
                            table = escape(str(booking["Table"]))
                            customer = escape(str(booking["Customer"]))
                            phone = escape(str(booking["Phone"] or "No phone"))
                            guests = escape(str(booking["Guests"]))
                            package = escape(str(booking["Package"]))
                            status = str(booking["Status"] or "").lower()
                            if status == "checked_in":
                                status_label = "Checked In"
                                status_color = "#2CB67D"
                            else:
                                status_label = "Reserved"
                                status_color = "#F59E0B"

                            st.markdown(
                                f"<div style='padding: 7px 0; border-bottom: {row_border};'>"
                                f"<div style='display:flex;align-items:center;justify-content:space-between;"
                                f"gap:8px;flex-wrap:wrap;'>"
                                f"<strong>{table} — {customer}</strong>"
                                f"<span style='font-size:12px;color:{status_color};font-weight:600;'>"
                                f"● {status_label}</span></div>"
                                f"<div style='font-size:12px;color:#A0A0A8;margin-top:3px;'>"
                                f"{guests} guests · {package} · {phone}</div></div>",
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
            if booking["status"] == "checked_in":
                st.error("🔴 Checked In — Customer Seated")
            else:
                st.warning("🟠 Reserved — Awaiting Seating")
            st.write("Customer:", booking["customer_name"])
            st.write("Guests:", booking["guests"])
            st.write("Package:", booking["package"])

        else:
            st.info("This table is available.")

        return

    st.subheader(table)
    st.caption(f"Reservation Night: {selected_date}")

    
    if booking:
        
        is_checked_in = booking["status"] == "checked_in"

        if is_checked_in:
            st.error("🔴 Checked In — Customer Seated")

            if st.button("↩️ Undo Check-In"):
                require_manager()

                if undo_check_in(date_key, table):
                    st.session_state.moving_table = None
                    st.session_state.map_version += 1
                    st.rerun()
                else:
                    st.warning("Status changed. Please refresh.")

        
        else:
            st.warning("🟠 Reserved — Awaiting Seating")

            actual_guests = st.number_input(
                "Actual Number of Guests",
                min_value=1,
                value=int(booking["guests"]),
                step=1,
                key=f"checkin_guests_{date_key}_{table}"
            )

            if st.button("✅ Mark as Seated"):
                require_manager()

                if check_in_reservation(date_key, table):
                    update_reservation_guests(
                        date_key,
                        table,
                        actual_guests
                    )

                    st.session_state.map_version += 1
                    st.rerun(scope="app")
                else:
                    st.warning("Status changed. Please refresh.")



        st.write("Customer:", booking["customer_name"])
        st.write("Phone:", booking["phone"])
        st.write("Guests:", booking["guests"])
        st.write("Package:", booking["package"])


        # Table details and payment information
        st.markdown("### Table Details")

        with st.form("table_payment_details_form"):
            waiter = st.text_input(
                "Waiter",
                value=booking["waiter"] or ""
            )

            bottle_beer_selection = st.text_input(
                "Bottle / Beer / Beer Selection",
                value=booking["bottle_beer_selection"] or ""
            )

            charge = st.number_input(
                "Total Charge ($)",
                min_value=0.0,
                value=float(booking["charge"] or 0),
                step=1.0
            )

            st.markdown("### Payment Details")

            deposit_col, cash_col, credit_col = st.columns(3)

            with deposit_col:
                deposit = st.number_input(
                    "Deposit ($)",
                    min_value=0.0,
                    value=float(booking["deposit"] or 0),
                    step=1.0
                )

            with cash_col:
                cash = st.number_input(
                    "Cash ($)",
                    min_value=0.0,
                    value=float(booking["cash"] or 0),
                    step=1.0
                )

            with credit_col:
                credit = st.number_input(
                    "C/C ($)",
                    min_value=0.0,
                    value=float(booking["credit"] or 0),
                    step=1.0
                )

            total_collected = deposit + cash + credit
            balance = charge - total_collected

            st.write(f"**Total Collected:** ${total_collected:,.2f}")
            st.write(f"**Remaining Balance:** ${balance:,.2f}")

            if st.form_submit_button("💾 Save Table & Payment Details"):
                require_manager()

                update_reservation_payment_details(
                    date_key,
                    table,
                    waiter,
                    bottle_beer_selection,
                    charge,
                    deposit,
                    cash,
                    credit
                )

                st.rerun()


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


                # Edit, Move, and Cancel buttons
        edit_col, move_col, cancel_col = st.columns(3)

        with edit_col:
            if st.button("✏️ Edit", use_container_width=True):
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

        
        
        with move_col:
            if st.button(
                "🔄 Move",
                disabled=is_checked_in,
                use_container_width=True
            ):
                st.session_state.moving_table = table

        if is_checked_in:
            st.session_state.moving_table = None
            st.caption("Undo Check-In before moving this reservation.")

        if not is_checked_in and st.session_state.get("moving_table") == table:

            available_tables = sorted([
                table_name
                for table_name in TABLES
                if table_name not in reserved_tables
            ])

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
                            st.session_state.map_version += 1

                            st.rerun()

                        except sqlite3.IntegrityError:
                            st.error(
                                "That table has already been reserved."
                            )

                        except ValueError as error:
                            st.error(str(error))

        
        with cancel_col:
            if st.button("🗑️ Cancel", use_container_width=True):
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



# Start the automatically updating floor plan
live_floorplan()