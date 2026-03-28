import pygame
import math
import random
import sys

# --- CONFIGURAZIONE GCI SCOPE ---
WIDTH, HEIGHT = 1200, 900
RADAR_HEIGHT = 700
UI_HEIGHT = 200
FPS = 60

# Parametro Velocità Base (1x)
BASE_TIME_SPEED = 5.0 

# Parametri Fisici
G_ACCEL = 9.81     
KNOTS_TO_MS = 0.514444

# --- PALETTE COLORI (TEMA RADAR SCURO) ---
COLOR_BG = (10, 15, 10)       
COLOR_GRID = (0, 50, 0)       
COLOR_GRID_AXIS = (0, 100, 0) 
COLOR_TEXT = (0, 200, 0)      
COLOR_TARGET = (255, 50, 50)  
COLOR_FIGHTER = (50, 150, 255)
COLOR_SOLUTION = (255, 200, 0) 
COLOR_THREAT = (255, 0, 0)     
COLOR_SAFE = (0, 255, 0)       
COLOR_MEASURE = (255, 140, 0)    
COLOR_NAV_LINE = (255, 255, 255) 
COLOR_BEARING_LINE = (100, 100, 100) 
COLOR_MARKER = (255, 255, 255)    

# Colori UI
COLOR_PANEL_BG = (30, 35, 30)
COLOR_BOX_INACTIVE = (0, 60, 0)
COLOR_BOX_ACTIVE = (150, 200, 150)
COLOR_BOX_BORDER = (0, 255, 0)
COLOR_BUTTON = (50, 60, 50)
COLOR_BUTTON_HOVER = (80, 90, 80)
COLOR_BUTTON_TEXT = (255, 255, 255)
COLOR_BUTTON_ACTIVE = (120, 160, 120)
COLOR_RESET = (180, 60, 60)          # Colore del pulsante RESET

# Variabili globali
view_center_nm = [0.0, 0.0]
scale_factor = 1.0                   # Inizializzata qui

pygame.init()
FONT_UI = None
FONT_LABEL = None
FONT_INFO = None
FONT_ALERT = None
FONT_TITLE = None

def init_fonts(ui_scale=1.0):
    global FONT_UI, FONT_LABEL, FONT_INFO, FONT_ALERT, FONT_TITLE
    FONT_UI = pygame.font.SysFont("Consolas", max(14, int(14 * ui_scale)))
    FONT_LABEL = pygame.font.SysFont("Arial", max(11, int(11 * ui_scale)), bold=True)
    FONT_INFO = pygame.font.SysFont("Consolas", max(12, int(12 * ui_scale)))
    FONT_ALERT = pygame.font.SysFont("Arial", max(20, int(20 * ui_scale)), bold=True)
    FONT_TITLE = pygame.font.SysFont("Arial", max(30, int(30 * ui_scale)), bold=True)

init_fonts(1.0)

# --- UTILS MATEMATICHE ---
def normalize_angle(angle):
    return angle % 360

def angle_diff(target, current):
    return (target - current + 180) % 360 - 180

# --- CLASSE INPUT BOX ---
class InputBox:
    def __init__(self, x, y, w, h, text, label, callback_func=None):
        self.rect = pygame.Rect(x, y, w, h)
        self.color = COLOR_BOX_INACTIVE
        self.text = text
        self.label = label
        self.txt_surface = FONT_UI.render(text, True, (255,255,255))
        self.active = False
        self.callback = callback_func

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                if not self.active:
                    if self.callback is not None: 
                        self.text = "" 
                    elif self.text == "60":
                        self.text = ""
                    self.txt_surface = FONT_UI.render(self.text, True, (0,0,0))
                self.active = True
            else:
                self.active = False
            self.color = COLOR_BOX_ACTIVE if self.active else COLOR_BOX_INACTIVE
            
        if event.type == pygame.KEYDOWN:
            if self.active:
                if event.key == pygame.K_RETURN:
                    if self.callback:
                        try:
                            val = float(self.text)
                            self.callback(val, 'auto') 
                            self.active = False
                            self.color = COLOR_BOX_INACTIVE
                        except ValueError:
                            self.text = "ERR"
                elif event.key == pygame.K_BACKSPACE:
                    self.text = self.text[:-1]
                else:
                    if event.unicode.isdigit() or event.unicode == '.':
                        self.text += event.unicode
                
                txt_col = (0,0,0) if self.active else (255,255,255)
                self.txt_surface = FONT_UI.render(self.text, True, txt_col)
    
    def update_text(self, new_text):
        self.text = str(new_text)
        txt_col = (0,0,0) if self.active else (255,255,255)
        self.txt_surface = FONT_UI.render(self.text, True, txt_col)

    def draw(self, screen):
        lbl = FONT_LABEL.render(self.label, True, (150, 200, 150))
        screen.blit(lbl, (self.rect.x, self.rect.y - 15))
        pygame.draw.rect(screen, self.color, self.rect) 
        pygame.draw.rect(screen, COLOR_BOX_BORDER, self.rect, 1) 
        screen.blit(self.txt_surface, (self.rect.x + 5, self.rect.y + 5))

