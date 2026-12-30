import os
import csv
import random
import pygame
from pygame import mixer
import button
import math
import subprocess
import sys

# -------------------- INIT --------------------
try:
    mixer.init()
    SOUND_OK = True
except Exception as e:
    SOUND_OK = False
    print(f"Warning: the game runs without sound: {e}")
pygame.init()

SCREEN_WIDTH = 800
SCREEN_HEIGHT = int(SCREEN_WIDTH * 0.8)

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption('Wizzerd')

# set framerate
clock = pygame.time.Clock()
FPS = 60

# Debug mode turns on test shortcuts. Off unless FUNGAL_DEBUG is set to 1.
DEBUG = os.environ.get('FUNGAL_DEBUG') == '1'

# define game variables
GRAVITY = 0.65  # Reduced for smoother, less floaty jumps
SCROLL_THRESH = 200
ROWS = 17
COLS = 150
TILE_SIZE = SCREEN_HEIGHT // ROWS
TILE_TYPES = 21
MAX_LEVELS = 1
screen_scroll = 0
bg_scroll = 0
level = 1
start_game = False
start_intro = False

# Health box collection tracking
total_health_boxes = 0
collected_health_boxes = 0

# -------------------- PLAYER INPUT STATE --------------------
moving_left = False
moving_right = False
run_held = False
melee_pressed = False
light_pressed = False
jump_pressed = False


# -------------------- AUDIO --------------------
def load_sound(path, volume=0.05):
    if not SOUND_OK:
        class SilentSound:
            def play(self): pass

            def set_volume(self, v): pass

        return SilentSound()
    try:
        s = pygame.mixer.Sound(path)
        s.set_volume(volume)
        return s
    except Exception as e:
        print(f"Warning: could not load sound '{path}': {e}")

        class SilentSound:
            def play(self): pass

            def set_volume(self, v): pass

        return SilentSound()


jump_fx = load_sound(os.path.join('audio', 'jump.wav'), 0.3)
sword_fx = load_sound(os.path.join('audio', 'sword.wav'), 0.4)
mushroom_death_fx = load_sound(os.path.join('audio', 'Mushroom-Death.wav'), 0.5)
gameover_fx = load_sound(os.path.join('audio', 'gameover.wav'), 0.6)
mushroom_damage_fx = load_sound(os.path.join('audio', 'Mushroom-damage.wav'), 0.5)
magic_blast_fx = load_sound(os.path.join('audio', 'Magic_blast.wav'), 0.5)
start_fx = load_sound(os.path.join('audio', 'start.wav'), 0.6)
healing_fx = load_sound(os.path.join('audio', 'Healing.wav'), 0.5)

# -------------------- IMAGES --------------------
start_img = pygame.image.load('img/start_btn.png').convert_alpha()
exit_img = pygame.image.load('img/exit_btn.png').convert_alpha()
restart_img = pygame.image.load('img/restart_btn.png').convert_alpha()
pine1_img = pygame.image.load('img/background/pine1.png').convert_alpha()
pine2_img = pygame.image.load('img/background/pine2.png').convert_alpha()
mountain_img = pygame.image.load('img/background/mountain.png').convert_alpha()
sky_img = pygame.image.load('img/background/sky_cloud.png').convert_alpha()

# tiles - load all except 15 and 16 (spawn markers only)
img_list = []
for x in range(TILE_TYPES):
    if x == 15 or x == 16:
        # tiles 15 (player spawn) and 16 (enemy spawn) are markers only, not actual tiles
        img_list.append(None)
    else:
        try:
            img = pygame.image.load(f'img/tile/{x}.png')
            img = pygame.transform.scale(img, (TILE_SIZE, TILE_SIZE))
            img_list.append(img)
        except:
            # If image doesn't exist, append None
            img_list.append(None)

# Load icons with error handling
try:
    bullet_img = pygame.image.load('img/icons/bullet.png').convert_alpha()
except:
    bullet_img = pygame.Surface((10, 5), pygame.SRCALPHA)

try:
    health_box_img = pygame.image.load('img/icons/health_box.png').convert_alpha()
    # Scale to tile size for visibility
    health_box_img = pygame.transform.scale(health_box_img, (TILE_SIZE, TILE_SIZE))
    item_boxes = {'Health': health_box_img}
except:
    item_boxes = {}

