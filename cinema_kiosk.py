# cinema_kiosk.py
import pygame
import serial
import sys
import random

# --- 1. CONFIGURATION & STYLING ---
pygame.init()
WIDTH, HEIGHT = 1024, 768
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Cinema POS Kiosk")
clock = pygame.time.Clock()

# Colors
BG_COLOR = (20, 24, 28)
PANEL_COLOR = (35, 40, 45)
TEXT_LIGHT = (240, 245, 250)
TEXT_MUTED = (150, 160, 170)
HIGHLIGHT_COLOR = (231, 76, 60)   # Red theme for cinema
ACCENT_COLOR = (41, 128, 185)     # Blue for selections
SEAT_AVAIL = (46, 204, 113)       # Green
SEAT_TAKEN = (149, 165, 166)      # Grey
SEAT_CART = (241, 196, 15)        # Yellow

# Fonts
font_title = pygame.font.SysFont("Arial", 40, bold=True)
font_subtitle = pygame.font.SysFont("Arial", 28, bold=True)
font_body = pygame.font.SysFont("Arial", 22)
font_small = pygame.font.SysFont("Arial", 16)

# Hardware Setup
SERIAL_PORT = 'COM4' 
BAUD_RATE = 115200
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0) 
    USE_SERIAL = True
except:
    USE_SERIAL = False
    print("Serial port not found. Defaulting to WASD + E/Q/SPACE keyboard controls.")

# --- 2. DATA HANDLING ---
last_input_state = [50, 50, 0, 0, 0]
serial_buffer = ""

def get_input_data():
    global last_input_state, serial_buffer
    if USE_SERIAL:
        try:
            if ser.in_waiting > 0:
                chunk = ser.read(ser.in_waiting).decode('ascii', errors='ignore')
                serial_buffer += chunk
                if '\n' in serial_buffer:
                    lines = serial_buffer.split('\n')
                    serial_buffer = lines[-1]
                    latest_complete_line = lines[-2].strip()
                    parts = latest_complete_line.split(',')
                    if len(parts) == 5:
                        last_input_state = [int(p) for p in parts]
        except Exception:
            pass 
        return last_input_state
    else:
        keys = pygame.key.get_pressed()
        x, y = 50, 50
        js_click, btn_a, btn_b = 0, 0, 0
        if keys[pygame.K_w]: y = 0
        if keys[pygame.K_s]: y = 100
        if keys[pygame.K_a]: x = 0
        if keys[pygame.K_d]: x = 100
        if keys[pygame.K_e]: btn_a = 1
        if keys[pygame.K_q]: btn_b = 1
        if keys[pygame.K_SPACE]: js_click = 1
        return [x, y, js_click, btn_a, btn_b]

def draw_mock_qr(surface, x, y, size, seed_val):
    """Draws a procedurally generated mock QR code using Pygame rects"""
    pygame.draw.rect(surface, (255, 255, 255), (x, y, size, size))
    pygame.draw.rect(surface, (0, 0, 0), (x, y, size, size), 5)
    random.seed(seed_val)
    grid_size = 10
    cell = size // grid_size
    for row in range(grid_size):
        for col in range(grid_size):
            if (row < 3 and col < 3) or (row < 3 and col >= grid_size-3) or (row >= grid_size-3 and col < 3):
                pygame.draw.rect(surface, (0, 0, 0), (x + col*cell, y + row*cell, cell, cell))
            else:
                if random.choice([True, False]):
                    pygame.draw.rect(surface, (0, 0, 0), (x + col*cell, y + row*cell, cell, cell))
    random.seed()

# --- 3. CINEMA DATA ---
movies = [
    {"title": "Dune: Part Two", "genre": "Sci-Fi / Adventure", "price": 18.50, "sessions": ["10:30 AM", "01:45 PM", "05:00 PM", "08:15 PM"]},
    {"title": "Kung Fu Panda 4", "genre": "Animation / Family", "price": 14.00, "sessions": ["11:00 AM", "01:00 PM", "03:30 PM", "06:00 PM"]},
    {"title": "Godzilla x Kong", "genre": "Action / Sci-Fi", "price": 16.50, "sessions": ["12:15 PM", "03:00 PM", "06:45 PM", "09:30 PM"]},
    {"title": "Ghostbusters: Empire", "genre": "Comedy / Fantasy", "price": 15.00, "sessions": ["02:00 PM", "04:30 PM", "07:15 PM", "10:00 PM"]}
]

