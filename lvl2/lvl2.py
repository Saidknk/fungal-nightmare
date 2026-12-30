import pygame
from player import Player, load_action_frames, flip_frames
import pytmx
import math
import chest
from chest import *
from mobs import Slime, spawn_slimes_from_tmx
from game_over_menu import GameOverMenu
from pause_menu import PauseMenu
import os
import random

# --- SETTINGS ---
os.chdir(os.path.dirname(os.path.abspath(__file__)))
TMX_MAP = "map/tmx/Dungeon1.tmx"
SCREEN_WIDTH, SCREEN_HEIGHT = int(608 * 1.5), int(448 * 1.5)
ZOOM_FACTOR = 2

# Debug mode turns on test shortcuts. Off unless FUNGAL_DEBUG is set to 1.
DEBUG = os.environ.get("FUNGAL_DEBUG") == "1"

# --- INIT ---
pygame.init()
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))  # display must exist first

base_path = os.path.join(os.path.dirname(__file__), "images/Character/Wizard")
idle_frames_right = load_action_frames(base_path, "idle", 0.5)
walk_frames_right = load_action_frames(base_path, "walk", 0.5)
run_frames_right = load_action_frames(base_path, "run", 0.5)
attack_frames_right = load_action_frames(base_path, "attack", 0.5)
hurt_frames_right = load_action_frames(base_path, "hurt", 0.5)
dead_frames_right = load_action_frames(base_path, "dead", 0.5)
idle_frames_left = flip_frames(idle_frames_right)
walk_frames_left = flip_frames(walk_frames_right)
run_frames_left = flip_frames(run_frames_right)
attack_frames_left = flip_frames(attack_frames_right)
hurt_frames_left = flip_frames(hurt_frames_right)
dead_frames_left = flip_frames(dead_frames_right)

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Dungeon Adventure")
clock = pygame.time.Clock()
chest.load_chest_assets()

# Initialize game over menu
game_over_menu = GameOverMenu(SCREEN_WIDTH, SCREEN_HEIGHT)

# --- LOAD MAP USING pytmx ---
tmx_data = pytmx.util_pygame.load_pygame(TMX_MAP)
map_width = tmx_data.width * tmx_data.tilewidth
map_height = tmx_data.height * tmx_data.tileheight

# --- FIND PLAYER SPAWN POINT FROM TMX ---
spawn_x, spawn_y = 0, 0
for obj in tmx_data.objects:
    if obj.name == "PlayerSpawn":
        spawn_x, spawn_y = obj.x, obj.y
        break

# --- ANIMATION SETUP ---
ANIMATED_LAYER_NAMES = ["water_effect", "Gate", "traps", "Lights", "traps_hidden", "fog", "Door", "Chest"]
DOOR_LAYER_NAME = "Door"
layer_animations = {}

for layer in tmx_data.layers:
    if isinstance(layer, pytmx.TiledTileLayer):
        if layer.name in ANIMATED_LAYER_NAMES:
            layer_animations[layer.name] = {}
            for x, y, gid in layer:
                if gid == 0:
                    continue
                props = tmx_data.get_tile_properties_by_gid(gid)
                if props and "frames" in props:
                    layer_animations[layer.name][(x, y)] = {
                        "frames": props["frames"],
                        "current": 0,
                        "timer": 0
                    }
        elif layer.name == "Door":
            layer_animations["Door"] = {}
            for x, y, gid in layer:
                if gid == 0:
                    continue
                props = tmx_data.get_tile_properties_by_gid(gid)
                if props and "frames" in props:
                    layer_animations["Door"][(x, y)] = {
                        "frames": props["frames"],
                        "current": 0,
                        "timer": 0
                    }
                else:
                    layer_animations["Door"][(x, y)] = {
                        "frames": [(gid, 200)] * 4,
                        "current": 0,
                        "timer": 0
                    }


# --- ANIMATION UPDATE FUNCTION ---
def update_layer_animation(dt):
    for layer_name, tiles in list(layer_animations.items()):
        for info in tiles.values():
            # Special case for Door / Chest
            if layer_name in ("Door", "Chest"):
                # When actively opening
                if info.get("opening", False):
                    info["open_timer"] = info.get("open_timer", 0) + dt
                    if info["open_timer"] >= 120:
                        info["open_timer"] = 0
                        info["current"] += 1
                        if info["current"] >= len(info["frames"]) // 2:
                            info["current"] = len(info["frames"]) // 2
                            info["opening"] = False
                            info["opened"] = True
                    continue  # don't animate normally while opening

                # When fully opened, hold on final frame (no looping)
                if info.get("opened", False):
                    continue  # skip normal animation

                # Otherwise (closed), stay at first frame
                info["current"] = 0
                continue

            # --- normal looping animation (for water, lights, etc) ---
            info["timer"] += dt
            frame_gid, duration = info["frames"][info["current"]]
            if info["timer"] >= duration:
                info["timer"] = 0
                info["current"] = (info["current"] + 1) % len(info["frames"])