# -------------------- COLORS & FONT --------------------
BG = (144, 201, 120)
RED = (255, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
BLACK = (0, 0, 0)
PINK = (235, 65, 54)
YELLOW = (255, 215, 0)

font = pygame.font.SysFont('Futura', 30)


def draw_text(text, font_obj, text_col, x, y):
    img = font_obj.render(text, True, text_col)
    screen.blit(img, (x, y))


def draw_bg():
    screen.fill(BG)
    width = sky_img.get_width()
    for i in range(5):
        screen.blit(sky_img, ((i * width) - bg_scroll * 0.5, 0))
        screen.blit(mountain_img, ((i * width) - bg_scroll * 0.6, SCREEN_HEIGHT - mountain_img.get_height() - 300))
        screen.blit(pine1_img, ((i * width) - bg_scroll * 0.7, SCREEN_HEIGHT - pine1_img.get_height() - 150))
        screen.blit(pine2_img, ((i * width) - bg_scroll * 0.8, SCREEN_HEIGHT - pine2_img.get_height()))


def reset_level():
    global collected_health_boxes, moving_left, moving_right, run_held, melee_pressed, light_pressed, jump_pressed

    # Clear all sprite groups
    enemy_group.empty()
    bullet_group.empty()
    explosion_group.empty()
    item_box_group.empty()
    decoration_group.empty()
    water_group.empty()
    exit_group.empty()

    # Reset health box collection counter
    collected_health_boxes = 0

    # RESET ALL INPUT STATES - MORE COMPREHENSIVE
    moving_left = False
    moving_right = False
    run_held = False
    melee_pressed = False
    light_pressed = False
    jump_pressed = False

    # Clear the event queue to remove any pending key events
    pygame.event.clear()

    # Reset level data
    data = []
    for _ in range(ROWS):
        r = [-1] * COLS
        data.append(r)
    return data


# -------------------- HELPERS --------------------
def autodetect_frames(sheet: pygame.Surface) -> int:
    w, h = sheet.get_width(), sheet.get_height()
    if h == 0:
        return 1
    cols = max(1, min(40, int(round(w / h))))
    return cols


def slice_sheet_row(sheet: pygame.Surface, scale: float) -> list:
    sw, sh = sheet.get_width(), sheet.get_height()
    cols = autodetect_frames(sheet)
    fw = max(1, sw // cols)

    frames = []
    used_cols = cols
    remainder = sw - fw * cols
    if remainder > 0 and remainder < max(2, int(0.05 * fw)):
        used_cols = max(1, cols - 1)

    for i in range(used_cols):
        rect = pygame.Rect(i * fw, 0, min(fw, sw - i * fw), sh)
        if rect.width <= 0:
            break
        frame = sheet.subsurface(rect)
        frame = pygame.transform.scale(frame, (int(rect.width * scale), int(sh * scale)))
        frames.append(frame)
    return frames if frames else [sheet]


def slice_sheet_row_exact(sheet: pygame.Surface, cols: int, scale: float) -> list:
    sw, sh = sheet.get_width(), sheet.get_height()
    cols = max(1, cols)
    fw = sw // cols
    frames = []
    for i in range(cols):
        rect = pygame.Rect(i * fw, 0, fw if i < cols - 1 else sw - fw * (cols - 1), sh)
        frame = sheet.subsurface(rect)
        frame = pygame.transform.scale(frame, (int(rect.width * scale), int(sh * scale)))
        frames.append(frame)
    return frames


def crop_alpha(surf: pygame.Surface) -> pygame.Surface:
    mask = pygame.mask.from_surface(surf)
    rects = mask.get_bounding_rects()
    if not rects:
        return surf.copy()
    rect = rects[0]
    out = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    out.blit(surf, (0, 0), rect)
    return out


def normalize_frames_to_uniform_size(frames: list, anchor='bottom-center') -> list:
    if not frames:
        return frames
    max_w = max(f.get_width() for f in frames)
    max_h = max(f.get_height() for f in frames)
    out = []
    for f in frames:
        canvas = pygame.Surface((max_w, max_h), pygame.SRCALPHA)
        if anchor == 'center':
            dx = (max_w - f.get_width()) // 2
            dy = (max_h - f.get_height()) // 2
        elif anchor == 'bottom-center':
            dx = (max_w - f.get_width()) // 2
            dy = max_h - f.get_height()
        else:
            dx, dy = 0, 0
        canvas.blit(f, (dx, dy))
        out.append(canvas)
    return out


def slice_sheet_row_exact_raw(sheet: pygame.Surface, cols: int) -> list:
    sw, sh = sheet.get_width(), sheet.get_height()
    cols = max(1, cols)
    fw = sw // cols
    frames = []
    for i in range(cols):
        rect = pygame.Rect(i * fw, 0, fw if i < cols - 1 else sw - fw * (cols - 1), sh)
        frame = sheet.subsurface(rect)
        frames.append(crop_alpha(frame))
    return frames


def scale_frames(frames: list, scale: float) -> list:
    out = []
    for f in frames:
        w, h = f.get_width(), f.get_height()
        out.append(pygame.transform.smoothscale(f, (max(1, int(w * scale)), max(1, int(h * scale)))))
    return out


def load_sheet_auto(folder: str, filename: str, scale: float) -> list:
    base_abs = os.path.join('img', 'player', folder, filename)
    base_alt = os.path.join('img', 'player', folder + '.png')
    path = base_abs if os.path.isfile(base_abs) else base_alt
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Missing player sheet: {base_abs} or {base_alt}")
    sheet = pygame.image.load(path).convert_alpha()
    return slice_sheet_row(sheet, scale)


def rect_hits_any(rect, obstacles) -> bool:
    # Use even smaller probe for tighter collision
    probe = rect.inflate(-6, 0)  # Changed from -4 to -6
    # Use the global world object
    global world
    for t in world.obstacle_list:
        if t[1].colliderect(probe.x, probe.y, probe.width, probe.height):
            return True
    return False


# -------------------- SOLDIER --------------------
# Enemy frames by (folder, scale), loaded once and shared by all enemies.
# Do not draw on these images. Copy them first.
enemy_frames = {}


class Soldier(pygame.sprite.Sprite):
    # Action indices
    ACT_IDLE = 0
    ACT_RUN = 1
    ACT_JUMP = 2
    ACT_DEATH = 3
    ACT_MELEE = 4  # Player melee / Enemy hurt
    ACT_LIGHT = 5  # Player light attack / Enemy dizzy
    ACT_ENEMY_ATTACK = 6  # Enemy normal attack animation
    ACT_ENEMY_STUN_ATTACK = 7  # Enemy special stun attack (releases spores)

    # Aliases for enemy-specific animations
    ACT_HURT = 4  # Enemy hurt animation (shares slot with player melee)
    ACT_DIZZY = 5  # Enemy dizzy/stun animation (shares slot with player light)

    def get_hurtbox(self) -> pygame.Rect:
        hb = self.rect.copy()
        if self.char_type == 'enemy':
            hb.y -= 8
            hb.height += 16
        else:
            hb.y -= 2
            hb.height += 4
        return hb

    def __init__(self, char_type, x, y, scale, speed):
        super().__init__()
        self.alive = True
        self.char_type = char_type
        self.base_speed = speed
        self.run_speed = 8
        self.current_speed = speed
        self.shoot_cooldown = 0
        self.health = 50
        self.max_health = self.health

        if self.char_type == 'player':
            self.health = 130
            self.max_health = 130
        else:
            self.health = 60
            self.max_health = 60

        self.direction = 1
        self.vel_y = 0
        self.jump = False
        self.in_air = True
        self.flip = False
        self.animation_list = []
        self.frame_index = 0
        self.action = Soldier.ACT_IDLE
        self.update_time = pygame.time.get_ticks()

        self.move_counter = 0
        self.vision = pygame.Rect(0, 0, 350, 60)  # Very wide and tall vision for aggressive detection
        self.idling = False
        self.idling_counter = 0

        self.melee_cooldown = 0
        self.light_cooldown = 0
        self.light_charge = 100
        self.jump_request_time = None
        self.attacking = False
        self.attack_cooldown = 0

        # Enemy attack hit detection timing
        self.attack_hit_frame = 0
        self.attack_has_hit = False
        self.attack_reach = 0
        self.attack_hit_h = 0

        # NEW: Unstuck mechanism
        self.last_pos = (0, 0)
        self.stuck_counter = 0

        # Contact damage cooldown (for player taking damage from touching enemies)
        self.contact_damage_cooldown = 0

        # Enemy-specific: prevent getting stuck at edges
        self.at_edge_timer = 0
        self.last_x_pos = x

        # Enemy patrol zone - from wizzardMovement.py for better AI
        self.spawn_x = x  # Store initial spawn position
        self.patrol_range = 150  # How far to patrol from spawn (150 pixels each side)
        self.patrol_speed = 0.96  # Speed when patrolling (20% faster: 0.8 * 1.2 = 0.96)
        self.patrol_direction = 1  # 1 = right, -1 = left

        # Enemy TERRITORY ZONE - only detects player when they enter this zone!
        # Use distance-based detection (relative to skeleton, not fixed coordinates)
        self.territory_range = TILE_SIZE * 10  # Detect player within 10 tiles (320 pixels)

        # Enemy chase/attack ranges - from wizzardMovement.py
        self.chase_range = 250  # Start chasing when player within 250 pixels
        self.attack_range = 80  # Attack when player within 80 pixels
        self.attack_cooldown_ms = 1500  # 1.5 second cooldown between attacks
        self.last_attack_ms = 0  # Track last attack time

        # Enemy hurt reaction system (from wizzardMovement.py)
        self.hurt_timer = 0  # Timer for hurt animation
        self.is_hurt = False  # Flag to show hurt animation
        self.hurt_lock_until = 0  # Lock movement during hurt animation
        self.invuln_until = 0  # Invulnerability period after being hit

        # Damage flash effect (red tint like mushroom enemy)
        self.damage_flash_start = 0  # When damage flash started
        self.damage_flash_duration = 0  # How long to flash

        # Player stun system (when hit by mushroom stun attack)
        self.is_stunned = False  # Flag for player being stunned
        self.stun_timer = 0  # Timer for stun duration

        # ... rest of __init__ stays the same ...

        # -------- LOAD ANIMATIONS --------
        if self.char_type == 'player':
            self.animation_list.append(load_sheet_auto('Idle', 'Idle.png', scale))
            self.animation_list.append(load_sheet_auto('Run', 'Run.png', scale))
            self.animation_list.append(load_sheet_auto('Jump', 'Jump.png', scale))
            self.animation_list.append(load_sheet_auto('Death', 'Death.png', scale))
            self.animation_list.append(load_sheet_auto('Attack_1', 'Attack_1.png', scale))
            self.animation_list.append(load_sheet_auto('Attack_with_light_ball', 'Attack_with_light_ball.png', scale))
            self.animation_list.append([])  # Empty slot for enemy attack
        else:
            # ENEMY: Skeleton - Load individual PNG frames from folders
            enemy_base = os.path.join('img', 'enemy', 'Transparent PNG')

            def load_skeleton_animation(folder_name, prefix, scl=scale):
                """Load individual PNG frames from a skeleton animation folder"""
                if (folder_name, scl) in enemy_frames:
                    return enemy_frames[(folder_name, scl)]

                folder_path = os.path.join(enemy_base, folder_name)
                if not os.path.isdir(folder_path):
                    return None

                # Get all PNG files in the folder
                files = sorted([f for f in os.listdir(folder_path) if f.endswith('.png')])
                if not files:
                    return None

                # Load all frames
                frames = []
                for file_name in files:
                    img_path = os.path.join(folder_path, file_name)
                    try:
                        img = pygame.image.load(img_path).convert_alpha()
                        frames.append(img)
                    except Exception as e:
                        print(f"Error loading {img_path}: {e}")
                        continue

                if not frames:
                    return None

                # Process frames: crop alpha and normalize size
                raw_frames = [crop_alpha(f) for f in frames]
                uniform = normalize_frames_to_uniform_size(raw_frames, anchor='bottom-center')
                enemy_frames[(folder_name, scl)] = scale_frames(uniform, scl)
                return enemy_frames[(folder_name, scl)]

            # Load skeleton animations
            enemy_idle = load_skeleton_animation('00_idle', 'skeleton-_00_idle')  # 16 frames
            enemy_run = enemy_idle  # Skeleton doesn't have run - use idle
            enemy_jump = enemy_idle  # Use idle for jump too
            enemy_death = load_skeleton_animation('03_defeat', 'skeleton-_03_defeat')  # 21 frames
            enemy_attack = load_skeleton_animation('01_attack', 'skeleton-_01_attack')  # 16 frames
            enemy_hurt = load_skeleton_animation('02_gethit', 'skeleton-_02_gethit')  # 11 frames

            if all(seq is not None for seq in [enemy_idle, enemy_death, enemy_attack, enemy_hurt]):
                self.animation_list.append(enemy_idle)  # 0 idle
                self.animation_list.append(enemy_run)  # 1 run (using idle)
                self.animation_list.append(enemy_jump)  # 2 jump (using idle)
                self.animation_list.append(enemy_death)  # 3 death
                self.animation_list.append(enemy_hurt)  # 4 hurt
                self.animation_list.append(enemy_idle)  # 5 dizzy (using idle - skeleton doesn't have dizzy)
                self.animation_list.append(enemy_attack)  # 6 enemy attack
                self.animation_list.append(enemy_attack)  # 7 enemy stun attack (using normal attack)
            else:
                # Fallback to old system
                for animation in ['Idle', 'Run', 'Jump', 'Death']:
                    temp_list = []
                    folder = f'img/{self.char_type}/{animation}'
                    if os.path.isdir(folder):
                        files = sorted(
                            [f for f in os.listdir(folder) if f.lower().endswith('.png')],
                            key=lambda n: int(os.path.splitext(n)[0]) if os.path.splitext(n)[0].isdigit() else n
                        )
                        for fname in files:
                            img_path = os.path.join(folder, fname)
                            img = pygame.image.load(img_path).convert_alpha()
                            temp_list.append(img)
                    if not temp_list:
                        temp_list.append(pygame.Surface((1, 1), pygame.SRCALPHA))
                    temp_list = [crop_alpha(f) for f in temp_list]
                    temp_list = normalize_frames_to_uniform_size(temp_list, anchor='bottom-center')
                    temp_list = scale_frames(temp_list, scale)
                    self.animation_list.append(temp_list)
                self.animation_list.append([])  # player melee
                self.animation_list.append([])  # player light
                self.animation_list.append(self.animation_list[0])  # enemy attack = idle fallback

        self.image = self.animation_list[self.action][self.frame_index]
        self.image_w = self.image.get_width()
        self.image_h = self.image.get_height()

        hit_w = int(self.image_w * 0.34)
        hit_h = int(self.image_h * 0.72)
        # ---- Hitbox separate from the image ----
        # Make player hitbox much narrower AND shorter to fit through tight spaces
        if self.char_type == 'player':
            hit_w = int(self.image_w * 0.16)  # Even narrower to prevent glitching
            hit_h = int(self.image_h * 0.48)  # Shorter to prevent ceiling collisions
        else:
            hit_w = int(self.image_w * 0.28)  # Enemy hitbox slightly bigger than player
            hit_h = int(self.image_h * 0.58)  # Taller than player

        self.rect = pygame.Rect(0, 0, hit_w, hit_h)
        self.rect.midbottom = (x, y)
        self.rect = pygame.Rect(0, 0, hit_w, hit_h)
        self.rect.midbottom = (x, y)
        self.last_safe_pos = self.rect.midbottom
        self.water_respawn_cooldown = 0

        self.width = self.rect.width
        self.height = self.rect.height

    # --------------- ACTIONS ---------------
    def queue_jump(self):
        if not self.in_air:
            self.vel_y = -12  # Increased 10% from -11 for more responsive jump
            self.in_air = True
            self.jump_request_time = None

    def melee(self):
        if self.melee_cooldown <= 0:
            self.update_action(Soldier.ACT_MELEE)
            self.attacking = True
            try:
                sword_fx.play()
            except Exception:
                pass
            dur = max(6, len(self.animation_list[Soldier.ACT_MELEE])) * 70
            self.melee_cooldown = dur
            self.attack_unlock_time = pygame.time.get_ticks() + dur
            reach = int(self.rect.width * 1.15)
            hit_h = int(self.rect.height * 0.60)
            hit_y = self.rect.bottom - hit_h
            if self.direction == 1:
                atk_rect = pygame.Rect(self.rect.right, hit_y, reach, hit_h)
            else:
                atk_rect = pygame.Rect(self.rect.left - reach, hit_y, reach, hit_h)

            for enemy in enemy_group:
                if enemy.alive and atk_rect.colliderect(enemy.get_hurtbox()):
                    # Use proper damage system from wizzardMovement.py
                    enemy.damage(45)  # Sword deals 45 damage

    def enemy_melee_attack(self):
        """Skeleton's melee attack - simple slash attack with delayed hit detection"""
        if self.attack_cooldown <= 0 and self.char_type == 'enemy':
            # STEP 1: Check player position and determine direction
            # NOTE: Skeleton sprite faces LEFT by default (sword points left in sprites!)
            if player.rect.centerx > self.rect.centerx:
                # Player is to the RIGHT - FLIP sprite to face right
                self.direction = 1
                self.flip = True  # FLIP = face RIGHT (sprite defaults to LEFT)
                self.facing_right = True
                # Debug disabled for performance
                # print(f"[>>] ATTACK START: Player RIGHT | direction={self.direction}, flip={self.flip}")
            else:
                # Player is to the LEFT - NO FLIP to keep facing left
                self.direction = -1
                self.flip = False  # NO FLIP = face LEFT (sprite's default)
                self.facing_right = False
                # Debug disabled for performance
                # print(f"[<<] ATTACK START: Player LEFT | direction={self.direction}, flip={self.flip}")

            # STEP 2: Start attack animation with correct facing
            self.update_action(Soldier.ACT_ENEMY_ATTACK)
            self.attacking = True
            # Match cooldown with animation speed: 16 frames * 45ms = 720ms
            attack_frames = len(self.animation_list[Soldier.ACT_ENEMY_ATTACK])
            dur = attack_frames * 45  # 45ms per frame for very fast, aggressive attack
            self.attack_cooldown = dur
            self.attack_unlock_time = pygame.time.get_ticks() + dur

            # Store attack info for hit detection during animation
            self.attack_hit_frame = 5  # Hit on frame 5 (spear fully extended)
            self.attack_has_hit = False  # Track if this attack has already hit

            # Store attack parameters for delayed hit (spear has longer reach than sword)
            # Scale attack reach proportionally to skeleton size - VERY AGGRESSIVE
            self.attack_reach = max(70, int(self.rect.width * 6.0))  # Spear reaches 6x skeleton width!
            self.attack_hit_h = max(30, int(self.rect.height * 0.80))  # Spear hit height proportional to body

    def shoot_light(self):
        if self.light_charge >= 100 and self.light_cooldown <= 0:
            self.update_action(Soldier.ACT_LIGHT)
            self.attacking = True
            try:
                magic_blast_fx.play()
            except Exception:
                pass
            dur = max(5, len(self.animation_list[Soldier.ACT_LIGHT])) * 70
            self.light_cooldown = dur
            self.attack_unlock_time = pygame.time.get_ticks() + dur
            self.light_charge = 0
            # Shoot from lower position to hit ground enemies better
            y_pos = self.rect.centery + 10
            proj = LightBall(self.rect.centerx + (0.6 * self.rect.width * self.direction), y_pos, self.direction)
            bullet_group.add(proj)

    def shoot(self):
        if self.shoot_cooldown == 0:
            self.shoot_cooldown = 20
            y_pos = self.rect.centery - 6
            bullet = Bullet(
                self.rect.centerx + (0.75 * self.rect.width * self.direction),
                y_pos,
                self.direction,
            )
            bullet_group.add(bullet)

    def damage(self, amount: int):
        """
        Apply damage to skeleton enemy (from wizzardMovement.py)
        Returns True if damage was applied, False if invulnerable
        """
        if self.char_type != 'enemy':
            return False

        now = pygame.time.get_ticks()

        # Check invulnerability period or already dead
        if now < self.invuln_until or not self.alive or self.health <= 0:
            return False

        # Apply damage
        self.health -= amount

        if self.health <= 0:
            # Skeleton dies
            self.health = 0
            self.update_action(Soldier.ACT_DEATH)
            return True
        else:
            # Skeleton takes damage but survives - play hurt animation EVERY TIME
            self.is_hurt = True
            self.frame_index = 0  # Reset to first frame of hurt animation
            self.update_action(Soldier.ACT_HURT)
            # Lock movement and attacks during FULL hurt animation (11 frames * 55ms = 605ms)
            self.hurt_lock_until = now + 605
            # Short invulnerability to prevent double-hits (just 100ms buffer)
            self.invuln_until = now + 650
            # Damage flash effect - red tint that fades over time (like mushroom enemy)
            self.damage_flash_start = now
            self.damage_flash_duration = 605  # Flash for entire hurt animation
            # Debug disabled for performance
            # print(f"[HURT!] Skeleton took {amount} damage! HP: {self.health}/150 | Playing hurt animation (11 frames)")
            return True

    def trigger_hurt(self):
        """Trigger hurt animation for enemy when taking damage (plays once: 11 frames)"""
        if self.char_type == 'enemy' and self.alive:
            self.is_hurt = True
            # Animation plays once (00→10) then returns to idle automatically
            self.hurt_timer = 0  # Not needed, animation controls duration

    def trigger_stun(self, duration_ms):
        """Trigger stun effect on player (from mushroom stun attack)"""
        if self.char_type == 'player' and self.alive:
            self.is_stunned = True
            self.stun_timer = duration_ms  # Stun duration in milliseconds

    # ---------------- AI ----------------
    def _edge_ahead(self, look_ahead_px=14):
        ahead_rect = self.rect.copy()
        ahead_rect.x += self.direction * look_ahead_px
        ahead_rect.y += 6
        probe = pygame.Rect(ahead_rect.centerx, ahead_rect.bottom, 1, 1)

        # Check if there's water ahead
        for water in water_group:
            if water.rect.colliderect(ahead_rect):
                return True  # Treat water as an edge to avoid

        # Check if there's ground ahead
        for t in world.obstacle_list:
            if t[1].colliderect(probe):
                return False
        return True

    def _can_reach_player_safely(self):
        """Check if enemy can reach player without falling or hitting water"""
        if not player or not player.alive:
            return False

        # If player is very far, don't bother checking detailed path
        distance = abs(player.rect.centerx - self.rect.centerx)
        if distance > TILE_SIZE * 5:
            return False

        # Check if moving toward player would lead to danger
        direction_to_player = 1 if player.rect.centerx > self.rect.centerx else -1

        # Temporarily set direction to player
        old_direction = self.direction
        self.direction = direction_to_player

        # Check if path is safe
        is_safe = not self._edge_ahead()

        # Restore direction
        self.direction = old_direction

        return is_safe

    def ai(self, player):
        if self.char_type != 'enemy' or not player.alive:
            return

    def ai(self):
        """Improved AI from wizzardMovement.py: patrol, chase, attack"""
        # Dead enemies: Just scroll with camera, no AI
        if self.char_type == 'enemy' and (self.health <= 0 or not self.alive):
            # Dead enemies MUST scroll with camera to stay fixed in world space
            self.rect.x += screen_scroll
            return

        if self.char_type != 'enemy' or not player.alive:
            return

        now = pygame.time.get_ticks()

        # Show hurt animation if enemy is hurt - locks AI during hurt (from wizzardMovement.py)
        if self.is_hurt or now < self.hurt_lock_until:
            self.update_action(Soldier.ACT_HURT)
            # Scroll with camera while hurt
            self.rect.x += screen_scroll
            return

        # Check if currently in attack animation - locks AI during attack
        if self.attacking or self.attack_cooldown > 0:
            # IMPORTANT: Keep facing player during attack animation
            # NOTE: Skeleton sprite faces LEFT by default (sword points left in sprites!)
            if player.alive:
                old_flip = self.flip
                if player.rect.centerx > self.rect.centerx:
                    # Player is to the RIGHT - FLIP sprite to face right
                    self.direction = 1
                    self.flip = True  # FLIP = face RIGHT (sprite defaults to LEFT)
                    self.facing_right = True
                else:
                    # Player is to the LEFT - NO FLIP to keep facing left
                    self.direction = -1
                    self.flip = False  # NO FLIP = face LEFT (sprite's default)
                    self.facing_right = False

                # Debug: show when direction changes during attack (DISABLED for performance)
                # if old_flip != self.flip:
                #     print(f"[!!] DIRECTION CHANGE: flip={self.flip} | Player@{player.rect.centerx}, Skeleton@{self.rect.centerx}")

            # Scroll with camera during attack
            self.rect.x += screen_scroll
            return

        # Calculate distance to player
        dx = player.rect.centerx - self.rect.centerx
        distance = abs(dx)

        # CHECK IF PLAYER IS IN TERRITORY ZONE - distance-based check!
        # Player must be within territory_range (10 tiles = 320 pixels) from skeleton
        player_in_territory = (distance <= self.territory_range)

        # Debug: Track when player enters/exits territory
        if not hasattr(self, '_was_in_territory'):
            self._was_in_territory = False

        if player_in_territory and not self._was_in_territory:
            # Player just entered territory! (debug disabled for performance)
            # player_direction = ">>RIGHT" if dx > 0 else "<<LEFT"
            # print(f"[TERRITORY ENTERED!] Player {player_direction} | Distance={distance:.0f}")
            self._was_in_territory = True
        elif not player_in_territory and self._was_in_territory:
            # Player left territory (debug disabled for performance)
            # print(f"[TERRITORY EXITED] Returning to patrol")
            self._was_in_territory = False

        # If player is NOT in territory, just patrol and ignore them
        if not player_in_territory:
            # Player outside territory - patrol only (ignore player)
            # Calculate distance from spawn point
            distance_from_spawn = abs(self.rect.centerx - self.spawn_x)

            # Check if hit patrol boundaries or edge - turn around
            if distance_from_spawn >= self.patrol_range:
                # Hit patrol boundary - turn around
                if self.rect.centerx > self.spawn_x:
                    # Too far right - turn left
                    self.patrol_direction = -1
                else:
                    # Too far left - turn right
                    self.patrol_direction = 1
            elif self._edge_ahead(look_ahead_px=20):
                # Edge detected ahead - turn around to avoid falling!
                self.patrol_direction *= -1

            # Set direction and movement flags based on patrol direction
            # NOTE: Skeleton sprite faces LEFT by default (sword points left in sprites!)
            old_flip = self.flip
            if self.patrol_direction == 1:
                # Moving right - FLIP sprite to face right
                self.facing_right = True
                self.flip = True  # FLIP = face RIGHT (sprite defaults to LEFT)
                self.direction = 1
                ai_moving_right = True
                ai_moving_left = False
                # Debug disabled for performance
                # if old_flip != self.flip:
                #     print(f"[PATROL >>RIGHT] flip={self.flip} | Skeleton@{self.rect.centerx}")
            else:
                # Moving left - NO FLIP to keep facing left
                self.facing_right = False
                self.flip = False  # NO FLIP = face LEFT (sprite's default)
                self.direction = -1
                ai_moving_left = True
                ai_moving_right = False
                # Debug disabled for performance
                # if old_flip != self.flip:
                #     print(f"[PATROL <<LEFT] flip={self.flip} | Skeleton@{self.rect.centerx}")

            # Move using physics system (respects gravity and platforms!)
            self.move(ai_moving_left, ai_moving_right, run_flag=False)

            # Use idle animation while patrolling
            self.update_action(Soldier.ACT_IDLE)

            # Scroll with camera during patrol
            self.rect.x += screen_scroll
            # Also update spawn_x to keep patrol centered correctly
            self.spawn_x += screen_scroll
            return  # Exit AI - don't check combat ranges

        # ---- PLAYER IN TERRITORY - THREE-TIER COMBAT BEHAVIOR ----

        # TIER 1: ATTACK RANGE - Attack if player is very close and cooldown ready
        # Check both horizontal and vertical distance to prevent attacking player jumping overhead
        dy = abs(player.rect.centery - self.rect.centery)
        player_at_similar_level = dy < 50  # Player must be within 50 pixels vertically

        if distance < self.attack_range and player_at_similar_level and now - self.last_attack_ms > self.attack_cooldown_ms:
            # Face player (flip logic is handled inside enemy_melee_attack)
            self.enemy_melee_attack()
            self.last_attack_ms = now

        # TIER 2: CHASE RANGE - Move toward player if within range
        elif distance < self.chase_range:
            # Face player BEFORE moving
            # NOTE: Skeleton sprite faces LEFT by default (sword points left in sprites!)
            old_flip = self.flip
            if dx > 0:
                # Player is to the RIGHT - FLIP sprite to face right
                self.facing_right = True
                self.flip = True  # FLIP = face RIGHT (sprite defaults to LEFT)
                self.direction = 1
                ai_moving_right = True
                ai_moving_left = False
                # Debug disabled for performance (prints every frame)
                # print(f"[CHASE >>RIGHT] flip={self.flip}, dir={self.direction} | Player@{player.rect.centerx}, Skeleton@{self.rect.centerx}")
            else:
                # Player is to the LEFT - NO FLIP to keep facing left
                self.facing_right = False
                self.flip = False  # NO FLIP = face LEFT (sprite's default)
                self.direction = -1
                ai_moving_left = True
                ai_moving_right = False
                # Debug disabled for performance (prints every frame)
                # print(f"[CHASE <<LEFT] flip={self.flip}, dir={self.direction} | Player@{player.rect.centerx}, Skeleton@{self.rect.centerx}")

            # Check if there's an edge ahead - don't chase off cliffs!
            if not self._edge_ahead(look_ahead_px=20):
                # Safe to move - chase player using physics system (walk, don't run)
                self.move(ai_moving_left, ai_moving_right, run_flag=False)
            else:
                # Edge ahead - stop at edge, don't fall!
                pass

            # Use idle animation while chasing (skeleton doesn't have separate walk)
            self.update_action(Soldier.ACT_IDLE)

        # TIER 3: PATROL - Move back and forth in patrol zone
        else:
            # Calculate distance from spawn point (same as patrol logic above)
            distance_from_spawn = abs(self.rect.centerx - self.spawn_x)

            # Check if hit patrol boundaries or edge - turn around
            if distance_from_spawn >= self.patrol_range:
                # Hit patrol boundary - turn around
                if self.rect.centerx > self.spawn_x:
                    # Too far right - turn left
                    self.patrol_direction = -1
                else:
                    # Too far left - turn right
                    self.patrol_direction = 1
            elif self._edge_ahead(look_ahead_px=20):
                # Edge detected ahead - turn around to avoid falling!
                self.patrol_direction *= -1

            # Set direction and movement flags based on patrol direction
            # NOTE: Skeleton sprite faces LEFT by default (sword points left in sprites!)
            old_flip = self.flip
            if self.patrol_direction == 1:
                # Moving right - FLIP sprite to face right
                self.facing_right = True
                self.flip = True  # FLIP = face RIGHT (sprite defaults to LEFT)
                self.direction = 1
                ai_moving_right = True
                ai_moving_left = False
                # Debug disabled for performance
                # if old_flip != self.flip:
                #     print(f"[PATROL-T3 >>RIGHT] flip={self.flip} | Skeleton@{self.rect.centerx}")
            else:
                # Moving left - NO FLIP to keep facing left
                self.facing_right = False
                self.flip = False  # NO FLIP = face LEFT (sprite's default)
                self.direction = -1
                ai_moving_left = True
                ai_moving_right = False
                # Debug disabled for performance
                # if old_flip != self.flip:
                #     print(f"[PATROL-T3 <<LEFT] flip={self.flip} | Skeleton@{self.rect.centerx}")

            # Move using physics system (respects gravity and platforms!)
            self.move(ai_moving_left, ai_moving_right, run_flag=False)

            # Use idle animation while patrolling
            self.update_action(Soldier.ACT_IDLE)

        # Scroll with camera (always, since we already returned early if dead)
        self.rect.x += screen_scroll
        # Also update spawn_x to keep patrol centered correctly
        self.spawn_x += screen_scroll

    # --------------- TICK UPDATE ---------------
    def update(self):
        # Update animation for all characters (including dead enemies)
        self.update_animation()
        self.check_alive()

        if self.char_type == 'player':
            self.light_charge = min(100, self.light_charge + 0.5)
        if self.melee_cooldown > 0:
            self.melee_cooldown -= clock.get_time()
        if self.light_cooldown > 0:
            self.light_cooldown -= clock.get_time()
        if self.attack_cooldown > 0:  # Enemy attack cooldown
            self.attack_cooldown -= clock.get_time()
        if self.contact_damage_cooldown > 0:  # Contact damage cooldown
            self.contact_damage_cooldown -= clock.get_time()
        if getattr(self, 'attack_unlock_time', 0) and pygame.time.get_ticks() >= self.attack_unlock_time:
            self.attacking = False

        # Enemy hurt timer countdown
        if self.char_type == 'enemy' and self.hurt_timer > 0:
            self.hurt_timer -= clock.get_time()
            if self.hurt_timer <= 0:
                self.is_hurt = False
                self.hurt_timer = 0

        # Player stun timer countdown
        if self.char_type == 'player' and self.stun_timer > 0:
            self.stun_timer -= clock.get_time()
            if self.stun_timer <= 0:
                self.is_stunned = False
                self.stun_timer = 0
        if self.water_respawn_cooldown > 0:
            self.water_respawn_cooldown -= clock.get_time()
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1

    def move(self, moving_left, moving_right, run_flag=False):
        global bg_scroll
        screen_scroll = 0
        dx = 0
        dy = 0

        # Dead enemies don't move at all - stay in place
        if not self.alive and self.char_type == 'enemy':
            return 0, False

        # Lock movement during attack or hurt state
        movement_locked = self.attacking or (self.char_type == 'enemy' and self.is_hurt)
        self.current_speed = self.run_speed if run_flag else self.base_speed

        if not movement_locked:
            if moving_left:
                dx = -self.current_speed
                self.flip = True
                self.direction = -1
            if moving_right:
                dx = self.current_speed
                self.flip = False
                self.direction = 1

        self.vel_y += GRAVITY
        if self.vel_y > 10:
            self.vel_y = 10
        dy += self.vel_y

        # Detect if stuck
        if self.char_type == 'player' and (moving_left or moving_right):
            current_pos = (self.rect.x, self.rect.y)
            if abs(current_pos[0] - self.last_pos[0]) < 1 and abs(current_pos[1] - self.last_pos[1]) < 1:
                self.stuck_counter += 1
            else:
                self.stuck_counter = 0
            self.last_pos = current_pos

            if self.stuck_counter > 15:
                if not self.in_air:
                    self.vel_y = -8
                    self.in_air = True
                self.stuck_counter = 0

        # X collisions with FIXED step-up (only when grounded!)
        if dx != 0:
            test_rect = self.rect.copy()
            test_rect.x += dx
            test_rect_slim = test_rect.inflate(-6, 0)

            if rect_hits_any(test_rect_slim, world.obstacle_list):
                stepped = False

                # CRITICAL FIX: Only allow step-up when player is ON THE GROUND
                # Check if player's feet are touching ground
                feet_check = self.rect.move(0, 2)
                on_ground = any(t[1].colliderect(feet_check.x, feet_check.y, feet_check.width, feet_check.height)
                                for t in world.obstacle_list)

                # Only try step-up if player is grounded AND velocity is not downward
                if on_ground and self.vel_y >= 0:
                    # Reduced step height to prevent jumping to high platforms
                    for step in range(1, 12):  # Reduced from 18 to 12
                        test_up = self.rect.copy()
                        test_up.y -= step
                        test_up.x += dx
                        test_up_slim = test_up.inflate(-6, 0)

                        # Also check that we're not stepping into a ceiling
                        head_check = test_up.move(0, -2)
                        hits_ceiling = any(
                            t[1].colliderect(head_check.x, head_check.y, head_check.width, head_check.height)
                            for t in world.obstacle_list)

                        if not rect_hits_any(test_up_slim, world.obstacle_list) and not hits_ceiling:
                            self.rect.y -= step
                            stepped = True
                            break

                if not stepped:
                    # Can't step up - try partial movement
                    for reduced_dx in range(int(abs(dx)) - 1, 0, -1):
                        test_slide = self.rect.copy()
                        test_slide.x += (reduced_dx if dx > 0 else -reduced_dx)
                        if not rect_hits_any(test_slide.inflate(-6, 0), world.obstacle_list):
                            dx = (reduced_dx if dx > 0 else -reduced_dx)
                            break
                    else:
                        dx = 0

        # Player-Enemy collision (horizontal) - prevent overlapping with separation
        if self.char_type == 'player' and dx != 0:
            test_rect = self.rect.copy()
            test_rect.x += dx
            for enemy in enemy_group:
                if enemy.alive and enemy.rect.colliderect(test_rect):
                    # Simple horizontal collision - push player away with small gap
                    if dx > 0:  # Moving right into enemy
                        dx = enemy.rect.left - self.rect.right - 3  # 3px gap
                    else:  # Moving left into enemy
                        dx = enemy.rect.right - self.rect.left + 3  # 3px gap

                    # Apply contact damage with cooldown
                    if self.contact_damage_cooldown <= 0:
                        self.health -= 8
                        self.contact_damage_cooldown = 1000  # 1 second cooldown
                    break

        # Y collisions
        if dy != 0:
            test_rect = self.rect.copy()
            test_rect.y += dy
            collided_tile = None
            for t in world.obstacle_list:
                if t[1].colliderect(test_rect.x, test_rect.y, test_rect.width, test_rect.height):
                    collided_tile = t[1]
                    break
            if collided_tile:
                if dy < 0:  # Hit ceiling
                    self.vel_y = 0
                    dy = collided_tile.bottom - self.rect.top
                else:  # Hit ground from above
                    self.vel_y = 0
                    # Don't set in_air here - let feet_probe check handle it
                    dy = collided_tile.top - self.rect.bottom

        # Player-Enemy collision (vertical) - bounce off enemies when landing on them
        if self.char_type == 'player' and dy > 0:  # Only check when falling down
            test_rect = self.rect.copy()
            test_rect.y += dy
            for enemy in enemy_group:
                if enemy.alive and enemy.rect.colliderect(test_rect):
                    # Bounce player up when landing on enemy (prevents standing on enemy)
                    dy = enemy.rect.top - self.rect.bottom
                    self.vel_y = -8  # Small bounce upward
                    self.in_air = True  # Keep player in air

                    # Apply contact damage with cooldown
                    if self.contact_damage_cooldown <= 0:
                        self.health -= 8
                        self.contact_damage_cooldown = 1000  # 1 second cooldown
                    break

        # Water hazard - instant death for player
        if self.water_respawn_cooldown <= 0 and pygame.sprite.spritecollide(self, water_group, False):
            if self.char_type == 'player':
                self.health = 0  # Instant death for player
            else:
                self.health -= 20  # Enemy just loses health
                self.rect.midbottom = self.last_safe_pos
                self.vel_y = 0
                self.in_air = False
                self.water_respawn_cooldown = 400
                self.stuck_counter = 0

        # Exit - only allow if all health boxes collected
        level_complete = False
        if pygame.sprite.spritecollide(self, exit_group, False):
            # Check if all health boxes have been collected
            if collected_health_boxes >= total_health_boxes:
                level_complete = True

        if self.rect.top > SCREEN_HEIGHT + 200:
            self.health = 0

        if self.char_type == 'player':
            if self.rect.left + dx < 0 or self.rect.right + dx > SCREEN_WIDTH:
                dx = 0

        self.rect.x += dx
        self.rect.y += dy

        # Check for ground beneath feet with a more reliable probe
        # Use a slightly taller probe (5 pixels) for better detection on stairs
        feet_probe = self.rect.copy()
        feet_probe.y += self.rect.height  # Start from bottom of player
        feet_probe.height = 5  # Check 5 pixels down (better for stairs)
        feet_probe.x += 2  # Small inset from left edge
        feet_probe.width -= 4  # Small inset from both sides

        self.in_air = not any(t[1].colliderect(feet_probe.x, feet_probe.y, feet_probe.width, feet_probe.height)
                              for t in world.obstacle_list)

        if not self.in_air and not pygame.sprite.spritecollide(self, water_group, False):
            self.last_safe_pos = self.rect.midbottom

        if self.char_type == 'player':
            if (self.rect.right > SCREEN_WIDTH - SCROLL_THRESH and bg_scroll < (
                    world.level_length * TILE_SIZE) - SCREEN_WIDTH) \
                    or (self.rect.left < SCROLL_THRESH and bg_scroll > abs(dx)):
                self.rect.x -= dx
                screen_scroll = -dx

            # Contact damage from enemies
            if self.contact_damage_cooldown <= 0:
                for enemy in enemy_group:
                    if enemy.alive and self.rect.colliderect(enemy.rect):
                        # Take damage from touching enemy
                        self.health -= 8
                        self.contact_damage_cooldown = 1000  # 1 second cooldown
                        try:
                            mushroom_damage_fx.play()
                        except Exception:
                            pass
                        break

        return screen_scroll, level_complete

    def update_animation(self):
        SPEEDS = {
            Soldier.ACT_IDLE: 140,
            Soldier.ACT_RUN: 90,
            Soldier.ACT_JUMP: 140,
            Soldier.ACT_DEATH: 140,
            Soldier.ACT_MELEE: 70,  # Player melee / Enemy hurt
            Soldier.ACT_LIGHT: 80,  # Player light / Enemy dizzy
            Soldier.ACT_ENEMY_ATTACK: 90,  # Enemy normal attack
            Soldier.ACT_ENEMY_STUN_ATTACK: 95,  # Enemy STUN attack (spore release)
            Soldier.ACT_HURT: 60,  # Enemy hurt (fast reaction)
            Soldier.ACT_DIZZY: 100,  # Enemy dizzy/stunned
        }

        # Make enemy animations smoother - Skeleton specific
        if self.char_type == 'enemy':
            if self.action == Soldier.ACT_IDLE:
                cooldown = 80   # Smooth idle breathing for skeleton (16 frames)
            elif self.action == Soldier.ACT_RUN:
                cooldown = 80   # Smooth gliding movement for skeleton (uses idle)
            elif self.action == Soldier.ACT_ENEMY_ATTACK:
                cooldown = 45   # Very fast spear thrust (16 frames * 45ms = 720ms: wind-up→thrust→recovery)
            elif self.action == Soldier.ACT_ENEMY_STUN_ATTACK:
                cooldown = 60   # Fast stun attack
            elif self.action == Soldier.ACT_HURT:
                cooldown = 55   # Hurt reaction (11 frames * 55ms = 605ms total)
            elif self.action == Soldier.ACT_DIZZY:
                cooldown = 70   # Faster dizzy
            elif self.action == Soldier.ACT_DEATH:
                cooldown = 100  # Dramatic skeleton collapse (21 frames)
            else:
                cooldown = SPEEDS.get(self.action, 100)
        else:
            # Player character - use default speeds
            cooldown = SPEEDS.get(self.action, 100)

        # Bounds check to prevent index errors
        if self.frame_index >= len(self.animation_list[self.action]):
            self.frame_index = 0

        self.image = self.animation_list[self.action][self.frame_index]
        self.image_w = self.image.get_width()
        self.image_h = self.image.get_height()

        if pygame.time.get_ticks() - self.update_time > cooldown:
            self.update_time = pygame.time.get_ticks()
            self.frame_index += 1

        # Check for delayed hit detection during skeleton attack animation
        if (self.char_type == 'enemy' and
            self.action == Soldier.ACT_ENEMY_ATTACK and
            self.frame_index == self.attack_hit_frame and
            not self.attack_has_hit):
            # Hit detection on the exact frame where spear is fully extended (frame 5)
            # Center the attack hitbox vertically on the skeleton's body
            hit_y = self.rect.centery - (self.attack_hit_h // 2)

            if self.direction == 1:
                # Attack extends to the right
                atk_rect = pygame.Rect(self.rect.right - 5, hit_y, self.attack_reach, self.attack_hit_h)
            else:
                # Attack extends to the left
                atk_rect = pygame.Rect(self.rect.left - self.attack_reach + 5, hit_y, self.attack_reach, self.attack_hit_h)

            # Check if player is hit by spear thrust
            if player.alive and atk_rect.colliderect(player.get_hurtbox()):
                player.health -= 22  # Skeleton spear thrust (piercing damage)
                self.attack_has_hit = True  # Only hit once per attack
                try:
                    sword_fx.play()  # Spear thrust sound
                except Exception:
                    pass

        if self.frame_index >= len(self.animation_list[self.action]):
            if self.action == Soldier.ACT_DEATH:
                # Remove enemy from game immediately after death animation completes
                if self.char_type == 'enemy':
                    self.kill()  # Disappear from game
                else:
                    # Player stays on last frame
                    self.frame_index = len(self.animation_list[self.action]) - 1
            elif self.action == Soldier.ACT_HURT and self.char_type == 'enemy':
                # Enemy hurt animation completes - reset to allow next hurt animation
                self.is_hurt = False  # End hurt state (allows new hurt animation next time)
                self.hurt_timer = 0
                self.frame_index = 0  # Reset frame for next animation
                # Check if player is nearby to attack immediately after recovering
                if player.alive:
                    distance_to_player = abs(self.rect.centerx - player.rect.centerx)
                    attack_zone = max(70, self.rect.width * 4.5)
                    if distance_to_player <= attack_zone:
                        # Player is close - COUNTER-ATTACK!
                        # Debug disabled for performance
                        # print(f"[HURT COMPLETE] Skeleton recovered! Counter-attacking player!")
                        self.enemy_melee_attack()
                    else:
                        # Player too far - return to idle
                        # Debug disabled for performance
                        # print(f"[HURT COMPLETE] Skeleton recovered! Returning to idle...")
                        self.update_action(Soldier.ACT_IDLE)
                else:
                    # Debug disabled for performance
                    # print(f"[HURT COMPLETE] Skeleton recovered! Returning to idle...")
                    self.update_action(Soldier.ACT_IDLE)
            elif self.action == Soldier.ACT_DIZZY and self.char_type == 'enemy':
                # Enemy dizzy animation loops
                self.frame_index = 0
            elif self.action in (Soldier.ACT_MELEE, Soldier.ACT_LIGHT, Soldier.ACT_ENEMY_ATTACK, Soldier.ACT_ENEMY_STUN_ATTACK):
                self.attacking = False
                # Reset attack hit tracking for next attack
                if self.char_type == 'enemy':
                    self.attack_has_hit = False
                    # Check if player is still nearby to attack again immediately
                    if player.alive:
                        distance_to_player = abs(self.rect.centerx - player.rect.centerx)
                        attack_zone = max(70, self.rect.width * 4.5)
                        if distance_to_player <= attack_zone:
                            # Player still close - ATTACK AGAIN! (loop attack)
                            self.enemy_melee_attack()
                        else:
                            self.update_action(Soldier.ACT_IDLE)
                    else:
                        self.update_action(Soldier.ACT_IDLE)
                else:
                    self.update_action(Soldier.ACT_IDLE)
            else:
                self.frame_index = 0

    def update_action(self, new_action):
        if new_action != self.action:
            self.action = new_action
            self.frame_index = 0
            self.update_time = pygame.time.get_ticks()

    def check_alive(self):
        if self.health <= 0:
            self.health = 0
            self.current_speed = 0
            self.vel_y = 0  # Stop vertical movement
            if self.alive:
                # Play death sound only when first dying
                if self.char_type == 'enemy':
                    try:
                        mushroom_death_fx.play()
                    except Exception:
                        pass
                elif self.char_type == 'player':
                    try:
                        start_fx.stop()  # Stop start sound immediately when player dies
                        gameover_fx.play()
                    except Exception:
                        pass
            self.alive = False
            self.update_action(Soldier.ACT_DEATH)

    def draw(self):
        draw_x = self.rect.centerx - self.image_w // 2
        draw_y = self.rect.bottom - self.image_h
        img = pygame.transform.flip(self.image, self.flip, False)

        # Apply damage flash effect (red tint like mushroom enemy) - SMOOTH VERSION
        if self.char_type == 'enemy' and self.damage_flash_start > 0:
            now = pygame.time.get_ticks()
            elapsed = now - self.damage_flash_start

            if elapsed < self.damage_flash_duration:
                # Calculate flash intensity (smooth fade from strong to weak)
                # Progress: 0.0 (just hit) to 1.0 (animation ending)
                progress = elapsed / self.damage_flash_duration

                # Smooth fade with slight pulse (2 pulses instead of 4 for smoother effect)
                import math
                pulse = (1 + math.sin(progress * math.pi * 2)) / 2  # Gentle 2-pulse wave
                flash_intensity = int(120 * (1 - progress) * pulse)  # Max 120 (less intense)

                # Only apply if intensity is significant (avoid unnecessary blits)
                if flash_intensity > 10:
                    # Create red overlay (optimized - smaller surface)
                    red_overlay = pygame.Surface(img.get_size(), pygame.SRCALPHA)
                    red_overlay.fill((255, 100, 100, flash_intensity))  # Lighter red
                    img = img.copy()
                    img.blit(red_overlay, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            else:
                # Flash ended - reset
                self.damage_flash_start = 0

        # Debug: Show flip state for enemies during attack (DISABLED for performance)
        # NOTE: Skeleton sprite faces LEFT by default, so flip=True means facing RIGHT
        # if self.char_type == 'enemy' and self.attacking:
        #     facing_text = ">>RIGHT" if self.flip else "<<LEFT"
        #     print(f"[RENDER] flip={self.flip} | Facing {facing_text} | Frame {self.frame_index}")

        screen.blit(img, (draw_x, draw_y))


# -------------------- PROJECTILES --------------------
class LightBall(pygame.sprite.Sprite):
    def __init__(self, x, y, direction):
        super().__init__()
        self.speed = 9
        self.direction = direction
        r = 6
        surf = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        pygame.draw.circle(surf, (255, 255, 180), (r, r), r)
        pygame.draw.circle(surf, (255, 255, 255), (r, r), r - 2)
        self.image = surf
        self.rect = self.image.get_rect(center=(x, y))

    def update(self):
        self.rect.x += (self.direction * self.speed) + screen_scroll
        if self.rect.right < 0 or self.rect.left > SCREEN_WIDTH:
            self.kill()
        for tile in world.obstacle_list:
            if tile[1].colliderect(self.rect):
                self.kill()
                break
        for enemy in list(enemy_group):
            if enemy.alive and enemy.get_hurtbox().colliderect(self.rect):
                # Use proper damage system from wizzardMovement.py
                if enemy.damage(60):  # Light ball deals 60 damage (instant kill!)
                    self.kill()  # Projectile disappears after hit
                break


class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, direction):
        super().__init__()
        self.speed = 10
        self.image = bullet_img
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.direction = direction

    def update(self):
        self.rect.x += (self.direction * self.speed) + screen_scroll
        if self.rect.right < 0 or self.rect.left > SCREEN_WIDTH:
            self.kill()
        for tile in world.obstacle_list:
            if tile[1].colliderect(self.rect):
                self.kill()
        if player.alive and player.get_hurtbox().colliderect(self.rect):
            player.health -= 3
            self.kill()

        for enemy in enemy_group:
            if enemy.alive and enemy.get_hurtbox().colliderect(self.rect):
                enemy.health -= 40
                self.kill()


class Explosion(pygame.sprite.Sprite):
    def __init__(self, x, y, scale):
        super().__init__()
        self.images = []
        for num in range(1, 6):
            img = pygame.image.load(f'img/explosion/exp{num}.png').convert_alpha()
            img = pygame.transform.scale(img, (int(img.get_width() * scale), int(img.get_height() * scale)))
            self.images.append(img)
        self.frame_index = 0
        self.image = self.images[self.frame_index]
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.counter = 0

    def update(self):
        self.rect.x += screen_scroll
        EXPLOSION_SPEED = 4
        self.counter += 1
        if self.counter >= EXPLOSION_SPEED:
            self.counter = 0
            self.frame_index += 1
            if self.frame_index >= len(self.images):
                self.kill()
            else:
                self.image = self.images[self.frame_index]


# -------------------- WORLD & ENTITIES --------------------
class World:
    def __init__(self):
        self.obstacle_list = []

    def process_data(self, data):
        global total_health_boxes
        self.level_length = len(data[0])
        player_obj = None
        health_bar_obj = None
        total_health_boxes = 0  # Reset count for new level
        for y, row in enumerate(data):
            for x, tile in enumerate(row):
                if tile >= 0:
                    # Skip processing for spawn marker tiles (15, 16) since they have no images
                    if tile == 15:  # Player spawn
                        player_obj = Soldier('player', x * TILE_SIZE, y * TILE_SIZE, 1.3, 5)
                        if player_obj.rect.bottom > SCREEN_HEIGHT - 1:
                            player_obj.rect.bottom = SCREEN_HEIGHT - 1
                        for _ in range(30):
                            if pygame.sprite.spritecollide(player_obj, water_group, False):
                                player_obj.rect.y -= 2
                            else:
                                break
                        health_bar_obj = HealthBar(10, 10, player_obj.health, player_obj.health)
                        continue  # Skip tile rendering for player spawn

                    elif tile == 16:  # Enemy spawn - Skeleton
                        enemy = Soldier('enemy', x * TILE_SIZE, y * TILE_SIZE, 0.1, 1.2)  # Skeleton: 10% size, speed 1.2 (20% faster)
                        enemy_group.add(enemy)
                        continue  # Skip tile rendering for enemy spawn

                    # For all other tiles, process normally
                    img = img_list[tile]
                    if img is None:  # Safety check
                        continue

                    img_rect = img.get_rect()
                    img_rect.x = x * TILE_SIZE
                    img_rect.y = y * TILE_SIZE
                    tile_data = (img, img_rect)

                    if 0 <= tile <= 8:
                        self.obstacle_list.append(tile_data)
                    elif 9 <= tile <= 10:
                        water = Water(img, x * TILE_SIZE, y * TILE_SIZE)
                        water_group.add(water)
                    elif 11 <= tile <= 14:
                        decoration = Decoration(img, x * TILE_SIZE, y * TILE_SIZE)
                        decoration_group.add(decoration)
                    elif tile == 19:
                        item_box = ItemBox('Health', x * TILE_SIZE, y * TILE_SIZE)
                        item_box_group.add(item_box)
                        total_health_boxes += 1  # Count health boxes in level
                    elif tile == 20:
                        exit_tile = Exit(img, x * TILE_SIZE, y * TILE_SIZE)
                        exit_group.add(exit_tile)
        return player_obj, health_bar_obj

    def draw(self):
        for tile in self.obstacle_list:
            tile[1][0] += screen_scroll
            screen.blit(tile[0], tile[1])


class Decoration(pygame.sprite.Sprite):
    def __init__(self, img, x, y):
        super().__init__()
        self.image = img
        self.rect = self.image.get_rect()
        self.rect.midtop = (x + TILE_SIZE // 2, y + (TILE_SIZE - self.image.get_height()))

    def update(self):
        # Decorations scroll with the world (like ground tiles)
        self.rect.x += screen_scroll


class Water(pygame.sprite.Sprite):
    def __init__(self, img, x, y):
        super().__init__()
        self.image = img
        self.rect = self.image.get_rect()
        self.rect.midtop = (x + TILE_SIZE // 2, y + (TILE_SIZE - self.image.get_height()))

    def update(self):
        self.rect.x += screen_scroll


class Exit(pygame.sprite.Sprite):
    def __init__(self, img, x, y):
        super().__init__()
        self.image = img
        self.rect = self.image.get_rect()
        self.rect.midtop = (x + TILE_SIZE // 2, y + (TILE_SIZE - self.image.get_height()))

    def update(self):
        # Exit scrolls with the world (like ground tiles)
        self.rect.x += screen_scroll


class ItemBox(pygame.sprite.Sprite):
    def __init__(self, item_type, x, y):
        super().__init__()
        self.item_type = item_type
        # Check if item type exists in item_boxes
        if self.item_type in item_boxes:
            self.image = item_boxes[self.item_type]
        else:
            # Create a placeholder if image doesn't exist
            self.image = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
            pygame.draw.rect(self.image, (255, 0, 255), (0, 0, TILE_SIZE, TILE_SIZE), 2)
        self.rect = self.image.get_rect()
        self.rect.midtop = (x + TILE_SIZE // 2, y + (TILE_SIZE - self.image.get_height()))

    def update(self):
        global collected_health_boxes
        self.rect.x += screen_scroll
        if pygame.sprite.collide_rect(self, player):
            if self.item_type == 'Health':
                player.health += 25
                if player.health > player.max_health:
                    player.health = player.max_health
                # Play healing sound
                try:
                    healing_fx.play()
                except Exception:
                    pass
                # Increment collected count
                collected_health_boxes += 1
            self.kill()


class HealthBar:
    def __init__(self, x, y, health, max_health):
        self.x = x
        self.y = y
        self.health = health
        self.max_health = max_health

    def draw(self, health):
        self.health = health
        ratio = self.health / self.max_health
        pygame.draw.rect(screen, BLACK, (self.x - 2, self.y - 2, 154, 24))
        pygame.draw.rect(screen, RED, (self.x, self.y, 150, 20))
        pygame.draw.rect(screen, GREEN, (self.x, self.y, 150 * ratio, 20))


class GameOverMenu:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height

        # Fonts
        self.title_font = pygame.font.SysFont('Futura', 80, bold=True)
        self.button_font = pygame.font.SysFont('Futura', 36)
        self.hint_font = pygame.font.SysFont('Futura', 24)

        # Colors
        self.title_color = (255, 50, 50)
        self.button_color = (100, 100, 255)
        self.button_hover_color = (150, 150, 255)
        self.text_color = (255, 255, 255)

        # Animation
        self.pulse_timer = 0

    def update(self, dt):
        # Update pulse animation
        self.pulse_timer += dt / 1000  # Convert to seconds

    def draw(self, screen):
        center_x = self.screen_width // 2
        center_y = self.screen_height // 2

        # Create dark overlay
        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))  # Semi-transparent black
        screen.blit(overlay, (0, 0))

        # Pulsating title
        pulse = (math.sin(self.pulse_timer * 2) + 1) / 2  # 0 to 1
        pulse_scale = 1 + pulse * 0.1  # 1.0 to 1.1

        title_surf = self.title_font.render("GAME OVER", True, self.title_color)
        # Apply pulse effect
        title_surf = pygame.transform.scale_by(title_surf, pulse_scale)
        title_rect = title_surf.get_rect(center=(center_x, center_y - 100))
        screen.blit(title_surf, title_rect)

        # Buttons
        button_width = 250
        button_height = 60
        button_y_start = center_y + 20

        # Get mouse position for hover effects
        mouse_pos = pygame.mouse.get_pos()

        # Restart button
        restart_rect = pygame.Rect(center_x - button_width // 2, button_y_start, button_width, button_height)
        restart_hover = restart_rect.collidepoint(mouse_pos)
        restart_color = self.button_hover_color if restart_hover else self.button_color

        pygame.draw.rect(screen, restart_color, restart_rect, border_radius=12)
        pygame.draw.rect(screen, self.text_color, restart_rect, 3, border_radius=12)

        restart_text = self.button_font.render("RESTART", True, self.text_color)
        restart_text_rect = restart_text.get_rect(center=restart_rect.center)
        screen.blit(restart_text, restart_text_rect)

        # Menu button
        menu_rect = pygame.Rect(center_x - button_width // 2, button_y_start + button_height + 20, button_width,
                                button_height)
        menu_hover = menu_rect.collidepoint(mouse_pos)
        menu_color = self.button_hover_color if menu_hover else self.button_color

        pygame.draw.rect(screen, menu_color, menu_rect, border_radius=12)
        pygame.draw.rect(screen, self.text_color, menu_rect, 3, border_radius=12)

        menu_text = self.button_font.render("MAIN MENU", True, self.text_color)
        menu_text_rect = menu_text.get_rect(center=menu_rect.center)
        screen.blit(menu_text, menu_text_rect)

        # Hint text
        hint_text = self.hint_font.render("Press R to restart or M for menu", True, (200, 200, 200))
        hint_rect = hint_text.get_rect(center=(center_x, button_y_start + (button_height * 2) + 40))
        screen.blit(hint_text, hint_rect)

        return restart_rect, menu_rect

    def handle_events(self, events, restart_rect, menu_rect):
        for event in events:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if restart_rect.collidepoint(event.pos):
                    return "restart"
                elif menu_rect.collidepoint(event.pos):
                    return "menu"
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    return "restart"
                elif event.key == pygame.K_m:
                    return "menu"
        return None

# -------------------- FADES & BUTTONS --------------------
class ScreenFade:
    def __init__(self, direction, colour, speed):
        self.direction = direction
        self.colour = colour
        self.speed = speed
        self.fade_counter = 0

    def fade(self):
        fade_complete = False
        self.fade_counter += self.speed
        if self.direction == 1:
            pygame.draw.rect(screen, self.colour, (0 - self.fade_counter, 0, SCREEN_WIDTH // 2, SCREEN_HEIGHT))
            pygame.draw.rect(screen, self.colour,
                             (SCREEN_WIDTH // 2 + self.fade_counter, 0, SCREEN_WIDTH, SCREEN_HEIGHT))
            pygame.draw.rect(screen, self.colour, (0, 0 - self.fade_counter, SCREEN_WIDTH, SCREEN_HEIGHT // 2))
            pygame.draw.rect(screen, self.colour,
                             (0, SCREEN_HEIGHT // 2 + self.fade_counter, SCREEN_WIDTH, SCREEN_HEIGHT))
        if self.direction == 2:
            pygame.draw.rect(screen, self.colour, (0, 0, SCREEN_WIDTH, 0 + self.fade_counter))
        if self.fade_counter >= SCREEN_WIDTH:
            fade_complete = True
        return fade_complete


# -------------------- PAUSE MENU CLASS --------------------
class PauseMenu:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.visible = False

        # Colors
        self.background_color = (0, 0, 0, 180)  # Semi-transparent black
        self.panel_color = (40, 40, 60)
        self.border_color = (100, 100, 200)
        self.text_color = (255, 255, 255)
        self.highlight_color = (70, 130, 230)
        self.button_color = (80, 80, 120)
        self.button_hover_color = (100, 100, 160)

        # Fonts
        self.title_font = pygame.font.SysFont('Futura', 72)
        self.option_font = pygame.font.SysFont('Futura', 36)
        self.stats_font = pygame.font.SysFont('Futura', 34)
        self.hints_font = pygame.font.SysFont('Futura', 24)

        # Menu options
        self.options = ["Resume", "Restart Level", "Quit to Main Menu"]
        self.selected_option = 0

        # Menu dimensions
        self.menu_width = 400
        self.menu_height = 450
        self.menu_x = (screen_width - self.menu_width) // 2
        self.menu_y = (screen_height - self.menu_height) // 2

        # Button dimensions
        self.button_width = 300
        self.button_height = 50
        self.button_x = self.menu_x + (self.menu_width - self.button_width) // 2
        self.button_spacing = 15

        # Create button rectangles
        self.button_rects = []
        button_y = self.menu_y + 180
        for i in range(len(self.options)):
            rect = pygame.Rect(self.button_x, button_y, self.button_width, self.button_height)
            self.button_rects.append(rect)
            button_y += self.button_height + self.button_spacing

    def toggle(self):
        """Toggle pause menu visibility"""
        self.visible = not self.visible
        if self.visible:
            self.selected_option = 0

    def show(self):
        """Show pause menu"""
        self.visible = True
        self.selected_option = 0

    def hide(self):
        """Hide pause menu"""
        self.visible = False

    def handle_input(self, events):
        """Handle menu navigation input"""
        if not self.visible:
            return None

        # Get mouse position for hover detection
        mouse_pos = pygame.mouse.get_pos()

        # Update selected option based on mouse position
        for i, rect in enumerate(self.button_rects):
            if rect.collidepoint(mouse_pos):
                self.selected_option = i
                break

        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.toggle()
                    return "resume"

                elif event.key == pygame.K_UP:
                    self.selected_option = (self.selected_option - 1) % len(self.options)

                elif event.key == pygame.K_DOWN:
                    self.selected_option = (self.selected_option + 1) % len(self.options)

                elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                    return self.select_option()

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Check if any button was clicked
                for i, rect in enumerate(self.button_rects):
                    if rect.collidepoint(event.pos):
                        self.selected_option = i
                        return self.select_option()

        return None

    def select_option(self):
        """Handle option selection"""
        option = self.options[self.selected_option]
        if option == "Resume":
            self.toggle()
            return "resume"
        elif option == "Restart Level":
            self.hide()
            return "restart"
        elif option == "Quit to Main Menu":
            self.hide()
            return "quit"
        return None

    def draw(self, screen, player_stats=None):
        """Draw the pause menu"""
        if not self.visible:
            return

        # Draw semi-transparent background
        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill(self.background_color)
        screen.blit(overlay, (0, 0))

        # Draw menu panel
        panel = pygame.Surface((self.menu_width, self.menu_height), pygame.SRCALPHA)
        panel.fill(self.panel_color)
        pygame.draw.rect(panel, self.border_color, panel.get_rect(), 4, border_radius=15)
        screen.blit(panel, (self.menu_x, self.menu_y))

        # Title
        title_text = self.title_font.render("PAUSED", True, self.text_color)
        title_rect = title_text.get_rect(center=(self.screen_width // 2, self.menu_y + 60))
        screen.blit(title_text, title_rect)

        # Player stats (if provided)
        if player_stats:
            stats_y = self.menu_y + 120
            for stat, value in player_stats.items():
                stat_text = self.stats_font.render(f"{stat}: {value}", True, self.text_color)
                stat_rect = stat_text.get_rect(center=(self.menu_x + self.menu_width // 2, stats_y))
                screen.blit(stat_text, stat_rect)
                stats_y += 30

        # Draw menu options as interactive buttons
        for i, option in enumerate(self.options):
            button_rect = self.button_rects[i]

            # Determine button color based on selection
            if i == self.selected_option:
                color = self.highlight_color
            else:
                color = self.button_color

            # Draw button
            pygame.draw.rect(screen, color, button_rect, border_radius=8)
            pygame.draw.rect(screen, self.border_color, button_rect, 2, border_radius=8)

            # Draw option text
            option_text = self.option_font.render(option, True, self.text_color)
            option_rect = option_text.get_rect(center=button_rect.center)
            screen.blit(option_text, option_rect)

        # Draw keyboard hint for selected option
        if self.visible:
            hint_text = self.hints_font.render("Press ENTER or CLICK to select | ESC to resume", True, (200, 200, 100))
            hint_rect = hint_text.get_rect(center=(self.screen_width // 2, self.menu_y + self.menu_height - 30))
            screen.blit(hint_text, hint_rect)

intro_fade = ScreenFade(1, BLACK, 4)
death_fade = ScreenFade(2, PINK, 4)

start_button = button.Button(SCREEN_WIDTH // 2 - 130, SCREEN_HEIGHT // 2 - 150, start_img, 1)
exit_button = button.Button(SCREEN_WIDTH // 2 - 110, SCREEN_HEIGHT // 2 + 50, exit_img, 1)
restart_button = button.Button(SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 - 50, restart_img, 2)

# -------------------- GROUPS --------------------
enemy_group = pygame.sprite.Group()
bullet_group = pygame.sprite.Group()
explosion_group = pygame.sprite.Group()
item_box_group = pygame.sprite.Group()
decoration_group = pygame.sprite.Group()
water_group = pygame.sprite.Group()
exit_group = pygame.sprite.Group()

# -------------------- LOAD LEVEL --------------------
def main():
    # Declare global variables that need to be accessed by other classes
    global screen_scroll, bg_scroll, level, player, collected_health_boxes, world

    game_over_menu = GameOverMenu(SCREEN_WIDTH, SCREEN_HEIGHT)
    pause_menu = PauseMenu(SCREEN_WIDTH, SCREEN_HEIGHT)
    game_over_active = False
    paused = False
    player = None
    world = None
    screen_scroll = 0
    bg_scroll = 0
    level = 1
    collected_health_boxes = 0

    # Initialize ALL game variables
    level = 1
    start_intro = True
    start_game = False
    game_can_start = False
    start_sound_timer = pygame.time.get_ticks()

    # Movement flags
    moving_left = False
    moving_right = False
    run_held = False
    melee_pressed = False
    light_pressed = False

    # Pause button image (optional UI button)
    pause_button_img = pygame.Surface((40, 40), pygame.SRCALPHA)
    pygame.draw.circle(pause_button_img, (200, 200, 255), (20, 20), 20)
    pygame.draw.rect(pause_button_img, (50, 50, 100), (12, 8, 4, 24))
    pygame.draw.rect(pause_button_img, (50, 50, 100), (24, 8, 4, 24))
    pause_button_rect = pause_button_img.get_rect(topright=(SCREEN_WIDTH - 20, 20))

    # Game state
    screen_scroll = 0
    bg_scroll = 0
    world_data = []
    for _ in range(ROWS):
        r = [-1] * COLS
        world_data.append(r)

    with open(f'level{level}_data.csv', newline='') as csvfile:
        reader = csv.reader(csvfile, delimiter=',')
        for x_i, row in enumerate(reader):
            if x_i >= ROWS:
                continue
            for y_i, tile in enumerate(row):
                if y_i >= COLS:
                    break
                world_data[x_i][y_i] = int(tile)

    world = World()
    player, health_bar = world.process_data(world_data)

    # -------------------- PLAY OPENING CUTSCENE --------------------
    def play_opening_cutscene_intro():
        """Play the opening cutscene before the game starts"""
        try:
            from openingCutScene import play_opening_cutscene
            # Use the existing screen and clock
            play_opening_cutscene(screen, clock)
            # Reinitialize the display caption after cutscene
            pygame.display.set_caption('Wizzerd')
        except Exception as e:
            print(f"Could not play opening cutscene: {e}")
            import traceback
            traceback.print_exc()

    # Play opening cutscene immediately when game starts
    play_opening_cutscene_intro()

    # Start game directly (skip menu)
    start_game = True
    start_intro = True

    # Flag to freeze player until start sound finishes
    game_can_start = False
    start_sound_timer = pygame.time.get_ticks()

    # -------------------- MAIN LOOP --------------------
    run = True
    while run:
        dt = clock.tick(FPS)

        events = pygame.event.get()
        menu_action = None

        # --- EVENT HANDLING ---
        for event in events:
            if event.type == pygame.QUIT:
                run = False

            if (not player.alive or game_over_active) and event.type in (pygame.KEYDOWN, pygame.KEYUP):
                if event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_LSHIFT, pygame.K_RSHIFT,
                                 pygame.K_SPACE, pygame.K_a, pygame.K_d):
                    continue

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if pause_button_rect.collidepoint(event.pos):
                    paused = not paused
                    pause_menu.toggle()
                    if paused:
                        # When pausing, reset movement states
                        moving_left = False
                        moving_right = False
                        run_held = False
                    else:
                        # When unpausing, clear any stuck key events
                        pygame.event.clear()
                        # Also reset movement states to be safe
                        moving_left = False
                        moving_right = False
                        run_held = False

            elif not paused and not game_over_active:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RIGHT:
                        moving_right = True
                    elif event.key == pygame.K_LEFT:
                        moving_left = True
                    elif event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                        run_held = True
                    elif event.key == pygame.K_SPACE and player.alive and game_can_start and not player.is_stunned:
                        player.queue_jump()
                        jump_fx.play()
                    elif event.key == pygame.K_a and player.alive and game_can_start and not player.is_stunned:
                        melee_pressed = True
                    elif event.key == pygame.K_d and player.alive and game_can_start and not player.is_stunned:
                        light_pressed = True

                elif event.type == pygame.KEYUP:
                    if event.key == pygame.K_RIGHT:
                        moving_right = False
                    elif event.key == pygame.K_LEFT:
                        moving_left = False
                    elif event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                        run_held = False
                    elif event.key == pygame.K_a:
                        melee_pressed = False
                    elif event.key == pygame.K_d:
                        light_pressed = False

                    elif DEBUG and event.key == pygame.K_f:  # Debug only: skip to the Level 2 cutscene
                        print("🚀 SECRET: Skipping to Level 2 cutscene!")
                        pygame.quit()
                        import subprocess
                        import sys
                        subprocess.run([sys.executable, "../../../lvl2/lvl2CutScene.py"])
                        sys.exit()

        # If paused, handle menu input
        if paused:
            menu_action = pause_menu.handle_input(events)

            if menu_action == "restart":
                # Restart the level
                try:
                    start_fx.play()
                except Exception:
                    pass

                # RESET ALL INPUT STATES BEFORE RESTARTING
                moving_left = False
                moving_right = False
                run_held = False
                melee_pressed = False
                light_pressed = False
                jump_pressed = False

                # Clear any pending events
                pygame.event.clear()

                death_fade.fade_counter = 0
                start_intro = True
                bg_scroll = 0
                game_can_start = False
                start_sound_timer = pygame.time.get_ticks()
                paused = False
                pause_menu.hide()

                # Use the reset_level function
                world_data = reset_level()

                # Load the level data
                try:
                    with open(f'level{level}_data.csv', newline='') as csvfile3:
                        reader3 = csv.reader(csvfile3, delimiter=',')
                        for x_i, row in enumerate(reader3):
                            if x_i >= ROWS:
                                break
                            for y_i, tile in enumerate(row[:COLS]):
                                world_data[x_i][y_i] = int(tile)
                except Exception as e:
                    print(f"Error loading level: {e}")

                # Recreate the world and player
                world = World()
                player, health_bar = world.process_data(world_data)

            elif menu_action == "quit":
                # Quit to main menu
                import os
                import subprocess
                import sys
                main_menu_path = "../../../main.py"
                if os.path.exists(main_menu_path):
                    print("Returning to main menu...")
                    pygame.quit()
                    try:
                        subprocess.run([sys.executable, main_menu_path])
                        sys.exit()
                    except Exception as e:
                        print(f"Error launching main menu: {e}")
                        run = False
                else:
                    print(f"Main menu not found at: {main_menu_path}")
                    print("Exiting game...")
                    run = False
            elif menu_action == "resume":
                paused = False

        # Draw the game (always draw, pause menu will be drawn on top if paused)
        draw_bg()
        world.draw()
        health_bar.draw(player.health)
        draw_text('LIGHT:', pygame.font.SysFont('Futura', 30), WHITE, 10, 35)
        pygame.draw.rect(screen, BLACK, (95, 40, 150, 12), 2)
        pygame.draw.rect(screen, YELLOW, (95, 40, int(1.5 * player.light_charge), 12))

        if not paused:
            screen.blit(pause_button_img, pause_button_rect)

        # Display health box collection progress
        health_box_text = f'GOOD MUSHROOMS: {collected_health_boxes}/{total_health_boxes}'
        health_font = pygame.font.SysFont('Futura', 30)
        if collected_health_boxes >= total_health_boxes and total_health_boxes > 0:
            draw_text(health_box_text, health_font, GREEN, 10, 60)
        else:
            draw_text(health_box_text, health_font, WHITE, 10, 60)

        # Check if player is near exit but hasn't collected all health boxes
        if player.alive and collected_health_boxes < total_health_boxes:
            for exit_tile in exit_group:
                distance_to_exit = abs(player.rect.centerx - exit_tile.rect.centerx)
                if distance_to_exit < 100:  # Player is close to exit
                    exit_warning_font = pygame.font.SysFont('Futura', 35)  # Use different variable name
                    remaining = total_health_boxes - collected_health_boxes
                    warning_text = f'COLLECT {remaining} MORE GOOD MUSHROOM{"S" if remaining > 1 else ""}!'
                    draw_text(warning_text, exit_warning_font, YELLOW, SCREEN_WIDTH // 2 - 200, SCREEN_HEIGHT // 2 - 50)
                    break

        # Only update game logic if not paused
        if not paused:
            player.update()

            for enemy in enemy_group:
                enemy.ai()
                enemy.update()

            # Update sprite groups
            bullet_group.update()
            explosion_group.update()
            item_box_group.update()
            decoration_group.update()
            water_group.update()
            exit_group.update()

            # Handle player movement and actions only when not paused
            if player.alive:
                # Display "STUNNED!" message if player is stunned
                if player.is_stunned:
                    stunned_font = pygame.font.SysFont('Futura', 40)  # Use different variable name
                    draw_text('STUNNED!', stunned_font, RED, SCREEN_WIDTH // 2 - 80, SCREEN_HEIGHT // 2 - 150)

                # Only allow player actions if game has started AND not stunned
                if game_can_start:
                    if player.is_stunned:
                        # Player is stunned - can't move or attack!
                        player.update_action(Soldier.ACT_IDLE)
                        # Still apply gravity but no movement
                        screen_scroll, level_complete = player.move(False, False, run_flag=False)
                        bg_scroll -= screen_scroll
                    else:
                        # Normal player control
                        if player.attacking:
                            pass
                        elif player.in_air:
                            player.update_action(Soldier.ACT_JUMP)
                        elif run_held and (moving_left or moving_right):
                            player.update_action(Soldier.ACT_RUN)
                        elif moving_left or moving_right:
                            player.update_action(Soldier.ACT_RUN)
                        else:
                            player.update_action(Soldier.ACT_IDLE)

                        screen_scroll, level_complete = player.move(moving_left, moving_right, run_flag=run_held)
                        bg_scroll -= screen_scroll

                        if melee_pressed:
                            player.melee()
                        if light_pressed:
                            player.shoot_light()
                else:
                    # Player frozen - but still apply gravity and physics
                    if player.in_air:
                        player.update_action(Soldier.ACT_JUMP)
                    else:
                        player.update_action(Soldier.ACT_IDLE)
                    # Call move with no inputs so gravity still works
                    screen_scroll, level_complete = player.move(False, False, run_flag=False)
                    bg_scroll -= screen_scroll

                if level_complete:
                    start_intro = True
                    level += 1
                    bg_scroll = 0
                    world_data = reset_level()

                    if level > MAX_LEVELS:
                        print("Level 1 completed! Launching Level 2 cutscene...")

                        # Quick message then launch
                        screen.fill(BLACK)
                        completion_font = pygame.font.SysFont('Futura', 50)
                        draw_text('Level 1 Completed!', completion_font, GREEN, SCREEN_WIDTH // 2 - 180,
                                  SCREEN_HEIGHT // 2 - 50)
                        draw_text('Starting Level 2...', completion_font, WHITE, SCREEN_WIDTH // 2 - 160,
                                  SCREEN_HEIGHT // 2 + 50)
                        pygame.display.update()
                        pygame.time.wait(1000)

                        pygame.quit()

                        # Direct launch - adjust the path as needed
                        import subprocess
                        import sys
                        subprocess.run([sys.executable, "../../../lvl2/lvl2CutScene.py"])
                        sys.exit()

            else:
                screen_scroll = 0

        # Depth sorting: Draw characters based on Y position (bottom of sprite)
        characters = []
        for enemy in enemy_group:
            characters.append((enemy.rect.bottom, 0, enemy))
        characters.append((player.rect.bottom, 1, player))
        characters.sort(key=lambda x: (x[0], x[1]))

        # Draw all characters in correct order
        for _, _, character in characters:
            character.draw()

        # Draw sprite groups
        bullet_group.draw(screen)
        explosion_group.draw(screen)
        item_box_group.draw(screen)
        decoration_group.draw(screen)
        water_group.draw(screen)
        exit_group.draw(screen)

        if start_intro:
            if intro_fade.fade():
                start_intro = False
                intro_fade.fade_counter = 0

        # Check if start sound has finished
        if not game_can_start and pygame.time.get_ticks() - start_sound_timer > 3000:
            game_can_start = True

        # Display "GET READY" message while player is frozen
        if not game_can_start:
            get_ready_font = pygame.font.SysFont('Futura', 50)  # Use different variable name
            draw_text('GET READY...', get_ready_font, YELLOW, SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2 - 100)

        # Draw pause menu on top if paused - THIS IS THE CRITICAL FIX
        if paused:
            # Prepare player stats for display
            player_stats = {
                "Level": level,
            }
            pause_menu.draw(screen, player_stats)

        # Handle game over screen (only if not paused)
        if not player.alive and not paused:
            if not game_over_active:
                game_over_active = True

            # Update game over menu
            game_over_menu.update(dt)

            # Draw game over menu
            restart_rect, menu_rect = game_over_menu.draw(screen)

            # Handle game over menu events
            result = game_over_menu.handle_events(events, restart_rect, menu_rect)

            if result == "restart":
                # Play sound immediately for responsiveness
                try:
                    start_fx.play()
                except Exception:
                    pass

                # RESET ALL INPUT STATES BEFORE RESTARTING
                moving_left = False
                moving_right = False
                run_held = False
                melee_pressed = False
                light_pressed = False
                jump_pressed = False

                # Clear any pending events
                pygame.event.clear()

                # Reset game state
                death_fade.fade_counter = 0
                start_intro = True
                bg_scroll = 0
                level = 1
                game_can_start = False
                start_sound_timer = pygame.time.get_ticks()
                game_over_active = False

                # Use the reset_level function
                world_data = reset_level()

                # Load the level data
                try:
                    with open(f'level{level}_data.csv', newline='') as csvfile3:
                        reader3 = csv.reader(csvfile3, delimiter=',')
                        for x_i, row in enumerate(reader3):
                            if x_i >= ROWS:
                                break
                            for y_i, tile in enumerate(row[:COLS]):
                                world_data[x_i][y_i] = int(tile)
                except Exception as e:
                    print(f"Error loading level: {e}")

                # Recreate the world and player
                world = World()
                player, health_bar = world.process_data(world_data)

            elif result == "menu":
                import os
                import subprocess
                import sys
                main_menu_path = "../../../main.py"
                if os.path.exists(main_menu_path):
                    print("Launching main menu...")
                    pygame.quit()
                    try:
                        subprocess.run([sys.executable, main_menu_path])
                        sys.exit()
                    except Exception as e:
                        print(f"Error launching main menu: {e}")
                        run = False
                else:
                    print(f"Main menu not found at: {main_menu_path}")
                    print("Exiting game...")
                    run = False

        pygame.display.update()


# This should be OUTSIDE the main() function
if __name__ == "__main__":
    main()