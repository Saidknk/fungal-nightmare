import random
import pygame
import os

# --- Global chest state ---
MUSHROOM_ICONS = []
chest_draw_active = False
chest_draw_timer = 0
chest_reward_icon = None
chest_ui_active = False
font = None
button_rect = None
chest_interact_cooldown = 0
chest_reward_index = None
is_chest_opening = False
reward_applied = False
images_dir = os.path.join(os.path.dirname(__file__), "images/Chest")


def update_chest_cooldown(dt):
    global chest_interact_cooldown
    if chest_interact_cooldown > 0:
        chest_interact_cooldown -= dt

# --- Load all chest assets ---
def load_chest_assets():
    global MUSHROOM_ICONS, font
    MUSHROOM_ICONS = [
        pygame.image.load(os.path.join(images_dir, "Healing.png")).convert_alpha(),
        pygame.image.load(os.path.join(images_dir, "Rage.png")).convert_alpha(),
        pygame.image.load(os.path.join(images_dir, "Speed.png")).convert_alpha(),
        pygame.image.load(os.path.join(images_dir, "Vision.png")).convert_alpha(),
    ]
    font = pygame.font.SysFont("arial", 26, bold=True)
    print("✅ Chest assets loaded successfully.")

# --- Player presses E near chest ---
def open_chest_ui():
    global chest_ui_active, chest_draw_active, chest_reward_icon, chest_interact_cooldown, is_chest_opening

    if chest_draw_active or chest_ui_active or chest_interact_cooldown > 0:
        return  # Prevent opening too fast or while already open

    chest_ui_active = True
    chest_reward_icon = None
    chest_interact_cooldown = 800  # 800 ms delay before next allowed press
    is_chest_opening = True  # <-- Pause game
    print("📦 Chest UI opened. Press button to start draw.")

def open_chest(chest_rect, layer_animations, chest_rects, tmx_data, threshold=40):
    """Trigger chest opening animation near player."""
    if "Chest" not in layer_animations:
        print("⚠️ No Chest layer animations available.")
        return

    connected = [c for c in chest_rects if chest_rect.colliderect(c.inflate(threshold, threshold))]
    if not connected:
        print("No nearby chests.")
        return

    affected_keys = set()
    for c in connected:
        tx = c.x // tmx_data.tilewidth
        ty = c.y // tmx_data.tileheight
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                key = (tx + dx, ty + dy)
                if key in layer_animations["Chest"]:
                    affected_keys.add(key)

    for key in affected_keys:
        info = layer_animations["Chest"].get(key)
        if info and not info.get("opened", False):
            info["opening"] = True
            info["open_timer"] = 0

    for c in connected:
        if c in chest_rects:
            chest_rects.remove(c)

    print("🧰 Chest opening animation triggered.")

# --- Click 'Open' button ---
def start_chest_lucky_draw():
    """Start the lucky draw animation."""
    global chest_draw_active, chest_draw_timer, chest_reward_icon, chest_ui_active, reward_applied
    if not MUSHROOM_ICONS:
        return
    chest_draw_active = True
    chest_draw_timer = 0
    chest_reward_icon = None
    chest_ui_active = False
    reward_applied = False
    print("🎲 Lucky draw started!")