# --- COLLISION SETUP ---
wall_rects = []
door_rects = []
chest_rects = []
trap_tile_positions = []

for layer in tmx_data.layers:
    if isinstance(layer, pytmx.TiledTileLayer):
        if layer.name == "colision":
            for x, y, gid in layer:
                if gid == 0:
                    continue
                rect = pygame.Rect(
                    x * tmx_data.tilewidth, y * tmx_data.tileheight,
                    tmx_data.tilewidth, tmx_data.tileheight
                )
                wall_rects.append(rect)

        elif layer.name == "Door_hidden":
            for x, y, gid in layer:
                if gid == 0:
                    continue
                rect = pygame.Rect(
                    x * tmx_data.tilewidth, y * tmx_data.tileheight,
                    tmx_data.tilewidth, tmx_data.tileheight
                )
                door_rects.append(rect)

        elif layer.name == "traps_hidden":
            for x, y, gid in layer:
                if gid == 0:
                    continue
                trap_tile_positions.append((x, y))

        elif layer.name == "Chest":
            for x, y, gid in layer:
                if gid == 0:
                    continue
                rect = pygame.Rect(
                    x * tmx_data.tilewidth, y * tmx_data.tileheight,
                    tmx_data.tilewidth, tmx_data.tileheight
                )
                chest_rects.append(rect)

# --- FIND EXIT DOOR FROM TMX ---
EXIT_DOOR_POSITION = None
exit_door_rect = None
level_complete = False

for obj in tmx_data.objects:
    if obj.name == "ExitDoor":
        EXIT_DOOR_POSITION = (obj.x, obj.y)
        exit_door_rect = pygame.Rect(obj.x, obj.y, obj.width, obj.height)
        print(f"🚪 Exit door found at position: {EXIT_DOOR_POSITION}")
        break

# If no ExitDoor found in objects, check tile properties
if exit_door_rect is None:
    for layer in tmx_data.layers:
        if isinstance(layer, pytmx.TiledTileLayer) and layer.name == "Door":
            for x, y, gid in layer:
                if gid == 0:
                    continue
                props = tmx_data.get_tile_properties_by_gid(gid)
                if props and props.get("exit", False):
                    exit_door_rect = pygame.Rect(
                        x * tmx_data.tilewidth,
                        y * tmx_data.tileheight,
                        tmx_data.tilewidth,
                        tmx_data.tileheight
                    )
                    EXIT_DOOR_POSITION = (exit_door_rect.x, exit_door_rect.y)
                    print(f"🚪 Exit door found at tile position: ({x}, {y})")
                    break

# If still no exit door, use the first door as exit
if exit_door_rect is None and door_rects:
    exit_door_rect = door_rects[0]
    print("⚠️ No ExitDoor found in TMX, using first door as exit")

# --- FUNCTION: ACTIVE TRAPS ---
def get_active_trap_rects():
    active = []
    trap_anim = layer_animations.get("traps_hidden", {})
    for (x, y), info in trap_anim.items():
        curr = info["current"]
        if 4 <= curr <= 5:
            r = pygame.Rect(
                x * tmx_data.tilewidth, y * tmx_data.tileheight,
                tmx_data.tilewidth, tmx_data.tileheight
            )
            active.append(r)
    return active


# --- DOOR UNLOCK FUNCTION ---
def unlock_connected_doors(door_rect, threshold=40):
    """Unlock doors, with special handling for exit door"""
    door_layer_name = "Door"
    if door_layer_name not in layer_animations:
        print("⚠️ No Door layer animations available.")
        return

    # Check if this is the exit door
    is_exit_door = (door_rect == exit_door_rect)

    connected = [d for d in door_rects if door_rect.colliderect(d.inflate(threshold, threshold))]
    if not connected:
        print("No nearby doors.")
        return

    affected_keys = set()
    for d in connected:
        tx = d.x // tmx_data.tilewidth
        ty = d.y // tmx_data.tileheight
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                key = (tx + dx, ty + dy)
                if key in layer_animations[door_layer_name]:
                    affected_keys.add(key)

    for key in affected_keys:
        info = layer_animations[door_layer_name].get(key)
        if info:
            info["opening"] = True
            info["open_timer"] = 0

    # Remove from door_rects
    for d in connected:
        if d in door_rects:
            door_rects.remove(d)

    # If this was the exit door, give special message
    if is_exit_door:
        print("🚪 Exit door unlocked! Enter to complete level.")


# --- NEARBY CHECK FUNCTIONS ---
def get_nearby_door(player_rect, range_px=10):
    for door in door_rects:
        if player_rect.colliderect(door.inflate(range_px, range_px)):
            return door
    return None


def get_nearby_chest(player_rect, range_px=-6):
    for chest in chest_rects:
        if player_rect.colliderect(chest.inflate(range_px, range_px)):
            return chest
    return None


