
from PIL import Image, ImageDraw, ImageFont
from streamlit_image_coordinates import streamlit_image_coordinates

# Map dimensions
WIDTH = 900
HEIGHT = 1100


# VIP table positions


TABLES = {
    # VIP B — Top
    "VIP B1": (275, 125, 105, 40),
    "VIP B2": (395, 125, 105, 40),
    "VIP B3": (515, 125, 105, 40),
    "VIP B4": (275, 175, 105, 40),
    "VIP B5": (395, 175, 105, 40),
    "VIP B6": (515, 175, 105, 40),

  
    # Upper-left M tables
    "M2": (165, 260, 105, 40),
    "M1": (165, 315, 105, 40),

    # Upper-right M tables
    "M3": (660, 260, 105, 40),
    "M4": (660, 310, 105, 40),

    # Small circular tables above Dance Floor 1
    "M5": (315, 285, 48, 48),
    "M6": (380, 285, 48, 48),
    "M7": (445, 285, 48, 48),
    "M8": (510, 285, 48, 48),

    # Small circular tables below Dance Floor 1
    "M9": (400, 585, 48, 48),
    "M10": (470, 585, 48, 48),

    # VIP A — Left of Dance Floor 1
    "VIP A1": (105, 425, 95, 40),
    "VIP A2": (210, 425, 95, 40),
    "VIP A3": (105, 475, 95, 40),
    "VIP A4": (210, 475, 95, 40),
    "VIP A5": (105, 525, 95, 40),
    "VIP A6": (210, 525, 95, 40),

    # VIP C — Right of Dance Floor 1
    "VIP C1": (620, 390, 95, 40),
    "VIP C2": (725, 390, 95, 40),
    "VIP C3": (725, 440, 95, 40),
    "VIP C4": (725, 490, 95, 40),

    # VIP D
    "VIP D1": (690, 570, 125, 40),
    "VIP D2": (690, 620, 125, 40),
    "VIP D3": (690, 670, 125, 40),

    # VIP E
    "VIP E1": (690, 760, 125, 40),
    "VIP E2": (690, 810, 125, 40),

    # Lower-left tables
    "M17": (105, 835, 120, 40),
    "M16": (105, 885, 120, 40),
    "M15": (105, 995, 120, 55),

    # Lower-right tables
    "M11": (690, 945, 125, 40),
    "M12": (690, 1000, 125, 40),

    # Bottom row
    "M14": (245, 1000, 110, 40),
    "M13": (365, 1000, 310, 40),
}




