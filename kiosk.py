# kiosk.py
import pygame
import serial
import sys
import random

# --- 1. CONFIGURATION & STYLING ---
pygame.init()
WIDTH, HEIGHT = 1024, 768
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pico POS Kiosk")
clock = pygame.time.Clock()

# Colors
BG_COLOR = (245, 247, 250)
CARD_COLOR = (255, 255, 255)
TEXT_DARK = (40, 45, 50)
TEXT_LIGHT = (150, 155, 160)
HIGHLIGHT_COLOR = (52, 152, 219)
CART_BG = (236, 240, 241)

# Fonts
font_title = pygame.font.SysFont("Arial", 36, bold=True)
font_item = pygame.font.SysFont("Arial", 24, bold=True)
font_price = pygame.font.SysFont("Arial", 20)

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
        if keys[pygame.K_SPACE]: js_click = 1 # Added Spacebar as fallback for Joystick Press
        return [x, y, js_click, btn_a, btn_b]

# --- 3. MENU DATA ---
menu_items = [
    {"name": "Cheeseburger", "price": 6.99, "desc": "Beef, cheese, lettuce"},
    {"name": "Vegan Burger", "price": 7.99, "desc": "Plant-based patty"},
    {"name": "Fries (Large)", "price": 3.49, "desc": "Crispy golden potatoes"},
    {"name": "Onion Rings", "price": 4.49, "desc": "Battered and fried"},
    {"name": "Soda", "price": 1.99, "desc": "Cola or Lemon-Lime"},
    {"name": "Milkshake", "price": 4.99, "desc": "Vanilla or Chocolate"}
]

COLS = 2
ROWS = 3

def draw_mock_qr(surface, x, y, size, seed_val):
    """Draws a procedurally generated mock QR code using Pygame rects"""
    pygame.draw.rect(surface, (255, 255, 255), (x, y, size, size))
    pygame.draw.rect(surface, (0, 0, 0), (x, y, size, size), 5)
    
    random.seed(seed_val)
    grid_size = 10
    cell = size // grid_size
    
    for row in range(grid_size):
        for col in range(grid_size):
            # Always draw solid corners for the standard QR look
            if (row < 3 and col < 3) or (row < 3 and col >= grid_size-3) or (row >= grid_size-3 and col < 3):
                pygame.draw.rect(surface, (0, 0, 0), (x + col*cell, y + row*cell, cell, cell))
            else:
                # Randomize the inner pattern
                if random.choice([True, False]):
                    pygame.draw.rect(surface, (0, 0, 0), (x + col*cell, y + row*cell, cell, cell))
    
    random.seed() # Reset seed for anything else relying on random