def complete_level():
    """Handle level completion"""
    global level_complete

    print("🎉 Level completed!")
    level_complete = True

    # Show completion message
    font = pygame.font.SysFont("Arial", 48, bold=True)
    small_font = pygame.font.SysFont("Arial", 24)

    # Create a dark overlay
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    screen.blit(overlay, (0, 0))

    # Draw completion text
    text = font.render("LEVEL COMPLETED!", True, (255, 215, 0))
    text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 50))
    screen.blit(text, text_rect)

    # Draw continue prompt
    prompt = small_font.render("Press SPACE to continue or R to restart", True, (255, 255, 255))
    prompt_rect = prompt.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50))
    screen.blit(prompt, prompt_rect)

    pygame.display.flip()

    # Wait for player input
    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    # Continue to next level (for now, just reset)
                    reset_level()
                    level_complete = False
                    waiting = False
                elif event.key == pygame.K_r:
                    reset_level()
                    level_complete = False
                    waiting = False


def check_level_completion(player_rect):
    """Check if player reaches the exit door"""
    if exit_door_rect is None:
        return False

    # Check if player is touching the exit door and it's open
    if player_rect.colliderect(exit_door_rect.inflate(10, 10)):
        # Check if the exit door is opened in animations
        tx = exit_door_rect.x // tmx_data.tilewidth
        ty = exit_door_rect.y // tmx_data.tileheight

        door_info = layer_animations.get("Door", {}).get((tx, ty))
        if door_info and door_info.get("opened", False):
            return True

    return False


# --- DRAW: Zoomed, Centered Camera Rendering ---
def draw_zoomed_centered_view(screen, player, slimes, debug_draw=False):
    """
    Renders the entire map and player to an offscreen map_surface (unscaled),
    scales it by ZOOM_FACTOR, then crops/blits the visible area centered on player.
    Also draws scaled debug overlays for collisions, traps, doors.
    """

    # 1) Create map surface
    map_surface = pygame.Surface((map_width, map_height), pygame.SRCALPHA)
    map_surface.fill((0, 0, 0, 0))  # transparent

    tile_w, tile_h = tmx_data.tilewidth, tmx_data.tileheight

    # 2) Draw layers
    for layer in tmx_data.visible_layers:
        if isinstance(layer, pytmx.TiledTileLayer):
            for x, y, gid in layer:
                draw_gid = gid
                if layer.name in layer_animations and (x, y) in layer_animations[layer.name]:
                    anim_info = layer_animations[layer.name][(x, y)]
                    draw_gid, _ = anim_info["frames"][anim_info["current"]]

                if draw_gid == 0:
                    continue

                tile_img = tmx_data.get_tile_image_by_gid(draw_gid)
                if tile_img:
                    map_surface.blit(tile_img, (x * tile_w, y * tile_h))

    # 3) Draw slimes FIRST (so player can be on top)
    for slime in slimes:
        map_surface.blit(slime.image, slime.rect)

    # 4) Draw player AFTER slimes
    map_surface.blit(player.image, player.rect)

    # 5) Scale map surface
    zoomed_w = int(map_surface.get_width() * ZOOM_FACTOR)
    zoomed_h = int(map_surface.get_height() * ZOOM_FACTOR)
    if zoomed_w <= 0 or zoomed_h <= 0:
        return (0, 0)

    zoomed_map = pygame.transform.smoothscale(map_surface, (zoomed_w, zoomed_h))

    # 6) Center camera on player
    player_center_x = player.rect.centerx * ZOOM_FACTOR
    player_center_y = player.rect.centery * ZOOM_FACTOR
    screen_center_x = SCREEN_WIDTH // 2
    screen_center_y = SCREEN_HEIGHT // 2

    offset_x = int(player_center_x - screen_center_x)
    offset_y = int(player_center_y - screen_center_y)

    offset_x = max(0, min(offset_x, zoomed_map.get_width() - SCREEN_WIDTH))
    offset_y = max(0, min(offset_y, zoomed_map.get_height() - SCREEN_HEIGHT))

    visible_area = pygame.Rect(offset_x, offset_y, SCREEN_WIDTH, SCREEN_HEIGHT)
    screen.blit(zoomed_map, (0, 0), visible_area)

    # 7) Debug overlays
    if debug_draw:
        def logical_to_screen_rect(r):
            sx = int(r.x * ZOOM_FACTOR - offset_x)
            sy = int(r.y * ZOOM_FACTOR - offset_y)
            sw = int(r.width * ZOOM_FACTOR)
            sh = int(r.height * ZOOM_FACTOR)
            return pygame.Rect(sx, sy, sw, sh)

        for wr in wall_rects:
            pygame.draw.rect(screen, (0, 255, 0), logical_to_screen_rect(wr), 2)
        for dr in door_rects:
            pygame.draw.rect(screen, (50, 150, 255), logical_to_screen_rect(dr), 2)
        for tr in get_active_trap_rects():
            pygame.draw.rect(screen, (255, 50, 50), logical_to_screen_rect(tr), 2)

    return offset_x, offset_y