# --- CLASSE BOTTONE ---
class Button:
    def __init__(self, x, y, w, h, text, callback_func, color=None):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = text
        self.callback = callback_func
        self.base_color = color if color else COLOR_BUTTON
        self.color = self.base_color
        self.hover = False
        self.active_mode = False

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hover = self.rect.collidepoint(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.hover:
                self.callback()

    def set_active(self, is_active):
        self.active_mode = is_active

    def draw(self, screen):
        if self.hover:
            col = COLOR_BUTTON_HOVER
        elif self.active_mode:
            col = COLOR_BUTTON_ACTIVE
        else:
            col = self.base_color
            
        pygame.draw.rect(screen, col, self.rect)
        pygame.draw.rect(screen, (150, 150, 150), self.rect, 1) 
        txt = FONT_UI.render(self.text, True, COLOR_BUTTON_TEXT)
        txt_rect = txt.get_rect(center=self.rect.center)
        screen.blit(txt, txt_rect)

# --- CLASSE AEREO ---
class Aircraft:
    def __init__(self, x, y, heading, speed_kts, bank_angle, color, name):
        self.x = x 
        self.y = y 
        self.heading = heading      
        self.cmd_heading = heading  
        self.speed_kts = speed_kts
        self.bank_angle = bank_angle 
        self.color = color
        self.name = name
        self.history = [] 
        self.turn_mode = 'auto'

    def set_command(self, heading, direction='auto'):
        self.cmd_heading = normalize_angle(heading)
        self.turn_mode = direction

    def get_velocity_vector_nm(self):
        speed_nms = self.speed_kts / 3600.0
        rad = math.radians(90 - self.heading)
        vx = math.cos(rad) * speed_nms
        vy = math.sin(rad) * speed_nms
        return vx, vy

    def update(self, dt, time_accel):
        v_ms = self.speed_kts * KNOTS_TO_MS
        if v_ms < 50: v_ms = 50 
        tan_phi = math.tan(math.radians(self.bank_angle))
        turn_rate_rad = (G_ACCEL * tan_phi) / v_ms
        turn_rate_deg = math.degrees(turn_rate_rad)
        
        step = turn_rate_deg * dt * BASE_TIME_SPEED * time_accel

        if self.turn_mode == 'auto':
            diff = angle_diff(self.cmd_heading, self.heading)
            if abs(diff) <= step:
                self.heading = self.cmd_heading
            else:
                self.heading += step * (1 if diff > 0 else -1)

        elif self.turn_mode == 'right':
            dist = (self.cmd_heading - self.heading) % 360
            if dist <= step:
                self.heading = self.cmd_heading
                self.turn_mode = 'auto' 
            else:
                self.heading += step

        elif self.turn_mode == 'left':
            dist = (self.heading - self.cmd_heading) % 360
            if dist <= step:
                self.heading = self.cmd_heading
                self.turn_mode = 'auto'
            else:
                self.heading -= step

        self.heading = normalize_angle(self.heading)

        vx, vy = self.get_velocity_vector_nm()
        self.x += vx * dt * BASE_TIME_SPEED * time_accel
        self.y += vy * dt * BASE_TIME_SPEED * time_accel

        freq = 20
        if time_accel > 4: freq = 5
        if pygame.time.get_ticks() % freq == 0: 
            self.history.append((self.x, self.y))
            if len(self.history) > 300: self.history.pop(0)

# --- GRAFICA E CONVERSIONI ---
def nm_to_screen(nm_x, nm_y):
    rel_x = nm_x - view_center_nm[0]
    rel_y = nm_y - view_center_nm[1]
    sx = WIDTH // 2 + rel_x * scale_factor
    sy = RADAR_HEIGHT // 2 - rel_y * scale_factor 
    return int(sx), int(sy)

def screen_to_nm(sx, sy):
    rel_x = (sx - WIDTH // 2) / scale_factor
    rel_y = -(sy - RADAR_HEIGHT // 2) / scale_factor
    nm_x = view_center_nm[0] + rel_x
    nm_y = view_center_nm[1] + rel_y
    return nm_x, nm_y

def draw_dashed_line(surf, color, start_pos, end_pos, width=1, dash_length=8):
    x1, y1 = start_pos
    x2, y2 = end_pos
    if not (0 <= x1 <= WIDTH and 0 <= y1 <= RADAR_HEIGHT) and not (0 <= x2 <= WIDTH and 0 <= y2 <= RADAR_HEIGHT): return
    if (x1, y1) == (x2, y2): return
    dist = math.hypot(x2 - x1, y2 - y1)
    angle = math.atan2(y2 - y1, x2 - x1)
    sin_a, cos_a = math.sin(angle), math.cos(angle)
    for i in range(0, int(dist), dash_length*2):
        s = (x1 + cos_a * i, y1 + sin_a * i)
        e = (x1 + cos_a * (i + dash_length), y1 + sin_a * (i + dash_length))
        pygame.draw.line(surf, color, s, e, width)

def draw_radar_grid(screen):
    min_nm_x, max_nm_y = screen_to_nm(0, 0)
    max_nm_x, min_nm_y = screen_to_nm(WIDTH, RADAR_HEIGHT)
    GRID_SIZE = 50 
    start_x = int(min_nm_x // GRID_SIZE) * GRID_SIZE
    start_y = int(min_nm_y // GRID_SIZE) * GRID_SIZE
    
    current_x = start_x
    while current_x <= max_nm_x + GRID_SIZE:
        sx, _ = nm_to_screen(current_x, 0)
        col = COLOR_GRID_AXIS if current_x == 0 else COLOR_GRID
        pygame.draw.line(screen, col, (sx, 0), (sx, RADAR_HEIGHT), 1)
        if 0 < sx < WIDTH:
            lbl = FONT_INFO.render(f"{current_x}", True, col)
            screen.blit(lbl, (sx + 2, RADAR_HEIGHT - 20))
        current_x += GRID_SIZE
        
    current_y = start_y
    while current_y <= max_nm_y + GRID_SIZE:
        _, sy = nm_to_screen(0, current_y)
        col = COLOR_GRID_AXIS if current_y == 0 else COLOR_GRID
        pygame.draw.line(screen, col, (0, sy), (WIDTH, sy), 1)
        if 0 < sy < RADAR_HEIGHT:
            lbl = FONT_INFO.render(f"{current_y}", True, col)
            screen.blit(lbl, (5, sy - 12))
        current_y += GRID_SIZE

def get_bearing_dist(x1, y1, x2, y2):
    dx = x2 - x1
    dy = y2 - y1
    dist = math.hypot(dx, dy)
    angle_rad = math.atan2(dy, dx)
    bearing = 90 - math.degrees(angle_rad)
    if bearing < 0: bearing += 360
    return bearing, dist

# --- LOGICA GCI ---
def get_aspect_angle(fighter_x, fighter_y, target):
    tgt_tail_heading = (target.heading + 180) % 360
    dx = fighter_x - target.x
    dy = fighter_y - target.y
    angle_rad = math.atan2(dy, dx)
    bearing_t_to_f = 90 - math.degrees(angle_rad)
    if bearing_t_to_f < 0: bearing_t_to_f += 360
    aspect = abs(bearing_t_to_f - tgt_tail_heading)
    if aspect > 180: aspect = 360 - aspect
    return aspect

def get_aspect_label(aspect):
    val = int(aspect / 10)
    if val >= 16: return f"{val} HOT"
    if val <= 4: return f"{val} COLD"
    if 7 <= val <= 11: return f"{val} BEAM"
    return f"{val} FLANK"

def calculate_stern_intercept(fighter, target):
    tgt_rad = math.radians(90 - target.heading)
    ghost_x = target.x - math.cos(tgt_rad) * 2.0
    ghost_y = target.y - math.sin(tgt_rad) * 2.0
    dx = ghost_x - fighter.x
    dy = ghost_y - fighter.y
    vtx, vty = target.get_velocity_vector_nm()
    v_fighter_mag = fighter.speed_kts / 3600.0 
    if v_fighter_mag <= 0: return None, None
    v_diff_sq = (vtx**2 + vty**2) - v_fighter_mag**2
    dot_prod = (dx * vtx + dy * vty)
    d_sq = dx**2 + dy**2
    if abs(v_diff_sq) < 1e-9:
        t = -d_sq / (2 * dot_prod) if dot_prod != 0 else -1
    else:
        delta = dot_prod**2 - v_diff_sq * d_sq
        if delta < 0: return None, None
        t1 = (-dot_prod - math.sqrt(delta)) / v_diff_sq
        t2 = (-dot_prod + math.sqrt(delta)) / v_diff_sq
        t = min(t1, t2) if (t1 > 0 and t2 > 0) else max(t1, t2)
    if t < 0: return None, None
    impact_x = ghost_x + vtx * t
    impact_y = ghost_y + vty * t
    angle_rad = math.atan2(impact_y - fighter.y, impact_x - fighter.x)
    heading = 90 - math.degrees(angle_rad)
    return (heading + 360) % 360, (impact_x, impact_y)

# --- MAIN ---
def main():
    global scale_factor, view_center_nm
    global WIDTH, HEIGHT, RADAR_HEIGHT, UI_HEIGHT
    is_android = sys.platform.startswith("android")
    if is_android:
        info = pygame.display.Info()
        WIDTH, HEIGHT = info.current_w, info.current_h
        RADAR_HEIGHT = int(HEIGHT * 0.72)
        UI_HEIGHT = HEIGHT - RADAR_HEIGHT
        screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
    else:
        screen = pygame.display.set_mode((WIDTH, HEIGHT))

    ui_scale = max(1.0, min(WIDTH / 1200, HEIGHT / 900))
    if is_android:
        ui_scale = max(ui_scale, 1.4)
    init_fonts(ui_scale)

    pygame.display.set_caption("GCI BATTLE MANAGER - CONTROLLER STATION")
    clock = pygame.time.Clock()

    STATE_SETUP = 0
    STATE_RUNNING = 1
    current_state = STATE_SETUP

    target = Aircraft(0,0,0,0, 25.0, COLOR_TARGET, "TGT")
    fighter = Aircraft(0,0,0,0, 30.0, COLOR_FIGHTER, "VIPER 1")
    
    # Stato iniziale per il RESET
    initial_state = None

    selected_aircraft = None
    user_markers = []
    
    show_solution = False
    is_paused = False
    is_rewinding = False
    time_accel = 1 
    state_history = []

    # --- INPUT BOXES ---
    def set_t_h(v, d): target.set_command(v, d)
    def set_t_s(v, d): target.speed_kts = v
    def set_f_h(v, d): fighter.set_command(v, d)
    def set_f_s(v, d): fighter.speed_kts = v

    box_w = int(60 * ui_scale)
    box_h = int(25 * ui_scale)
    row_y = RADAR_HEIGHT + int(0.70 * UI_HEIGHT)
    left_x = int(20 * ui_scale)
    right_x = WIDTH - int(20 * ui_scale) - 2 * box_w - int(10 * ui_scale)
    input_boxes = [
        InputBox(left_x, row_y, box_w, box_h, "", "TGT HDG", set_t_h),
        InputBox(left_x + box_w + int(10 * ui_scale), row_y, box_w, box_h, "", "TGT SPD", set_t_s),
        InputBox(right_x, row_y, box_w, box_h, "", "FTR HDG", set_f_h),
        InputBox(right_x + box_w + int(10 * ui_scale), row_y, box_w, box_h, "", "FTR SPD", set_f_s),
    ]
    
    setup_w, setup_h = int(120 * ui_scale), int(36 * ui_scale)
    setup_distance_input = InputBox(WIDTH//2 - setup_w//2, HEIGHT//2, setup_w, setup_h, "60", "Distanza (NM)")
    
    def start_simulation(dist_val=None):
        nonlocal current_state, initial_state, state_history, is_rewinding
        global scale_factor
        
        if dist_val is None:
            dist_val = random.uniform(60, 400)
        if dist_val <= 0: dist_val = 60

        angle = random.uniform(0, 360)
        rad = math.radians(angle)
        tx = math.cos(rad) * dist_val
        ty = math.sin(rad) * dist_val
        
        th = random.uniform(0, 360)
        ts = random.randint(350, 480) 
        
        target.x, target.y = tx, ty
        target.heading = int(th)
        target.cmd_heading = target.heading
        target.speed_kts = ts
        target.history = []
        
        fighter.x, fighter.y = 0, 0
        fighter.heading = int(random.uniform(0, 360))
        fighter.cmd_heading = fighter.heading
        fighter.speed_kts = 480
        fighter.history = []
        
        # Salva lo stato iniziale per il RESET
        initial_state = {
            'target': {'x': target.x, 'y': target.y, 'heading': target.heading, 'cmd_heading': target.cmd_heading, 'speed': target.speed_kts},
            'fighter': {'x': fighter.x, 'y': fighter.y, 'heading': fighter.heading, 'cmd_heading': fighter.cmd_heading, 'speed': fighter.speed_kts}
        }
        
        scale_factor = max(0.2, min(350 / dist_val, 20.0))
        
        input_boxes[0].update_text(target.cmd_heading)
        input_boxes[1].update_text(target.speed_kts)
        input_boxes[2].update_text(fighter.cmd_heading)
        input_boxes[3].update_text(fighter.speed_kts)
        
        state_history = []
        is_rewinding = False
        current_state = STATE_RUNNING
        capture_state()

    def btn_start_custom():
        try:
            d = float(setup_distance_input.text)
            start_simulation(d)
        except ValueError:
            setup_distance_input.text = "ERR"

    def btn_start_random():
        start_simulation(None)

    def reset_scenario():
        nonlocal initial_state, state_history, is_rewinding
        if initial_state:
            t = initial_state['target']
            f = initial_state['fighter']
            
            target.x = t['x']
            target.y = t['y']
            target.heading = t['heading']
            target.cmd_heading = t['cmd_heading']
            target.speed_kts = t['speed']
            target.history = []
            
            fighter.x = f['x']
            fighter.y = f['y']
            fighter.heading = f['heading']
            fighter.cmd_heading = f['cmd_heading']
            fighter.speed_kts = f['speed']
            fighter.history = []
            
            view_center_nm[:] = [0.0, 0.0]
            user_markers.clear()
            state_history = []
            is_rewinding = False
            capture_state()

    setup_buttons = [
        Button(WIDTH//2 - int(125 * ui_scale), HEIGHT//2 + int(60 * ui_scale), int(110 * ui_scale), int(44 * ui_scale), "START", btn_start_custom),
        Button(WIDTH//2 + int(15 * ui_scale), HEIGHT//2 + int(60 * ui_scale), int(110 * ui_scale), int(44 * ui_scale), "RANDOM", btn_start_random, (100, 100, 150))
    ]

    def cmd_turn(box_idx, direction):
        try:
            val = float(input_boxes[box_idx].text)
            if box_idx == 0: target.set_command(val, direction)
            if box_idx == 2: fighter.set_command(val, direction)
        except: pass

    def toggle_pause(): nonlocal is_paused; is_paused = not is_paused
    def back_to_setup():
        nonlocal current_state
        global view_center_nm
        view_center_nm = [0.0, 0.0]
        user_markers.clear()
        current_state = STATE_SETUP
    
    def toggle_sol(): nonlocal show_solution; show_solution = not show_solution
    def set_speed(val): nonlocal time_accel; time_accel = val
    def toggle_rewind():
        nonlocal is_rewinding, is_paused
        if len(state_history) > 1:
            is_rewinding = not is_rewinding
            if is_rewinding:
                is_paused = False
        else:
            is_rewinding = False

    def capture_state():
        state_history.append({
            'target': {
                'x': target.x, 'y': target.y, 'heading': target.heading,
                'cmd_heading': target.cmd_heading, 'speed_kts': target.speed_kts,
                'turn_mode': target.turn_mode, 'history': target.history.copy()
            },
            'fighter': {
                'x': fighter.x, 'y': fighter.y, 'heading': fighter.heading,
                'cmd_heading': fighter.cmd_heading, 'speed_kts': fighter.speed_kts,
                'turn_mode': fighter.turn_mode, 'history': fighter.history.copy()
            },
            'view_center_nm': view_center_nm.copy(),
            'user_markers': user_markers.copy()
        })
        if len(state_history) > 1800:
            state_history.pop(0)

    def restore_state(snapshot):
        target.x = snapshot['target']['x']
        target.y = snapshot['target']['y']
        target.heading = snapshot['target']['heading']
        target.cmd_heading = snapshot['target']['cmd_heading']
        target.speed_kts = snapshot['target']['speed_kts']
        target.turn_mode = snapshot['target']['turn_mode']
        target.history = snapshot['target']['history'].copy()

        fighter.x = snapshot['fighter']['x']
        fighter.y = snapshot['fighter']['y']
        fighter.heading = snapshot['fighter']['heading']
        fighter.cmd_heading = snapshot['fighter']['cmd_heading']
        fighter.speed_kts = snapshot['fighter']['speed_kts']
        fighter.turn_mode = snapshot['fighter']['turn_mode']
        fighter.history = snapshot['fighter']['history'].copy()

        view_center_nm[:] = snapshot['view_center_nm']
        user_markers.clear()
        user_markers.extend(snapshot['user_markers'])

    # --- BOTTONI RUNNING ---
    main_btn_w, main_btn_h = int(75 * ui_scale), int(30 * ui_scale)
    base_y = RADAR_HEIGHT + int(0.82 * UI_HEIGHT)
    running_buttons = [
        Button(WIDTH//2 - int(210 * ui_scale), base_y, main_btn_w, main_btn_h, "PAUSE", toggle_pause),
        Button(WIDTH//2 - int(125 * ui_scale), base_y, main_btn_w, main_btn_h, "MENU", back_to_setup), 
        Button(WIDTH//2 - int(40 * ui_scale), base_y, main_btn_w, main_btn_h, "NEW", back_to_setup, (100, 50, 50)),
        Button(WIDTH//2 + int(45 * ui_scale), base_y, int(100 * ui_scale), main_btn_h, "SOLUZIONE", toggle_sol),
        Button(WIDTH//2 + int(155 * ui_scale), base_y, main_btn_w, main_btn_h, "RESET", reset_scenario, COLOR_RESET),
        Button(WIDTH//2 + int(240 * ui_scale), base_y, main_btn_w, main_btn_h, "REW", toggle_rewind, (90, 80, 120)),
        
        # Turn Buttons
        Button(left_x, row_y + box_h + int(4 * ui_scale), int(30 * ui_scale), int(24 * ui_scale), "L", lambda: cmd_turn(0, 'left')),
        Button(left_x + int(36 * ui_scale), row_y + box_h + int(4 * ui_scale), int(30 * ui_scale), int(24 * ui_scale), "R", lambda: cmd_turn(0, 'right')),
        Button(right_x, row_y + box_h + int(4 * ui_scale), int(30 * ui_scale), int(24 * ui_scale), "L", lambda: cmd_turn(2, 'left')),
        Button(right_x + int(36 * ui_scale), row_y + box_h + int(4 * ui_scale), int(30 * ui_scale), int(24 * ui_scale), "R", lambda: cmd_turn(2, 'right')),
        
        # Time Compression Buttons
        Button(WIDTH//2 - int(85 * ui_scale), RADAR_HEIGHT + int(8 * ui_scale), int(36 * ui_scale), int(28 * ui_scale), "1x", lambda: set_speed(1)),
        Button(WIDTH//2 - int(40 * ui_scale), RADAR_HEIGHT + int(8 * ui_scale), int(36 * ui_scale), int(28 * ui_scale), "2x", lambda: set_speed(2)),
        Button(WIDTH//2 + int(5 * ui_scale), RADAR_HEIGHT + int(8 * ui_scale), int(36 * ui_scale), int(28 * ui_scale), "4x", lambda: set_speed(4)),
        Button(WIDTH//2 + int(50 * ui_scale), RADAR_HEIGHT + int(8 * ui_scale), int(36 * ui_scale), int(28 * ui_scale), "8x", lambda: set_speed(8)),
    ]

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        mouse_pos = pygame.mouse.get_pos()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT: running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

            pointer_pos = None
            pointer_button = None
            if event.type == pygame.MOUSEBUTTONDOWN:
                pointer_pos = event.pos
                pointer_button = event.button
            elif event.type == pygame.FINGERDOWN:
                pointer_pos = (int(event.x * WIDTH), int(event.y * HEIGHT))
                pointer_button = 1
            
            if current_state == STATE_SETUP:
                setup_distance_input.handle_event(event)
                for btn in setup_buttons: btn.handle_event(event)
                if event.type == pygame.FINGERDOWN:
                    tap_ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {'pos': pointer_pos, 'button': 1})
                    setup_distance_input.handle_event(tap_ev)
                    for btn in setup_buttons:
                        btn.handle_event(tap_ev)
                if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                    if setup_distance_input.active:
                        btn_start_custom()
                
            elif current_state == STATE_RUNNING:
                radar_rect = pygame.Rect(0, 0, WIDTH, RADAR_HEIGHT)
                mouse_in_radar = radar_rect.collidepoint(mouse_pos)

                if event.type == pygame.MOUSEWHEEL:
                    zoom_speed = 0.1 * scale_factor
                    scale_factor += event.y * zoom_speed
                    scale_factor = max(0.01, min(scale_factor, 50.0))
                
                if pointer_pos is not None:
                    pointer_in_radar = radar_rect.collidepoint(pointer_pos)
                    if pointer_button == 1 and pointer_in_radar:
                        sx_t, sy_t = nm_to_screen(target.x, target.y)
                        sx_f, sy_f = nm_to_screen(fighter.x, fighter.y)
                        dist_t = math.hypot(pointer_pos[0] - sx_t, pointer_pos[1] - sy_t)
                        dist_f = math.hypot(pointer_pos[0] - sx_f, pointer_pos[1] - sy_f)
                        if dist_t < 25: selected_aircraft = target
                        elif dist_f < 25: selected_aircraft = fighter
                    
                    if pointer_button == 2 and pointer_in_radar: 
                        cx, cy = screen_to_nm(pointer_pos[0], pointer_pos[1])
                        view_center_nm = [cx, cy]
                        
                    if pointer_button == 3 and pointer_in_radar:
                        click_nm_x, click_nm_y = screen_to_nm(pointer_pos[0], pointer_pos[1])
                        marker_removed = False
                        for mk in user_markers:
                            msx, msy = nm_to_screen(mk[0], mk[1])
                            dist_m = math.hypot(pointer_pos[0] - msx, pointer_pos[1] - msy)
                            if dist_m < 15: 
                                user_markers.remove(mk)
                                marker_removed = True
                                break
                        if not marker_removed:
                            user_markers.append((click_nm_x, click_nm_y))

                for box in input_boxes: box.handle_event(event)
                for btn in running_buttons: btn.handle_event(event)
                if event.type == pygame.FINGERDOWN:
                    tap_ev = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {'pos': pointer_pos, 'button': 1})
                    for box in input_boxes:
                        box.handle_event(tap_ev)
                    for btn in running_buttons:
                        btn.handle_event(tap_ev)

        screen.fill(COLOR_BG)

        if current_state == STATE_SETUP:
            title = FONT_TITLE.render("SCENARIO SETUP", True, COLOR_TEXT)
            tr = title.get_rect(center=(WIDTH//2, HEIGHT//2 - 100))
            screen.blit(title, tr)
            
            info_txt = FONT_UI.render("Inserisci distanza NM o Random (60-400)", True, (150,150,150))
            screen.blit(info_txt, (WIDTH//2 - 140, HEIGHT//2 - 40))
            
            setup_distance_input.draw(screen)
            for btn in setup_buttons: btn.draw(screen)

        elif current_state == STATE_RUNNING:
            if is_rewinding:
                if len(state_history) > 1:
                    state_history.pop()
                    restore_state(state_history[-1])
                else:
                    is_rewinding = False
            elif not is_paused:
                target.update(dt, time_accel)
                fighter.update(dt, time_accel)
                capture_state()

            draw_radar_grid(screen)
            
            sx_t, sy_t = nm_to_screen(target.x, target.y)
            sx_f, sy_f = nm_to_screen(fighter.x, fighter.y)

            for mk in user_markers:
                msx, msy = nm_to_screen(mk[0], mk[1])
                if 0 <= msx <= WIDTH and 0 <= msy <= RADAR_HEIGHT:
                    size = 6
                    pygame.draw.line(screen, COLOR_MARKER, (msx - size, msy - size), (msx + size, msy + size), 2)
                    pygame.draw.line(screen, COLOR_MARKER, (msx - size, msy + size), (msx + size, msy - size), 2)

            bearing, range_nm = get_bearing_dist(fighter.x, fighter.y, target.x, target.y)
            aspect = get_aspect_angle(fighter.x, fighter.y, target)
            aspect_lbl = get_aspect_label(aspect)
            
            suggested_hdg, sol_pt = calculate_stern_intercept(fighter, target)
            if suggested_hdg is None: suggested_hdg = bearing 
            
            draw_dashed_line(screen, COLOR_BEARING_LINE, (sx_f, sy_f), (sx_t, sy_t))
            mid_x = (sx_f + sx_t) // 2
            mid_y = (sy_f + sy_t) // 2
            braa_info = f"{int(bearing):03d}° / {int(range_nm)} NM"
            lbl_braa = FONT_INFO.render(braa_info, True, COLOR_BEARING_LINE)
            bg_rect = lbl_braa.get_rect(center=(mid_x, mid_y))
            pygame.draw.rect(screen, COLOR_BG, bg_rect) 
            screen.blit(lbl_braa, bg_rect)
            
            if show_solution and suggested_hdg is not None:
                rad_sug = math.radians(90 - suggested_hdg)
                ex = sx_f + math.cos(rad_sug) * 100
                ey = sy_f - math.sin(rad_sug) * 100
                pygame.draw.line(screen, COLOR_SOLUTION, (sx_f, sy_f), (ex, ey), 2)
                if sol_pt:
                    spx, spy = nm_to_screen(sol_pt[0], sol_pt[1])
                    pygame.draw.circle(screen, COLOR_SOLUTION, (spx, spy), 4, 1)

            if len(target.history) > 1:
                pts = [nm_to_screen(p[0], p[1]) for p in target.history]
                pygame.draw.lines(screen, target.color, False, pts, 1)
            pygame.draw.circle(screen, target.color, (sx_t, sy_t), 6)
            tr = math.radians(90 - target.heading)
            pygame.draw.line(screen, target.color, (sx_t, sy_t), (sx_t + math.cos(tr)*20, sy_t - math.sin(tr)*20), 2)
            
            lbl_tgt = f"TGT {int(target.heading):03d}° / {target.speed_kts}kts"
            screen.blit(FONT_LABEL.render(lbl_tgt, True, target.color), (sx_t+10, sy_t-10))

            if len(fighter.history) > 1:
                pts = [nm_to_screen(p[0], p[1]) for p in fighter.history]
                pygame.draw.lines(screen, fighter.color, False, pts, 1)
            pygame.draw.circle(screen, fighter.color, (sx_f, sy_f), 6)
            fr = math.radians(90 - fighter.heading)
            pygame.draw.line(screen, fighter.color, (sx_f, sy_f), (sx_f + math.cos(fr)*20, sy_f - math.sin(fr)*20), 2)
            screen.blit(FONT_LABEL.render("VIPER 1", True, fighter.color), (sx_f+10, sy_f-10))
            
            mouse_in_radar = (0 <= mouse_pos[1] <= RADAR_HEIGHT)
            if selected_aircraft and mouse_in_radar:
                 sel_sx, sel_sy = nm_to_screen(selected_aircraft.x, selected_aircraft.y)
                 mx_nm, my_nm = screen_to_nm(mouse_pos[0], mouse_pos[1])
                 b, d = get_bearing_dist(selected_aircraft.x, selected_aircraft.y, mx_nm, my_nm)
                 draw_dashed_line(screen, COLOR_NAV_LINE, (sel_sx, sel_sy), mouse_pos, 2, 6)
                 speed = selected_aircraft.speed_kts
                 if speed > 0:
                     time_s = int((d / speed) * 3600)
                     ete_str = f"{time_s//60:02d}:{time_s%60:02d}"
                 else: ete_str = "--:--"
                 info = f"{int(b):03d}/{d:.1f} ETE:{ete_str}"
                 lbl = FONT_LABEL.render(info, True, COLOR_NAV_LINE)
                 screen.blit(lbl, (mouse_pos[0]+10, mouse_pos[1]))
            
            if mouse_in_radar and selected_aircraft is None:
                mx_nm, my_nm = screen_to_nm(mouse_pos[0], mouse_pos[1])
                mbearing, mdist = get_bearing_dist(fighter.x, fighter.y, mx_nm, my_nm)
                draw_dashed_line(screen, COLOR_MEASURE, (sx_f, sy_f), mouse_pos, 1, 4)
                lbl = FONT_INFO.render(f"{int(mbearing):03d}° / {mdist:.1f} NM", True, COLOR_MEASURE)
                screen.blit(lbl, (mouse_pos[0] + 15, mouse_pos[1] + 15))

            pygame.draw.rect(screen, COLOR_PANEL_BG, (0, RADAR_HEIGHT, WIDTH, UI_HEIGHT))
            pygame.draw.line(screen, (0, 100, 0), (0, RADAR_HEIGHT), (WIDTH, RADAR_HEIGHT), 2)

            threat_color = COLOR_SAFE
            threat_msg = "SAFE"
            if range_nm < 15: 
                threat_color = COLOR_THREAT
                threat_msg = "THREAT: SHORT RANGE"
            elif range_nm < 20 and "HOT" in aspect_lbl:
                threat_color = COLOR_THREAT
                threat_msg = "THREAT: LONG RANGE"
                
            pygame.draw.rect(screen, (20,0,0) if threat_color == COLOR_THREAT else (0,20,0), (WIDTH-300, RADAR_HEIGHT + 30, 280, 40))
            screen.blit(FONT_ALERT.render(threat_msg, True, threat_color), (WIDTH-280, RADAR_HEIGHT + 38))

            for box in input_boxes: box.draw(screen)
            for btn in running_buttons: 
                if btn.text == "1x" and time_accel == 1: btn.set_active(True)
                elif btn.text == "2x" and time_accel == 2: btn.set_active(True)
                elif btn.text == "4x" and time_accel == 4: btn.set_active(True)
                elif btn.text == "8x" and time_accel == 8: btn.set_active(True)
                elif btn.text == "REW" and is_rewinding: btn.set_active(True)
                else: btn.set_active(False)
                btn.draw(screen)

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
