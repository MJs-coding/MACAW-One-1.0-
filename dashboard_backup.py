
import streamlit as st
import sqlite3
from datetime import date


from database import (
    create_database,
    add_reservation,
    get_reservation,
    cancel_reservation,
    count_reservations,
    get_reservations_by_date
)


# Initialize the database
create_database()

# Configure website
st.set_page_config(
    page_title="Margarita Jones",
    page_icon="🦜",
    layout="wide"
)

st.title("🦜 Margarita Jones")
st.subheader("VIP Reservation System")

# Nightclub-inspired styling
st.markdown("""
<style>

/* Main page */
.block-container {
    max-width: 1150px;
    padding-top: 2rem;
}

/* All Streamlit buttons */
div.stButton > button {
    min-height: 46px;
    border-radius: 8px;
    font-weight: 700;
    border: 1px solid #00d9e8;
    background-color: #15202b;
    color: white;
}

/* Hover effect */
div.stButton > button:hover {
    border-color: #ff8c32;
    color: #ff8c32;
}

/* Section headings */
h3, h4 {
    color: #ffffff;
}

</style>
""", unsafe_allow_html=True)


tables = (
    [f"VIP A{i}" for i in range(1, 7)]
    + [f"VIP B{i}" for i in range(1, 7)]
    + [f"VIP C{i}" for i in range(1, 5)]
    + [f"VIP D{i}" for i in range(1, 4)]
    + [f"VIP E{i}" for i in range(1, 3)]
    + [f"M{i}" for i in range(1, 5)]
    + [f"M{i}" for i in range(11, 18)]
)


# Select reservation date
selected_date = st.date_input(
    "Select Reservation Night",
    value=date(2026, 10, 30)
)

date_key = selected_date.isoformat()


# Reservation pop-up
@st.dialog("VIP Reservation")
def reservation_form(table):

    booking = get_reservation(date_key, table)

    st.subheader(table)
    st.caption(f"Reservation Date: {selected_date}")

    if booking:

        st.error("This table is reserved.")

        st.write("Customer:", booking["customer_name"])
        st.write("Phone:", booking["phone"])
        st.write("Guests:", booking["guests"])
        st.write("Package:", booking["package"])

        if st.button("Cancel Reservation"):
            cancel_reservation(date_key, table)
            st.rerun()

    else:

        with st.form("booking_form"):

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

            submitted = st.form_submit_button(
                "Confirm Reservation"
            )

            if submitted:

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
                            package
                        )

                        st.rerun()

                    except sqlite3.IntegrityError:
                        st.error(
                            "This table has already been reserved."
                        )



def show_table(table):
    booking = get_reservation(date_key, table)

    if booking:
        status = "🔴"
        button_type = "secondary"
    else:
        status = "🟢"
        button_type = "secondary"

    if st.button(
        f"{status} {table}",
        key=f"map_{table}",
        type=button_type,
        use_container_width=True
    ):
        reservation_form(table)



# VIP Table Dashboard

# Interactive Floor Plan
st.write("### Interactive Floor Plan")

# VIP B — Top section
st.write("#### VIP B")
b_cols = st.columns(3)

for i in range(1, 4):
    with b_cols[i - 1]:
        show_table(f"VIP B{i}")

b_cols = st.columns(3)

for i in range(4, 7):
    with b_cols[i - 4]:
        show_table(f"VIP B{i}")


st.divider()

# Upper middle section
left, center, right = st.columns([2, 3, 2])

with left:
    st.write("#### DJ / M Tables")
    show_table("M2")
    show_table("M1")

    st.write("#### VIP A")
    for row in range(3):
        cols = st.columns(2)
        with cols[0]:
            show_table(f"VIP A{row * 2 + 1}")
        with cols[1]:
            show_table(f"VIP A{row * 2 + 2}")


with center:
    st.markdown("""
        <div style="
            height: 300px;
            border: 3px solid #00e5ff;
            border-radius: 12px;
            background: #080c19;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 0 15px #00e5ff55;
            text-align: center;
        ">
            <h2 style="color: white;">
                DANCE FLOOR 1
            </h2>
        </div>
    """, unsafe_allow_html=True)


with right:
    show_table("M3")
    show_table("M4")

    st.write("#### VIP C")
    for row in range(2):
        cols = st.columns(2)
        with cols[0]:
            show_table(f"VIP C{row * 2 + 1}")
        with cols[1]:
            show_table(f"VIP C{row * 2 + 2}")

    st.write("#### VIP D")
    for i in range(1, 4):
        show_table(f"VIP D{i}")

    st.write("#### VIP E")
    for i in range(1, 3):
        show_table(f"VIP E{i}")


st.divider()



# Lower section
st.write("### DANCE FLOOR 2")

# Upper portion
left, middle, right = st.columns([1, 2, 1])

with left:
    show_table("M17")
    show_table("M16")

with middle:
    st.markdown("""
        <div style="
            height: 110px;
            border: 3px solid #00e5ff;
            border-radius: 12px;
            background: #080c19;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 0 15px #00e5ff55;
            text-align: center;
        ">
            <h3 style="color: white;">
                DANCE FLOOR 2
            </h3>
        </div>
    """, unsafe_allow_html=True)

with right:
    show_table("M11")

# Bottom row
bottom = st.columns([1, 0.7, 2, 1])

with bottom[0]:
    show_table("M15")

with bottom[1]:
    show_table("M14")

with bottom[2]:
    show_table("M13")

with bottom[3]:
    show_table("M12")


# Reservation Summary
st.divider()

reserved_count = count_reservations(date_key)

st.write(
    f"**Reserved Tables: {reserved_count} / {len(tables)}**"
)


# Nightly Reservation List
st.divider()

st.write("### Nightly Reservations")

nightly_reservations = get_reservations_by_date(date_key)

if nightly_reservations:
    st.dataframe(
        nightly_reservations,
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("No reservations for this night yet.")