# --- FOG SURFACE ---
class AnimatedFog:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.time = 0

        # Create fog layers for better performance
        self.base_fog = self.create_base_fog()
        self.moving_fog = self.create_moving_fog()

    def create_base_fog(self):
        """Create a static base fog layer"""
        fog_surface = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        center_x, center_y = self.screen_width // 2, self.screen_height // 2
        max_dist = max(center_x, center_y)

        # Use larger blocks for better performance
        for y in range(0, self.screen_height, 8):
            for x in range(0, self.screen_width, 8):
                dist = math.hypot(x - center_x, y - center_y)
                alpha = min(100, int(30 + (dist / max_dist) * 70))
                color = (40, 80, 40, alpha)
                pygame.draw.rect(fog_surface, color, (x, y, 8, 8))

        return fog_surface

    def create_moving_fog(self):
        """Create a moving fog overlay with larger, fewer particles"""
        fog_surface = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)

        # Create fewer, larger fog wisps
        self.wisps = []
        for _ in range(15):  # Reduced from 80 to 15
            self.wisps.append({
                'x': random.randint(-100, self.screen_width + 100),
                'y': random.randint(-100, self.screen_height + 100),
                'size': random.randint(80, 200),  # Larger sizes
                'speed_x': random.uniform(-0.5, 0.5),
                'speed_y': random.uniform(-0.2, 0.2),
                'alpha': random.randint(15, 40),
                'pulse_speed': random.uniform(0.001, 0.003)
            })

        return fog_surface

    def update(self, dt):
        self.time += dt * 0.001

        # Update wisp positions
        for wisp in self.wisps:
            wisp['x'] += wisp['speed_x']
            wisp['y'] += wisp['speed_y']

            # Wrap around screen
            if wisp['x'] < -wisp['size']:
                wisp['x'] = self.screen_width + wisp['size']
            if wisp['x'] > self.screen_width + wisp['size']:
                wisp['x'] = -wisp['size']
            if wisp['y'] < -wisp['size']:
                wisp['y'] = self.screen_height + wisp['size']
            if wisp['y'] > self.screen_height + wisp['size']:
                wisp['y'] = -wisp['size']

    def draw(self, screen):
        # Draw base fog (static, pre-rendered)
        screen.blit(self.base_fog, (0, 0))

        # Create moving fog overlay
        moving_fog = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        moving_fog.fill((0, 0, 0, 0))

        # Draw wisps
        for wisp in self.wisps:
            # Pulsing alpha
            pulse = math.sin(self.time * wisp['pulse_speed']) * 0.4 + 0.6
            current_alpha = int(wisp['alpha'] * pulse)

            # Draw soft circular fog wisp
            wisp_surface = pygame.Surface((wisp['size'], wisp['size']), pygame.SRCALPHA)

            # Draw gradient circle
            center = wisp['size'] // 2
            for radius in range(wisp['size'] // 2, 0, -10):  # Larger steps for performance
                alpha = max(0, current_alpha - (wisp['size'] // 2 - radius) // 3)
                if alpha > 0:
                    color = (50, 100, 50, alpha)
                    pygame.draw.circle(wisp_surface, color, (center, center), radius)

            moving_fog.blit(wisp_surface,
                            (wisp['x'] - center, wisp['y'] - center))

        # Draw the moving fog overlay
        screen.blit(moving_fog, (0, 0))


# Replace your fog initialization:
fog_system = AnimatedFog(SCREEN_WIDTH, SCREEN_HEIGHT)


# --- VIEW DISTANCE SYSTEM ---
class ViewSystem:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.time = 0

        # Darkness base surface
        self.dark_overlay = pygame.Surface((screen_width, screen_height), pygame.SRCALPHA)

    def update(self, dt, player_vision=1.0):
        self.time += dt * 0.001
        self.player_vision = player_vision  # Store the vision value

    def draw(self, screen, player_x, player_y, offset_x, offset_y, zoom_factor):
        # Fill screen with dark overlay
        self.dark_overlay.fill((0, 0, 0, 240))  # Base darkness

        # Player position on screen
        screen_player_x = int(player_x * zoom_factor - offset_x)
        screen_player_y = int(player_y * zoom_factor - offset_y)

        # Vision radius - use the stored player_vision value
        base_radius = 100
        vision_radius = int(base_radius * self.player_vision)  # This uses the vision multiplier

        # Create gradient surface
        vision_surface = pygame.Surface((vision_radius * 2, vision_radius * 2), pygame.SRCALPHA)

        # Draw gradient from center (clear) to edge (dark)
        for radius in range(vision_radius, 0, -2):
            # REVERSED: Center = 0 alpha (fully clear), Edge = 255 (fully dark)
            progress = radius / vision_radius
            # Use inverted progress: 1 at center, 0 at edge
            inverted_progress = 1 - progress
            # Apply power curve to make center larger and clearer
            alpha = int(255 * (inverted_progress ** 0.3))  # Much clearer center
            pygame.draw.circle(
                vision_surface,
                (0, 0, 0, alpha),
                (vision_radius, vision_radius),
                radius
            )

        # Subtract the gradient (makes center clear)
        self.dark_overlay.blit(
            vision_surface,
            (screen_player_x - vision_radius, screen_player_y - vision_radius),
            special_flags=pygame.BLEND_RGBA_SUB
        )

        # Draw final overlay
        screen.blit(self.dark_overlay, (0, 0))


# Initialize torch view system
view_system = ViewSystem(SCREEN_WIDTH, SCREEN_HEIGHT)


def draw_health(screen, player):
    # Health bar dimensions and position
    bar_width = 250
    bar_height = 28
    x, y = 20, 20

    # Health bar background (dark with border)
    pygame.draw.rect(screen, (30, 30, 30), (x - 2, y - 2, bar_width + 4, bar_height + 4), 0, 5)
    pygame.draw.rect(screen, (50, 20, 20), (x, y, bar_width, bar_height), 0, 4)

    # Health fill with gradient effect
    fill_width = int((player.health / player.max_health) * bar_width)
    if fill_width > 0:
        # Color changes based on health percentage
        health_percent = player.health / player.max_health
        if health_percent > 0.7:
            color = (100, 220, 100)  # Green
        elif health_percent > 0.3:
            color = (220, 180, 60)  # Orange
        else:
            color = (220, 80, 60)  # Red

        # Flash red when recently damaged
        if player.hit_effect_timer > 0:
            flash_intensity = (player.hit_effect_timer / player.hit_effect_duration)
            color = (
                min(255, color[0] + int(100 * flash_intensity)),
                max(0, color[1] - int(100 * flash_intensity)),
                max(0, color[2] - int(100 * flash_intensity))
            )

        # Main health fill
        pygame.draw.rect(screen, color, (x, y, fill_width, bar_height), 0, 4)

        # Highlight effect on top - FIXED: Ensure values don't exceed 255
        highlight_height = bar_height // 3
        highlight_color = (
            min(255, color[0] + 35),
            min(255, color[1] + 35),
            min(255, color[2] + 35)
        )
        pygame.draw.rect(screen, highlight_color, (x, y, fill_width, highlight_height), 0, 4)

    # Health text
    font = pygame.font.SysFont("Arial", 18, bold=True)
    health_text = f"{player.health}/{player.max_health}"
    text_surface = font.render(health_text, True, (255, 255, 255))
    text_rect = text_surface.get_rect(center=(x + bar_width // 2, y + bar_height // 2))

    # Text shadow for better readability
    shadow_surface = font.render(health_text, True, (0, 0, 0))
    screen.blit(shadow_surface, (text_rect.x + 1, text_rect.y + 1))
    screen.blit(text_surface, text_rect)

    # Player name/class
    name_font = pygame.font.SysFont("Arial", 14)
    name_text = name_font.render("Wizard", True, (200, 200, 255))
    screen.blit(name_text, (x, y - 18))

    # Damage indicator when recently hit
    if player.hit_effect_timer > 0:
        damage_font = pygame.font.SysFont("Arial", 12)
        damage_text = damage_font.render("HIT!", True, (255, 50, 50))
        screen.blit(damage_text, (x + bar_width + 5, y + 5))


def draw_interaction_hints(screen, player, offset_x, offset_y, zoom_factor):
    """Draw centered interaction hints above the player with better visuals"""
    # Convert player position to screen coordinates
    screen_x = int(player.rect.centerx * zoom_factor - offset_x)
    screen_y = int(player.rect.centery * zoom_factor - offset_y - 50)

    # Check for nearby interactions
    near_door = get_nearby_door(player.rect)
    near_chest = None
    for ch in chest_rects:
        if player.rect.colliderect(ch.inflate(-6, -6)):
            near_chest = ch
            break

    # Only show one hint at a time (chest priority over door)
    if near_chest:
        draw_hint(screen, "Press E to open chest", (255, 215, 0), screen_x, screen_y)
    elif near_door:
        if near_door == exit_door_rect:
            # Check if exit door is already open
            tx = exit_door_rect.x // tmx_data.tilewidth
            ty = exit_door_rect.y // tmx_data.tileheight
            door_info = layer_animations.get("Door", {}).get((tx, ty))

            if door_info and door_info.get("opened", False):
                draw_hint(screen, "ENTER to complete level", (50, 255, 100), screen_x, screen_y)
            else:
                draw_hint(screen, "Press E to unlock exit", (100, 255, 100), screen_x, screen_y)
        else:
            draw_hint(screen, "Press E to open door", (100, 200, 255), screen_x, screen_y)


def draw_hint(screen, text, color, x, y):
    """Draw a beautifully styled interaction hint centered above position"""
    # Create fonts
    hint_font = pygame.font.SysFont("Arial", 18, bold=True)
    key_font = pygame.font.SysFont("Arial", 16, bold=True)

    # Render text
    text_surface = hint_font.render(text, True, color)
    text_rect = text_surface.get_rect(center=(x, y - 40))

    # Create background with rounded corners effect
    bg_padding = 10
    bg_rect = pygame.Rect(
        text_rect.left - bg_padding,
        text_rect.top - bg_padding // 2,
        text_rect.width + bg_padding * 2,
        text_rect.height + bg_padding
    )

    # Draw background with border
    pygame.draw.rect(screen, (20, 20, 20, 200), bg_rect, border_radius=8)
    pygame.draw.rect(screen, color, bg_rect, 2, border_radius=8)

    # Draw text with shadow for better readability
    shadow_surface = hint_font.render(text, True, (0, 0, 0))
    screen.blit(shadow_surface, (text_rect.x + 1, text_rect.y + 1))
    screen.blit(text_surface, text_rect)

    # Optional: Draw a small key icon or E key visualization
    key_bg = pygame.Rect(text_rect.left - 25, text_rect.centery - 10, 20, 20)
    pygame.draw.rect(screen, (60, 60, 60), key_bg, border_radius=4)
    pygame.draw.rect(screen, color, key_bg, 2, border_radius=4)

    key_text = key_font.render("E", True, color)
    key_rect = key_text.get_rect(center=key_bg.center)
    screen.blit(key_text, key_rect)


def draw_damage_effect(screen, player, offset_x, offset_y, zoom_factor):
    """Draw visual feedback when player takes damage"""
    if player.hit_effect_timer > 0:
        # Calculate screen position
        screen_x = int(player.rect.centerx * zoom_factor - offset_x)
        screen_y = int(player.rect.centery * zoom_factor - offset_y)

        # Draw red screen flash (subtle)
        flash_alpha = min(100, int(player.hit_effect_timer / player.hit_effect_duration * 100))
        if flash_alpha > 0:  # Only draw if there's actually an alpha value
            flash_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            flash_surface.fill((255, 0, 0, flash_alpha))
            screen.blit(flash_surface, (0, 0))

        # Draw damage indicator text (only briefly)
        if player.hit_effect_timer > player.hit_effect_duration - 100:
            font = pygame.font.SysFont("Arial", 24, bold=True)
            damage_text = font.render(f"-{player.attack_damage if hasattr(player, 'attack_damage') else 10}", True,
                                      (255, 50, 50))
            text_rect = damage_text.get_rect(center=(screen_x, screen_y - 30))

            # Text shadow
            shadow_text = font.render(f"-{player.attack_damage if hasattr(player, 'attack_damage') else 10}", True,
                                      (0, 0, 0))
            screen.blit(shadow_text, (text_rect.x + 2, text_rect.y + 2))
            screen.blit(damage_text, text_rect)


# --- Game Over Screen ---
def game_over_screen(events=None):
    if not game_state["game_over"]:
        return False

    import __main__
    dt = clock.get_time()
    game_over_menu.update(dt)

    slimes_killed = __main__.slime_stats.get("killed", 0)
    total_slimes = __main__.slime_stats.get("original_spawned", __main__.slime_stats.get("spawned", 0))

    respawn_rect, menu_rect = game_over_menu.draw(screen, slimes_killed, total_slimes)

    # Handle input with the provided events
    if events is None:
        events = pygame.event.get()

    result = game_over_menu.handle_events(events, respawn_rect, menu_rect)

    if result == "respawn":
        reset_level()
        __main__.game_state["game_over"] = False
        __main__.game_state["timer"] = 0
        print("✅ Respawn complete — back to game loop")
        return "respawn"


    elif result == "menu":
        print("Returning to main menu...")
        pygame.quit()
        exit()

    # Check for quit events in game over screen
    for event in events:
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()

    pygame.display.flip()
    return True


# --- Reset Level (rebuild logical rects & animations) ---
def reset_level():
    import __main__
    global tmx_data, layer_animations, wall_rects, door_rects, chest_rects
    global player, all_sprites, game_over, game_over_timer, slimes, level_complete

    print("🔄 Resetting level...")

    # --- Safety: Ensure global containers exist ---
    if "layer_animations" not in globals() or layer_animations is None:
        layer_animations = {}
    if "wall_rects" not in globals() or wall_rects is None:
        wall_rects = []
    if "door_rects" not in globals() or door_rects is None:
        door_rects = []
    if "chest_rects" not in globals() or chest_rects is None:
        chest_rects = []

    # --- Reset flags ---
    level_complete = False
    game_over = False
    game_over_timer = 0

    # --- Reset slime stats ---
    __main__.slime_stats["killed"] = 0

    # --- Reload TMX map ---
    tmx_data = pytmx.util_pygame.load_pygame(TMX_MAP)

    # --- Rebuild animations ---
    layer_animations.clear()
    for layer in tmx_data.layers:
        if isinstance(layer, pytmx.TiledTileLayer):
            if layer.name in ANIMATED_LAYER_NAMES or layer.name == "Door":
                layer_animations[layer.name] = {}
                for x, y, gid in layer:
                    if gid == 0:
                        continue
                    props = tmx_data.get_tile_properties_by_gid(gid)
                    frames = props.get("frames", [(gid, 200)]) if props else [(gid, 200)]
                    layer_animations[layer.name][(x, y)] = {
                        "frames": frames,
                        "current": 0,
                        "timer": 0
                    }

    # --- Rebuild collision rects ---
    wall_rects.clear()
    door_rects.clear()
    chest_rects.clear()

    for layer in tmx_data.layers:
        if not isinstance(layer, pytmx.TiledTileLayer):
            continue
        if layer.name == "colision":
            for x, y, gid in layer:
                if gid:
                    wall_rects.append(pygame.Rect(
                        x * tmx_data.tilewidth,
                        y * tmx_data.tileheight,
                        tmx_data.tilewidth,
                        tmx_data.tileheight))
        elif layer.name == "Door_hidden":
            for x, y, gid in layer:
                if gid:
                    door_rects.append(pygame.Rect(
                        x * tmx_data.tilewidth,
                        y * tmx_data.tileheight,
                        tmx_data.tilewidth,
                        tmx_data.tileheight))
        elif layer.name == "Chest":
            for x, y, gid in layer:
                if gid:
                    chest_rects.append(pygame.Rect(
                        x * tmx_data.tilewidth,
                        y * tmx_data.tileheight,
                        tmx_data.tilewidth,
                        tmx_data.tileheight))

    # --- Reset chests ---
    chest.reset_chests()

    # --- Reset player safely ---
    try:
        player.reset_position()
        player.reset_health()
        player.reset_upgrades()
        print("✅ Player reset successfully")
    except Exception:
        print("⚠️ Recreating player...")
        player = Player(
            idle_frames_right, idle_frames_left,
            walk_frames_right, walk_frames_left,
            run_frames_right, run_frames_left,
            attack_frames_right, attack_frames_left,
            hurt_frames_right, hurt_frames_left,
            dead_frames_right, dead_frames_left,
            game_over_ref=game_state,
            walls=wall_rects,
            doors=door_rects,
            map_w=map_width,
            map_h=map_height,
            get_traps_func=get_active_trap_rects
        )

    # --- Respawn slimes ---
    slimes = spawn_slimes_from_tmx(
        tmx_data, player, wall_rects, door_rects, map_width, map_height
    )
    print(f"🧪 Spawned {len(slimes)} new slimes")

    # --- Rebuild all sprite groups ---
    all_sprites = pygame.sprite.Group(player, *slimes)

    # --- Sync globals with __main__ ---
    __main__.player = player
    __main__.slimes = slimes
    __main__.all_sprites = all_sprites
    __main__.wall_rects = wall_rects
    __main__.door_rects = door_rects
    __main__.chest_rects = chest_rects
    __main__.layer_animations = layer_animations
    __main__.tmx_data = tmx_data

    print(f"✅ Level reset complete | Chests: {len(chest_rects)} | Slimes: {len(slimes)}")

    __main__.player = player
    __main__.slimes = slimes
    __main__.all_sprites = all_sprites

    print(f"🎯 After reset: player={player}, slimes={len(slimes)}, sprites={len(all_sprites)}")



# --- Initialize Game State ---
# Global variables
game_over = False
game_over_timer = 0
chest_open_timer = 0
chest_open_delay = 600  # milliseconds (0.6s delay before chest UI shows)
chest_opening = False
slimes = None
slime_stats = {
    "original_spawned": None,
    "spawned": 0,
    "killed": 0
}
game_state = {"game_over": False, "timer": 0}


def main():
    global level_complete

    game_paused = False
    player = Player(
        idle_frames_right, idle_frames_left,
        walk_frames_right, walk_frames_left,
        run_frames_right, run_frames_left,
        attack_frames_right, attack_frames_left,
        hurt_frames_right, hurt_frames_left,
        dead_frames_right, dead_frames_left,
        game_over_ref=game_state,
        walls=wall_rects,
        doors=door_rects,
        map_w=map_width,
        map_h=map_height,
        get_traps_func=get_active_trap_rects)

    slimes = spawn_slimes_from_tmx(tmx_data, player, wall_rects, door_rects, map_width, map_height)
    all_sprites = pygame.sprite.Group(player, slimes)

    # --- Debug overlay toggle ---
    debug_draw = False  # True = draw scaled collision/trap/door outlines

    # --- MAIN GAME LOOP ---
    running = True
    is_chest_opening = False  # Flag to pause mobs when chest UI is open

    while running:
        dt = clock.tick(144)  # milliseconds per frame
        chest.update_chest_cooldown(dt)

        # --- Event handling ---
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                running = False

            # Handle mouse click for chest UI
            if event.type == pygame.MOUSEBUTTONDOWN:
                handle_mouse_click(event.pos)

            if handle_key_press(event):
                continue

            elif event.type == pygame.KEYDOWN:
                if DEBUG and event.key == pygame.K_F3:  # Debug only: show collision outlines
                    debug_draw = not debug_draw
                elif event.key == pygame.K_r and game_state["game_over"]:
                    reset_level()
                    game_state["game_over"] = False
                    game_state["timer"] = 0
                elif event.key == pygame.K_m and game_state["game_over"]:
                    print("Returning to main menu...")
                    pygame.quit()
                    exit()

                # Player attack - SIMPLIFIED
                elif event.key == pygame.K_SPACE and not game_state["game_over"] and not is_chest_opening:
                    player.attack()

        # --- Game over handling ---
        if game_state["game_over"]:
            result = game_over_screen(events)
            if result == "respawn":
                # Refresh all global references
                from __main__ import player, slimes, all_sprites
                continue  # back to game loop
            continue

        # --- Level completion check ---
        if not level_complete and check_level_completion(player.rect):
            complete_level()

        # --- Update animations and sprites ---
        if not game_paused and not is_chest_opening and not level_complete:  # <-- add level_complete check
            update_layer_animation(dt)
            player.update_damage_state(dt)
            all_sprites.update()
            player.update_attack(slimes)
            slimes.update()

        # --- Draw zoomed, centered camera view ---
        offset_x, offset_y = draw_zoomed_centered_view(screen, player, slimes, debug_draw=debug_draw)

        # Store camera data into view_system
        view_system.offset = pygame.Vector2(offset_x, offset_y)
        view_system.zoom = ZOOM_FACTOR

        # Draw slime health bars
        draw_damage_effect(screen, player, offset_x, offset_y, ZOOM_FACTOR)
        for slime in slimes:
            slime.draw_health_bar(screen, camera_offset=view_system.offset, zoom=view_system.zoom)

        # --- Update and draw animated fog ---
        fog_system.update(dt)
        fog_system.draw(screen)

        # --- Update and draw view system ---
        view_system.update(dt, player.get_total_vision())
        view_system.draw(screen, player.rect.centerx, player.rect.centery, offset_x, offset_y, ZOOM_FACTOR)

        # --- Draw health ---
        draw_health(screen, player)

        # --- CHEST LOGIC - MOVED TO BEFORE DRAWING ---
        # Update chest animations and lucky draw FIRST
        chest.update_chest_lucky_draw(dt, screen, SCREEN_WIDTH, SCREEN_HEIGHT)

        # Apply chest reward when it's available (but don't close it automatically)
        if (chest.chest_reward_icon is not None and
                not chest.chest_draw_active and
                not chest.is_reward_applied()):  # Use the getter function
            # Apply the reward to the player (only once)
            player.apply_chest_reward(chest.chest_reward_index)
            chest.reward_applied = True  # Mark reward as applied

        # Reset chest opening flag ONLY when ALL chest UI is completely finished
        if (not chest.chest_draw_active and
                not chest.chest_ui_active and
                chest.chest_reward_icon is None):
            is_chest_opening = False
            game_paused = False

        # Get keyboard state once per frame
        keys = pygame.key.get_pressed()

        # --- Door interaction ---
        if keys[pygame.K_e] and not is_chest_opening and not level_complete:
            for door in door_rects[:]:  # loop over a copy since we may remove doors
                if player.rect.colliderect(door.inflate(10, 10)):
                    unlock_connected_doors(door)

        # --- Chest interaction ---
        if keys[
            pygame.K_e] and not game_paused and not is_chest_opening and not level_complete:  # Added level_complete check
            for ch in chest_rects:
                if player.rect.colliderect(ch.inflate(-6, -6)):
                    key = (ch.x // tmx_data.tilewidth, ch.y // tmx_data.tileheight)
                    info = layer_animations["Chest"].get(key)
                    if info and not info.get("opening", False) and not info.get("opened", False):
                        info["opening"] = True
                        info["open_timer"] = 0
                        chest.open_chest_ui()  # Show UI
                        open_chest(ch, layer_animations, chest_rects, tmx_data)
                        game_paused = True
                        is_chest_opening = True

        # --- NOW DRAW CHEST UI ---
        chest.draw_chest_ui(screen, SCREEN_WIDTH, SCREEN_HEIGHT)
        chest.draw_final_reward(screen, SCREEN_WIDTH, SCREEN_HEIGHT)

        # --- Draw interaction hints ---
        if not level_complete:  # Only show hints if level not complete
            draw_interaction_hints(screen, player, offset_x, offset_y, ZOOM_FACTOR)

        # --- Draw final frame ---
        pygame.display.flip()


if __name__ == "__main__":
    main()