# --- 4. KIOSK APPLICATION ---
def run_kiosk():
    cart = []
    selected_idx = 0
    app_state = "MENU" # Can be "MENU" or "CHECKOUT"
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
        
        if 25 <= x <= 75: stick_neutral_x = True
        if 25 <= y <= 75: stick_neutral_y = True
        if btn_a == 0: btn_a_neutral = True
        if btn_b == 0: btn_b_neutral = True
        if js_click == 0: js_click_neutral = True
        
        if app_state == "MENU":
            # --- MENU INPUT LOGIC ---
            if stick_neutral_x:
                if x < 15 and (selected_idx % COLS) > 0:
                    selected_idx -= 1
                    stick_neutral_x = False
                elif x > 85 and (selected_idx % COLS) < (COLS - 1):
                    if selected_idx + 1 < len(menu_items):
                        selected_idx += 1
                        stick_neutral_x = False
                        
            if stick_neutral_y:
                if y < 15 and selected_idx >= COLS:
                    selected_idx -= COLS
                    stick_neutral_y = False
                elif y > 85 and selected_idx + COLS < len(menu_items):
                    selected_idx += COLS
                    stick_neutral_y = False

            if btn_a == 1 and btn_a_neutral:
                cart.append(menu_items[selected_idx])
                btn_a_neutral = False
                
            if btn_b == 1 and btn_b_neutral:
                if cart: cart.pop()
                btn_b_neutral = False

            # Check for Checkout (Joystick Press)
            if js_click == 1 and js_click_neutral:
                if len(cart) > 0:
                    app_state = "CHECKOUT"
                    order_number = f"{random.randint(1000, 9999)}"
                js_click_neutral = False

            # --- DRAWING MENU UI ---
            header_surf = font_title.render("TAP OR USE JOYSTICK TO ORDER", True, TEXT_DARK)
            screen.blit(header_surf, (40, 30))
            
            debug_surf = font_price.render(f"PICO DATA: X:{x} Y:{y} JS:{js_click} A:{btn_a} B:{btn_b}", True, TEXT_LIGHT)
            screen.blit(debug_surf, (40, 70))
            
            grid_start_x = 40
            grid_start_y = 120
            card_w, card_h = 280, 150
            padding = 20
            
            for i, item in enumerate(menu_items):
                col = i % COLS
                row = i // COLS
                
                cx = grid_start_x + col * (card_w + padding)
                cy = grid_start_y + row * (card_h + padding)
                
                card_rect = pygame.Rect(cx, cy, card_w, card_h)
                pygame.draw.rect(screen, CARD_COLOR, card_rect, border_radius=15)
                
                if i == selected_idx:
                    pygame.draw.rect(screen, HIGHLIGHT_COLOR, card_rect, width=5, border_radius=15)
                    
                name_surf = font_item.render(item["name"], True, TEXT_DARK)
                price_surf = font_price.render(f"${item['price']:.2f}", True, HIGHLIGHT_COLOR)
                desc_surf = font_price.render(item["desc"], True, TEXT_LIGHT)
                
                screen.blit(name_surf, (cx + 20, cy + 20))
                screen.blit(desc_surf, (cx + 20, cy + 60))
                screen.blit(price_surf, (cx + 20, cy + 100))

            cart_x = 700
            cart_w = WIDTH - cart_x
            pygame.draw.rect(screen, CART_BG, (cart_x, 0, cart_w, HEIGHT))
            
            cart_title = font_title.render("Your Order", True, TEXT_DARK)
            screen.blit(cart_title, (cart_x + 30, 30))
            
            total_price = 0.0
            for i, cart_item in enumerate(cart):
                total_price += cart_item["price"]
                y_pos = 100 + (i * 40)
                
                if y_pos > HEIGHT - 150: 
                    continue 
                    
                item_name = font_price.render(cart_item["name"], True, TEXT_DARK)
                item_cost = font_price.render(f"${cart_item['price']:.2f}", True, TEXT_DARK)
                screen.blit(item_name, (cart_x + 30, y_pos))
                screen.blit(item_cost, (cart_x + 220, y_pos))
                
            pygame.draw.line(screen, TEXT_LIGHT, (cart_x + 30, HEIGHT - 100), (WIDTH - 30, HEIGHT - 100), 2)
            total_surf = font_title.render(f"Total: ${total_price:.2f}", True, HIGHLIGHT_COLOR)
            screen.blit(total_surf, (cart_x + 30, HEIGHT - 80))
            
            inst_surf = font_price.render("Btn A: Add  |  Btn B: Undo  |  Joystick Press: Checkout", True, TEXT_LIGHT)
            screen.blit(inst_surf, (40, HEIGHT - 50))

        elif app_state == "CHECKOUT":
            # --- CHECKOUT INPUT LOGIC ---
            if js_click == 1 and js_click_neutral:
                # Reset to menu
                cart.clear()
                app_state = "MENU"
                js_click_neutral = False
                
            # --- DRAWING CHECKOUT UI ---
            msg_surf = font_title.render("ORDER CONFIRMED!", True, TEXT_DARK)
            msg_rect = msg_surf.get_rect(center=(WIDTH//2, 150))
            screen.blit(msg_surf, msg_rect)
            
            order_surf = font_title.render(f"Order Number: #{order_number}", True, HIGHLIGHT_COLOR)
            order_rect = order_surf.get_rect(center=(WIDTH//2, 220))
            screen.blit(order_surf, order_rect)
            
            total_price = sum(item["price"] for item in cart)
            total_surf = font_title.render(f"Total Paid: ${total_price:.2f}", True, TEXT_DARK)
            total_rect = total_surf.get_rect(center=(WIDTH//2, 280))
            screen.blit(total_surf, total_rect)
            
            qr_size = 200
            qr_x = (WIDTH - qr_size) // 2
            qr_y = 350
            draw_mock_qr(screen, qr_x, qr_y, qr_size, order_number)
            
            return_surf = font_price.render("Press Joystick to start a new order", True, TEXT_LIGHT)
            return_rect = return_surf.get_rect(center=(WIDTH//2, 600))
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