# console.py
import pygame
import serial
import random
import sys

# --- 1. CONFIGURATION ---
SERIAL_PORT = 'COM4' 
BAUD_RATE = 115200

# Attempt to open serial, default to keyboard if it fails
try:
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
    USE_SERIAL = True
except:
    USE_SERIAL = False
    ser = None
    print("Serial port not found. Defaulting to keyboard controls.")

pygame.init()
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
font = pygame.font.SysFont("Courier", 30, bold=True)

# --- 2. DATA HANDLING ---
def get_input_data():
    """Reads 'x,y,js,a,b' from Pico or Keyboard fallback."""
    if USE_SERIAL:
        try:
            if ser.in_waiting > 0:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                parts = line.split(',')
                if len(parts) == 5:
                    return [int(p) for p in parts]
        except:
            pass 
        return [50, 50, 0, 0, 0]
    else:
        # Keyboard fallback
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

# --- 3. GALACTIC DEFENDER ---
def run_galactic():
    ship_x = WIDTH // 2
    ship_y = HEIGHT - 60
    bullets = []
    enemies = [[random.randint(0, WIDTH-40), random.randint(-500, 0)] for _ in range(8)]
    score = 0
    shoot_delay = 0 
    
    running = True
    while running:
        screen.fill((5, 5, 25)) 
        data = get_input_data()
        x, y, js_click, btn_a, btn_b = data

        if btn_b == 1: 
            if USE_SERIAL: ser.reset_input_buffer()
            running = False

        # Tolerance applied: 50 +/- 10
        if x < 40: ship_x -= 8
        if x > 60: ship_x += 8
        ship_x = max(0, min(WIDTH-50, ship_x))

        if btn_a == 1 and shoot_delay == 0:
            bullets.append([ship_x + 22, ship_y])
            shoot_delay = 8 
        if shoot_delay > 0: shoot_delay -= 1

        if js_click == 1:
            enemies = [[random.randint(0, WIDTH-40), random.randint(-800, -50)] for _ in range(8)]
            screen.fill((255, 255, 255)) 

        for b in bullets[:]:
            b[1] -= 12
            if b[1] < 0: bullets.remove(b)
            pygame.draw.rect(screen, (255, 255, 0), (b[0], b[1], 5, 15))

        for e in enemies:
            e[1] += 4 + (score // 10)
            if e[1] > HEIGHT: 
                e[1] = -50
                e[0] = random.randint(0, WIDTH-40)
            
            for b in bullets[:]:
                if e[0] < b[0] < e[0]+40 and e[1] < b[1] < e[1]+40:
                    e[1] = -50
                    e[0] = random.randint(0, WIDTH-40)
                    score += 1
                    if b in bullets: bullets.remove(b)
            pygame.draw.rect(screen, (255, 50, 50), (e[0], e[1], 40, 30))

        pygame.draw.polygon(screen, (0, 200, 255), [(ship_x, ship_y + 20), (ship_x + 25, ship_y), (ship_x + 50, ship_y + 20)])
        score_txt = font.render(f"SCORE: {score}", True, (255, 255, 255))
        screen.blit(score_txt, (10, 10))

        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
        pygame.display.flip()
        clock.tick(60)

# --- 4. SNAKE GAME ---
def run_snake():
    CELL_SIZE = 20
    snake = [[100, 100], [80, 100], [60, 100]]
    direction = "RIGHT"
    change_to = direction
    food_pos = [random.randrange(1, WIDTH//CELL_SIZE)*CELL_SIZE, 
                random.randrange(1, HEIGHT//CELL_SIZE)*CELL_SIZE]
    score = 0
    
    running = True
    while running:
        data = get_input_data()
        x, y, js_click, btn_a, btn_b = data
        
        if btn_b == 1: 
            if USE_SERIAL: ser.reset_input_buffer()
            running = False

        # Tolerance applied: 50 +/- 10
        if y < 40 and direction != 'DOWN':  change_to = 'UP'
        elif y > 60 and direction != 'UP':    change_to = 'DOWN'
        elif x < 40 and direction != 'RIGHT': change_to = 'LEFT'
        elif x > 60 and direction != 'LEFT':  change_to = 'RIGHT'
        direction = change_to

        head = list(snake[0])
        if direction == 'UP':    head[1] -= CELL_SIZE
        if direction == 'DOWN':  head[1] += CELL_SIZE
        if direction == 'LEFT':  head[0] -= CELL_SIZE
        if direction == 'RIGHT': head[0] += CELL_SIZE

        if (head[0] < 0 or head[0] >= WIDTH or head[1] < 0 or head[1] >= HEIGHT or head in snake):
            running = False

        snake.insert(0, head)
        if head == food_pos:
            score += 1
            food_pos = [random.randrange(1, WIDTH//CELL_SIZE)*CELL_SIZE, 
                        random.randrange(1, HEIGHT//CELL_SIZE)*CELL_SIZE]
        else:
            snake.pop()

        screen.fill((20, 30, 20))
        pygame.draw.rect(screen, (255, 50, 50), (food_pos[0], food_pos[1], CELL_SIZE-2, CELL_SIZE-2))
        for i, pos in enumerate(snake):
            color = (100, 255, 100) if i == 0 else (50, 150, 50)
            pygame.draw.rect(screen, color, (pos[0], pos[1], CELL_SIZE-2, CELL_SIZE-2))

        score_txt = font.render(f"SCORE: {score}", True, (255, 255, 255))
        screen.blit(score_txt, (10, 10))
        
        speed = (10 + score//3) * (2 if btn_a == 1 else 1)
        pygame.display.flip()
        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
        clock.tick(speed)

# --- 5. MENU ---
def run_menu():
    selected = 0
    games = ["SNAKE", "GALACTIC DEFENDER"]
    if USE_SERIAL: ser.reset_input_buffer()
    
    while True:
        screen.fill((10, 10, 30))
        data = get_input_data()
        y, js_btn = data[1], data[2]

        # Tolerance applied: 50 +/- 10
        if y < 40: selected = 0
        if y > 60: selected = 1

        screen.blit(font.render("--- PICO ARCADE ---", True, (255, 255, 255)), (230, 150))
        for i, game in enumerate(games):
            color = (0, 255, 0) if i == selected else (100, 100, 100)
            screen.blit(font.render(f"{'> ' if i==selected else '  '}{game}", True, color), (260, 250 + i*60))

        if js_btn == 1: 
            if USE_SERIAL: ser.reset_input_buffer()
            return games[selected]

        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()
        pygame.display.flip()
        clock.tick(30)

def main():
    while True:
        choice = run_menu()
        if choice == "SNAKE": run_snake()
        else: run_galactic()

if __name__ == "__main__":
    main()