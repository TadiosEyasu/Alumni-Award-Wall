
import board
import displayio
import terminalio
import time
import json
import wifi
import socketpool
import microcontroller
from adafruit_display_text import label

# Connect to the display
display = board.DISPLAY

# Save alumni information permanently
def save_alumni(data):
    saved_data = json.dumps(data).encode("utf-8")
    saved_data = saved_data + b"\x00"

    if microcontroller.nvm is None:
        raise ValueError("Permanent storage unavailable")

    if len(saved_data) > len(microcontroller.nvm):
        raise ValueError("Not enough storage")

    microcontroller.nvm[:len(saved_data)] = saved_data

# Load saved alumni information
def load_alumni():
    try:
        data = bytes(microcontroller.nvm[:])
        data = data.split(b"\x00", 1)[0]
        return json.loads(data.decode("utf-8"))

    except Exception:
        with open("alumni.json", "r") as file:
            return json.load(file)

# Create a white background
def create_screen():
    screen = displayio.Group()

    background = displayio.Bitmap(
        display.width, display.height, 1
    )

    palette = displayio.Palette(1)
    palette[0] = 0xFFFFFF

    screen.append(
        displayio.TileGrid(background, pixel_shader=palette)
    )

    return screen

# Function to add text
def add_text(screen, text, y, size):
    message = label.Label(
        terminalio.FONT,
        text=str(text),
        color=0x000000,
        scale=size
    )

    message.anchor_point = (0.5, 0.5)
    message.anchored_position = (display.width // 2, y)

    screen.append(message)

# Refresh the display
def show_screen(screen):
    display.root_group = screen
    time.sleep(max(0, display.time_to_refresh) + 0.5)
    display.refresh()

# Display alumni information
def update_display():
    screen = create_screen()

    add_text(screen, "ST. BONAVENTURE UNIVERSITY", 10, 1)
    add_text(screen, alumni["name"], 37, 3)
    add_text(screen, "Class of " + alumni["graduation_year"], 69, 2)
    add_text(screen, alumni["award"], 92, 1)
    add_text(screen, alumni["award_year"], 113, 2)

    show_screen(screen)

try:
    from adafruit_httpserver import Server, Request, Response, POST

    # Load saved alumni information
    alumni = load_alumni()

    # Create our Wi-Fi network
    wifi.radio.start_ap(
        ssid="AlumniWall",
        password="Alumni2026"
    )

    ip_address = str(wifi.radio.ipv4_address_ap)

    # Create the web server
    pool = socketpool.SocketPool(wifi.radio)
    server = Server(pool)

    # Open the website
    @server.route("/")
    def home(request: Request):
        with open("index.html", "r") as file:
            page = file.read()

        return Response(
            request,
            page,
            content_type="text/html"
        )

    # Receive information from the website
    @server.route("/update", POST)
    def update(request: Request):
        try:
            data = request.json()

            new_alumni = {
                "name": data["name"],
                "graduation_year": data["graduation_year"],
                "award": data["award"],
                "award_year": data["award_year"]
            }

            # Prevent empty submissions
            for value in new_alumni.values():
                if not isinstance(value, str) or not value.strip():
                    raise ValueError("All fields are required")

            # Save new information permanently
            if new_alumni != alumni:
                save_alumni(new_alumni)
                alumni.update(new_alumni)

            return Response(request, "Update saved!")

        except Exception as error:
            print(error)
            return Response(
                request,
                str(error),
                status=(400, "Bad Request")
            )

    # Start the web server
    server.start(ip_address, 80)

    print("Website ready:")
    print("http://" + ip_address)

    # Show saved alumni information
    update_display()

    previous = alumni.copy()

    # Keep the website running
    while True:
        server.poll()

        # Refresh only when information changes
        if alumni != previous:
            update_display()
            previous = alumni.copy()

        time.sleep(0.1)

# Display errors instead of crashing
except Exception as error:
    screen = create_screen()

    add_text(screen, "PROGRAM ERROR", 15, 2)
    add_text(screen, type(error).__name__, 40, 1)

    message = str(error)

    add_text(screen, message[:42], 65, 1)
    add_text(screen, message[42:84], 85, 1)
    add_text(screen, message[84:126], 105, 1)

    show_screen(screen)

    while True:
        time.sleep(1)