# --- Update lucky draw animation ---
def update_chest_lucky_draw(dt, screen, SCREEN_WIDTH, SCREEN_HEIGHT):
    global chest_draw_active, chest_draw_timer, chest_reward_icon, chest_reward_index, chest_ui_active, is_chest_opening
    if not chest_draw_active:
        return

    box_rect = pygame.Rect(SCREEN_WIDTH // 2 - 180, SCREEN_HEIGHT // 2 - 140, 360, 280)
    bg_surface = pygame.Surface((box_rect.width, box_rect.height))
    bg_surface.fill((150, 111, 51))
    screen.blit(bg_surface, (box_rect.x, box_rect.y))
    pygame.draw.rect(screen, (200, 200, 200), box_rect, 3)  # border

    chest_draw_timer += dt
    cycle_index = (chest_draw_timer // 120) % len(MUSHROOM_ICONS)
    icon = MUSHROOM_ICONS[int(cycle_index)]

    # Resize icon for lucky draw
    mushroom_size = (128, 128)
    resized_icon = pygame.transform.smoothscale(icon, mushroom_size)
    rect = resized_icon.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
    screen.blit(resized_icon, rect)

    if chest_draw_timer >= 2000:  # End of animation
        chest_draw_active = False
        chest_draw_timer = 0  # Reset timer for next chest
        chest_reward_index = random.randint(0, len(MUSHROOM_ICONS) - 1)
        chest_reward_icon = pygame.transform.smoothscale(MUSHROOM_ICONS[chest_reward_index], mushroom_size)

        print(f"🎁 You got a reward! Mushroom index: {chest_reward_index}")


# --- Draw the chest UI with 4 mushrooms and Open button ---
def draw_chest_ui(screen, SCREEN_WIDTH, SCREEN_HEIGHT):
    global button_rect
    if not chest_ui_active:
        return

    # Background box
    box_rect = pygame.Rect(SCREEN_WIDTH // 2 - 180, SCREEN_HEIGHT // 2 - 140, 360, 280)
    bg_surface = pygame.Surface((box_rect.width, box_rect.height))
    bg_surface.fill((150, 111, 51))
    screen.blit(bg_surface, (box_rect.x, box_rect.y))
    pygame.draw.rect(screen, (200, 200, 200), box_rect, 3)  # border

    # Mushroom labels and colors
    labels = ["Heal", "Rage", "Speed", "Vision"]
    label_colors = [(255, 255, 0), (255, 0, 0), (0, 0, 255), (255, 255, 255)]

    # Draw mushrooms in a row, resized
    spacing = 80
    start_x = SCREEN_WIDTH // 2 - (spacing * 1.5)
    mushroom_size = (64, 64)  # Resize to 64x64
    for i, icon in enumerate(MUSHROOM_ICONS):
        resized_icon = pygame.transform.smoothscale(icon, mushroom_size)
        rect = resized_icon.get_rect(center=(start_x + i * spacing, SCREEN_HEIGHT // 2 - 40))
        screen.blit(resized_icon, rect)

        # Draw label below each mushroom
        label_text = font.render(labels[i], True, label_colors[i])
        label_rect = label_text.get_rect(center=(start_x + i * spacing, SCREEN_HEIGHT // 2 + 20))
        screen.blit(label_text, label_rect)

    # Draw Open button
    button_rect = pygame.Rect(SCREEN_WIDTH // 2 - 70, SCREEN_HEIGHT // 2 + 60, 140, 50)
    pygame.draw.rect(screen, (100, 180, 255), button_rect, border_radius=10)
    text = font.render("OPEN", True, (0, 0, 0))
    screen.blit(text, (button_rect.centerx - text.get_width() // 2, button_rect.centery - text.get_height() // 2))


# --- Handle mouse click ---
def handle_mouse_click(pos):
    """If UI is active and user clicks 'Open' or to close reward."""
    global button_rect, chest_reward_icon, is_chest_opening

    # If reward is showing, any click closes it
    if chest_reward_icon and not chest_draw_active:
        close_chest_reward()
        return True

    # Otherwise, check if Open button was clicked
    if button_rect and button_rect.collidepoint(pos):
        start_chest_lucky_draw()
        return True

    return False


# --- Handle key press ---
def handle_key_press(event):
    """Handle key presses to close chest reward."""
    global chest_reward_icon, is_chest_opening, chest_ui_active, chest_draw_active

    # If reward is showing and any key is pressed, close it
    if chest_reward_icon and not chest_draw_active and event.type == pygame.KEYDOWN:
        close_chest_reward()
        return True

    return False


# --- Close chest reward ---
def close_chest_reward():
    """Close the chest reward popup and resume game."""
    global chest_reward_icon, is_chest_opening, reward_applied

    chest_reward_icon = None
    reward_applied = False
    is_chest_opening = False
    print("🎯 Chest reward closed. Game resumed.")


# --- Final reward popup ---
def draw_final_reward(screen, SCREEN_WIDTH, SCREEN_HEIGHT):
    if chest_reward_icon and not chest_draw_active:
        # Draw background box
        box_rect = pygame.Rect(SCREEN_WIDTH // 2 - 180, SCREEN_HEIGHT // 2 - 140, 360, 280)
        bg_surface = pygame.Surface((box_rect.width, box_rect.height))
        bg_surface.fill((150, 111, 51))  # brownish background
        screen.blit(bg_surface, (box_rect.x, box_rect.y))
        pygame.draw.rect(screen, (200, 200, 200), box_rect, 3)  # border

        # Draw the mushroom icon
        rect = chest_reward_icon.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        screen.blit(chest_reward_icon, rect)

        # Determine mushroom description
        reward_desc = ""
        if chest_reward_index == 0:
            reward_desc = "It can heal you!"
        elif chest_reward_index == 1:
            reward_desc = "It increases your damage!"
        elif chest_reward_index == 2:
            reward_desc = "It boosts your speed!"
        elif chest_reward_index == 3:
            reward_desc = "It improves your vision!"

        # Draw reward text
        text = font.render("You got a special mushroom!", True, (255, 255, 0))
        screen.blit(text, (SCREEN_WIDTH // 2 - text.get_width() // 2, SCREEN_HEIGHT // 2 - 120))

        desc_text = font.render(reward_desc, True, (255, 255, 0))
        desc_rect = desc_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 90))
        screen.blit(desc_text, desc_rect)

        # Draw instruction to close
        close_text = font.render("Press any key or click to close", True, (200, 200, 200))
        close_rect = close_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 130))
        screen.blit(close_text, close_rect)

def is_reward_applied():
    """Check if reward has been applied"""
    global reward_applied
    return reward_applied


def reset_chests():
    """Reset all chest states when level resets"""
    global chest_draw_active, chest_draw_timer, chest_reward_icon
    global chest_ui_active, chest_interact_cooldown, chest_reward_index, is_chest_opening, reward_applied

    chest_draw_active = False
    chest_draw_timer = 0
    chest_reward_icon = None
    chest_ui_active = False
    chest_interact_cooldown = 0
    chest_reward_index = None
    is_chest_opening = False
    reward_applied = False

    print("🔄 Chest states reset")