# Database of seats for a specific movie & session combination
# Key: (movie_idx, session_idx) -> Value: 2D array of ints (0=Available, 1=Taken)
seat_database = {}

SEAT_ROWS = 6
SEAT_COLS = 8

def get_seat_map(m_idx, s_idx):
    if (m_idx, s_idx) not in seat_database:
        # Generate random taken seats (about 30% full)
        layout = []
        for r in range(SEAT_ROWS):
            row_seats = [1 if random.random() < 0.3 else 0 for _ in range(SEAT_COLS)]
            layout.append(row_seats)
        seat_database[(m_idx, s_idx)] = layout
    return seat_database[(m_idx, s_idx)]

# --- 4. KIOSK APPLICATION ---
def run_kiosk():
    app_state = "MOVIE_SEL" 
    # States: MOVIE_SEL, SESSION_SEL, SEAT_SEL, CHECKOUT
    
    sel_movie_idx = 0
    sel_session_idx = 0
    
    # Seat selector coordinates
    sel_r = 0
    sel_c = 0
    cart_seats = [] # List of tuples (r, c)
    
    order_number = "0000"
    
    stick_neutral_x = True
    stick_neutral_y = True
    btn_a_neutral = True
    btn_b_neutral = True
    js_click_neutral = True
    
    running = True
    while running:
        screen.fill(BG_COLOR)
        x, y, js_click, btn_a, btn_b = get_input_data()
        
        # Debounce logic
        if 30 <= x <= 70: stick_neutral_x = True
        if 30 <= y <= 70: stick_neutral_y = True
        if btn_a == 0: btn_a_neutral = True
        if btn_b == 0: btn_b_neutral = True
        if js_click == 0: js_click_neutral = True

        # Render Header
        header_surf = font_title.render("STARLIGHT CINEMAS", True, HIGHLIGHT_COLOR)
        screen.blit(header_surf, (40, 30))
        
        debug_surf = font_small.render(f"PICO DATA: X:{x} Y:{y} JS:{js_click} A:{btn_a} B:{btn_b} | STATE: {app_state}", True, TEXT_MUTED)
        screen.blit(debug_surf, (40, 75))

        # ---------------------------------------------------------
        # STATE 1: MOVIE SELECTION
        # ---------------------------------------------------------
        if app_state == "MOVIE_SEL":
            # Input Logic
            if stick_neutral_x:
                if x < 15 and (sel_movie_idx % 2) > 0:
                    sel_movie_idx -= 1
                    stick_neutral_x = False
                elif x > 85 and (sel_movie_idx % 2) == 0 and sel_movie_idx + 1 < len(movies):
                    sel_movie_idx += 1
                    stick_neutral_x = False
            if stick_neutral_y:
                if y < 15 and sel_movie_idx >= 2:
                    sel_movie_idx -= 2
                    stick_neutral_y = False
                elif y > 85 and sel_movie_idx + 2 < len(movies):
                    sel_movie_idx += 2
                    stick_neutral_y = False
            
            if btn_a == 1 and btn_a_neutral:
                app_state = "SESSION_SEL"
                sel_session_idx = 0
                btn_a_neutral = False

            # Draw Movies Grid
            step_surf = font_subtitle.render("Step 1: Select a Movie", True, TEXT_LIGHT)
            screen.blit(step_surf, (40, 120))
            
            for i, movie in enumerate(movies):
                col, row = i % 2, i // 2
                cx, cy = 40 + col * 480, 180 + row * 180
                card_rect = pygame.Rect(cx, cy, 450, 150)
                
                pygame.draw.rect(screen, PANEL_COLOR, card_rect, border_radius=10)
                if i == sel_movie_idx:
                    pygame.draw.rect(screen, ACCENT_COLOR, card_rect, width=4, border_radius=10)
                
                title_surf = font_subtitle.render(movie["title"], True, TEXT_LIGHT)
                genre_surf = font_body.render(movie["genre"], True, TEXT_MUTED)
                price_surf = font_body.render(f"Ticket: ${movie['price']:.2f}", True, HIGHLIGHT_COLOR)
                
                screen.blit(title_surf, (cx + 20, cy + 20))
                screen.blit(genre_surf, (cx + 20, cy + 60))
                screen.blit(price_surf, (cx + 20, cy + 100))

            inst_surf = font_body.render("Joystick: Navigate   |   Btn A: Select Movie", True, TEXT_MUTED)
            screen.blit(inst_surf, (40, HEIGHT - 50))

        # ---------------------------------------------------------
        # STATE 2: SESSION SELECTION
        # ---------------------------------------------------------
        elif app_state == "SESSION_SEL":
            cur_movie = movies[sel_movie_idx]
            sessions = cur_movie["sessions"]
            
            # Input Logic
            if stick_neutral_y:
                if y < 15 and sel_session_idx > 0:
                    sel_session_idx -= 1
                    stick_neutral_y = False
                elif y > 85 and sel_session_idx < len(sessions) - 1:
                    sel_session_idx += 1
                    stick_neutral_y = False
            
            if btn_a == 1 and btn_a_neutral:
                app_state = "SEAT_SEL"
                sel_r, sel_c = 0, 0
                cart_seats.clear()
                btn_a_neutral = False
            if btn_b == 1 and btn_b_neutral:
                app_state = "MOVIE_SEL"
                btn_b_neutral = False

            # Draw UI
            step_surf = font_subtitle.render(f"Step 2: Select Time for {cur_movie['title']}", True, TEXT_LIGHT)
            screen.blit(step_surf, (40, 120))
            
            for i, session_time in enumerate(sessions):
                cy = 180 + i * 80
                card_rect = pygame.Rect(40, cy, 400, 60)
                
                pygame.draw.rect(screen, PANEL_COLOR, card_rect, border_radius=8)
                if i == sel_session_idx:
                    pygame.draw.rect(screen, ACCENT_COLOR, card_rect, width=4, border_radius=8)
                    
                time_surf = font_subtitle.render(session_time, True, TEXT_LIGHT)
                screen.blit(time_surf, (60, cy + 15))

            inst_surf = font_body.render("Joystick Y: Navigate   |   Btn A: Select Time   |   Btn B: Go Back", True, TEXT_MUTED)
            screen.blit(inst_surf, (40, HEIGHT - 50))

        # ---------------------------------------------------------
        # STATE 3: SEAT SELECTION
        # ---------------------------------------------------------
        elif app_state == "SEAT_SEL":
            cur_movie = movies[sel_movie_idx]
            cur_session = cur_movie["sessions"][sel_session_idx]
            seat_layout = get_seat_map(sel_movie_idx, sel_session_idx)
            
            # Input Logic
            if stick_neutral_x:
                if x < 15 and sel_c > 0:
                    sel_c -= 1
                    stick_neutral_x = False
                elif x > 85 and sel_c < SEAT_COLS - 1:
                    sel_c += 1
                    stick_neutral_x = False
            if stick_neutral_y:
                if y < 15 and sel_r > 0:
                    sel_r -= 1
                    stick_neutral_y = False
                elif y > 85 and sel_r < SEAT_ROWS - 1:
                    sel_r += 1
                    stick_neutral_y = False
            
            if btn_a == 1 and btn_a_neutral:
                if seat_layout[sel_r][sel_c] == 0: # If available
                    if (sel_r, sel_c) in cart_seats:
                        cart_seats.remove((sel_r, sel_c))
                    else:
                        cart_seats.append((sel_r, sel_c))
                btn_a_neutral = False
                
            if btn_b == 1 and btn_b_neutral:
                cart_seats.clear()
                app_state = "SESSION_SEL"
                btn_b_neutral = False
                
            if js_click == 1 and js_click_neutral:
                if len(cart_seats) > 0:
                    app_state = "CHECKOUT"
                    order_number = f"{random.randint(10000, 99999)}"
                js_click_neutral = False

            # Draw Seats Grid
            step_surf = font_subtitle.render(f"Step 3: Choose Seats ({cur_session})", True, TEXT_LIGHT)
            screen.blit(step_surf, (40, 120))
            
            # Screen curve visualization
            pygame.draw.arc(screen, TEXT_MUTED, (140, 160, 500, 100), 0, 3.14159, 5)
            screen_text = font_small.render("SCREEN", True, TEXT_MUTED)
            screen.blit(screen_text, (360, 180))

            grid_x, grid_y = 140, 250
            seat_w, seat_h = 50, 50
            padding = 15
            
            for r in range(SEAT_ROWS):
                for c in range(SEAT_COLS):
                    cx = grid_x + c * (seat_w + padding)
                    cy = grid_y + r * (seat_h + padding)
                    
                    status = seat_layout[r][c]
                    color = SEAT_AVAIL
                    if status == 1: color = SEAT_TAKEN
                    if (r, c) in cart_seats: color = SEAT_CART
                    
                    seat_rect = pygame.Rect(cx, cy, seat_w, seat_h)
                    pygame.draw.rect(screen, color, seat_rect, border_radius=8)
                    
                    if r == sel_r and c == sel_c:
                        pygame.draw.rect(screen, TEXT_LIGHT, seat_rect, width=4, border_radius=8)

            # Draw Cart Panel
            cart_x = 750
            pygame.draw.rect(screen, PANEL_COLOR, (cart_x, 0, WIDTH - cart_x, HEIGHT))
            cart_title = font_subtitle.render("Cart", True, TEXT_LIGHT)
            screen.blit(cart_title, (cart_x + 30, 30))
            
            for i, seat in enumerate(cart_seats):
                seat_name = f"Row {chr(65+seat[0])} Seat {seat[1]+1}"
                item_surf = font_body.render(seat_name, True, TEXT_LIGHT)
                screen.blit(item_surf, (cart_x + 30, 100 + (i * 35)))
                
            total_price = len(cart_seats) * cur_movie["price"]
            pygame.draw.line(screen, TEXT_MUTED, (cart_x + 30, HEIGHT - 120), (WIDTH - 30, HEIGHT - 120), 2)
            total_surf = font_subtitle.render(f"Total: ${total_price:.2f}", True, HIGHLIGHT_COLOR)
            screen.blit(total_surf, (cart_x + 30, HEIGHT - 100))

            inst_surf = font_small.render("A: Toggle Seat | B: Back | JS Click: Pay", True, TEXT_MUTED)
            screen.blit(inst_surf, (40, HEIGHT - 50))

        # ---------------------------------------------------------
        # STATE 4: CHECKOUT
        # ---------------------------------------------------------
        elif app_state == "CHECKOUT":
            if js_click == 1 and js_click_neutral:
                # Mark seats as taken permanently in the DB
                seat_layout = get_seat_map(sel_movie_idx, sel_session_idx)
                for (r, c) in cart_seats:
                    seat_layout[r][c] = 1
                    
                cart_seats.clear()
                app_state = "MOVIE_SEL"
                sel_movie_idx, sel_session_idx = 0, 0
                js_click_neutral = False
                
            cur_movie = movies[sel_movie_idx]
            cur_session = cur_movie["sessions"][sel_session_idx]
            total_price = len(cart_seats) * cur_movie["price"]

            # Draw Checkout UI
            msg_surf = font_title.render("TICKETS BOOKED!", True, SEAT_AVAIL)
            msg_rect = msg_surf.get_rect(center=(WIDTH//2, 120))
            screen.blit(msg_surf, msg_rect)
            
            info_text = f"{cur_movie['title']}  |  {cur_session}"
            info_surf = font_subtitle.render(info_text, True, TEXT_LIGHT)
            info_rect = info_surf.get_rect(center=(WIDTH//2, 180))
            screen.blit(info_surf, info_rect)
            
            seats_str = ", ".join([f"{chr(65+s[0])}{s[1]+1}" for s in cart_seats])
            seats_surf = font_body.render(f"Seats: {seats_str}", True, SEAT_CART)
            seats_rect = seats_surf.get_rect(center=(WIDTH//2, 230))
            screen.blit(seats_surf, seats_rect)
            
            order_surf = font_subtitle.render(f"Order #{order_number}  |  Total: ${total_price:.2f}", True, TEXT_LIGHT)
            order_rect = order_surf.get_rect(center=(WIDTH//2, 280))
            screen.blit(order_surf, order_rect)
            
            qr_size = 220
            qr_x = (WIDTH - qr_size) // 2
            qr_y = 350
            draw_mock_qr(screen, qr_x, qr_y, qr_size, order_number)
            
            return_surf = font_body.render("Press Joystick to return to main menu", True, TEXT_MUTED)
            return_rect = return_surf.get_rect(center=(WIDTH//2, 650))
            screen.blit(return_surf, return_rect)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    run_kiosk()