def create_floorplan(
    reserved_tables=None,
    selected_table=None,
    checked_in_tables=None
):
    if reserved_tables is None:
        reserved_tables = set()

    if checked_in_tables is None:
        checked_in_tables = set()

    # Main background
    image = Image.new("RGB", (WIDTH, HEIGHT), "#0a1020")
    draw = ImageDraw.Draw(image)

    # Load fonts
    try:
        font_title = ImageFont.truetype(
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf", 18
        )
        font_table = ImageFont.truetype(
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf", 15
        )
        font_floor = ImageFont.truetype(
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf", 20
        )
    except OSError:
        font_title = ImageFont.load_default()
        font_table = ImageFont.load_default()
        font_floor = ImageFont.load_default()

    # VIP section backgrounds
    
    # VIP section backgrounds
    sections = [
        ("VIP B", (255, 80, 640, 235)),
        ("VIP A", (85, 385, 325, 585)),
        ("VIP C", (605, 370, 835, 545)),
        ("VIP D", (615, 555, 835, 730)),
        ("VIP E", (615, 745, 835, 870)),
    ]



    for section_name, bounds in sections:
        draw.rounded_rectangle(
            bounds,
            radius=12,
            fill="#101d2d",
            outline="#2b5265",
            width=2
        )

        left, top, right, bottom = bounds

        
        
        # Position VIP C, D, and E labels beside their tables
        if section_name in ["VIP C", "VIP D", "VIP E"]:
            label_positions = {
                "VIP C": (665, 475),
                "VIP D": (660, 640),
                "VIP E": (660, 805),
            }

            draw.text(
                label_positions[section_name],
                section_name,
                font=font_title,
                fill="#8cdeec",
                anchor="mm"
            )

        else:
            draw.text(
                ((left + right) / 2, top + 8),
                section_name,
                font=font_title,
                fill="#8cdeec",
                anchor="mt"
            )


    
    # Dance Floor 1
    draw.rounded_rectangle(
        (350, 355, 585, 565),
        radius=12,
        fill="#172c47",
        outline="#458de0",
        width=3
    )

    draw.text(
        (467, 460),
        "DANCE FLOOR 1",
        font=font_floor,
        fill="#ffffff",
        anchor="mm"
    )



    # Dance Floor 2
    
    # Dance Floor 2
    draw.rounded_rectangle(
        (245, 925, 675, 975),
        radius=10,
        fill="#172c47",
        outline="#458de0",
        width=3
    )

    draw.text(
        (460, 950),
        "DANCE FLOOR 2",
        font=font_title,
        fill="#ffffff",
        anchor="mm"
    )



    # Upper DJ booth
    draw.rounded_rectangle(
        (90, 250, 145, 355),
        radius=8,
        fill="#101d2d",
        outline="#8cdeec",
        width=2
    )

    draw.text(
        (117, 302),
        "DJ",
        font=font_title,
        fill="#ffffff",
        anchor="mm"
    )

    # Bar
    draw.rounded_rectangle(
        (90, 605, 175, 725),
        radius=8,
        fill="#101d2d",
        outline="#8cdeec",
        width=2
    )

    draw.text(
        (132, 665),
        "BAR",
        font=font_title,
        fill="#ffffff",
        anchor="mm"
    )

    # Lower DJ booth
    draw.rounded_rectangle(
        (105, 780, 225, 820),
        radius=8,
        fill="#101d2d",
        outline="#8cdeec",
        width=2
    )

    draw.text(
        (165, 800),
        "DJ",
        font=font_title,
        fill="#ffffff",
        anchor="mm"
    )

    # Entrance
    draw.rounded_rectangle(
        (675, 885, 835, 925),
        radius=8,
        fill="#101d2d",
        outline="#8cdeec",
        width=2
    )

    draw.text(
        (755, 905),
        "ENTRANCE",
        font=font_title,
        fill="#ffffff",
        anchor="mm"
    )



    # Draw all tables
    for table, (x, y, w, h) in TABLES.items():

        
        if table in checked_in_tables:
            fill = "#842d35"
            outline = "#ff5964"

        elif table in reserved_tables:
            fill = "#805018"
            outline = "#ffa43b"

        else:
            fill = "#183c35"
            outline = "#42caa1"

        # Highlight the selected table without hiding its status color
        if table == selected_table:
            outline = "#ffffff"


                # Draw M5–M10 as smaller circular tables
        if table in {"M5", "M6", "M7", "M8", "M9", "M10"}:
            draw.ellipse(
                (x, y, x + w, y + h),
                fill=fill,
                outline=outline,
                width=2
            )
        else:
            draw.rounded_rectangle(
                (x, y, x + w, y + h),
                radius=10,
                fill=fill,
                outline=outline,
                width=2
            )

        # Center the table label
        draw.text(
            (x + w / 2, y + h / 2),
            table,
            font=font_table,
            fill="#ffffff",
            anchor="mm"
        )

    return image




def get_clicked_table(x, y):
    circular_tables = {"M5", "M6", "M7", "M8", "M9", "M10"}

    for table, (tx, ty, w, h) in TABLES.items():

        if table in circular_tables:
            center_x = tx + w / 2
            center_y = ty + h / 2

            # Only register clicks inside the circle
            distance = (
                ((x - center_x) / (w / 2)) ** 2
                + ((y - center_y) / (h / 2)) ** 2
            )

            if distance <= 1:
                return table

        else:
            # Keep existing rectangular click detection
            if tx <= x <= tx + w and ty <= y <= ty + h:
                return table

    return None
