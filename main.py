import pygame
import sys
import os
import subprocess
import math
import random

from check_assets import find_missing_files

# Initialize pygame
pygame.init()

# Screen settings
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Fungal Nightmare")
clock = pygame.time.Clock()

# Colors
DARK_PURPLE = (20, 10, 30)
DARK_GREEN = (10, 30, 20)
SPORE_GREEN = (100, 255, 100, 100)
FUNGAL_PURPLE = (120, 50, 180, 150)
TITLE_GLOW = (255, 100, 100)
BUTTON_COLOR = (80, 20, 100)
BUTTON_HOVER = (120, 40, 150)
WARNING_COLOR = (255, 100, 50)
CONFIRM_COLOR = (50, 150, 50)
CANCEL_COLOR = (150, 50, 50)
TEXT_COLOR = (220, 220, 220)

# Fonts
title_font = pygame.font.SysFont("arial", 72, bold=True)
button_font = pygame.font.SysFont("arial", 36, bold=True)
info_font = pygame.font.SysFont("arial", 18)
warning_font = pygame.font.SysFont("arial", 28, bold=True)
dialog_font = pygame.font.SysFont("arial", 22)


class SporeParticle:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.reset()

    def reset(self):
        self.x = random.randint(0, self.screen_width)
        self.y = random.randint(-100, -20)
        self.size = random.randint(2, 8)
        self.speed = random.uniform(0.5, 2.0)
        self.drift = random.uniform(-0.5, 0.5)
        self.alpha = random.randint(50, 150)
        self.pulse_speed = random.uniform(0.01, 0.05)
        self.pulse_offset = random.uniform(0, math.pi * 2)
        self.color = random.choice([SPORE_GREEN, FUNGAL_PURPLE])

    def update(self):
        self.y += self.speed
        self.x += self.drift
        self.pulse_offset += self.pulse_speed

        # Reset if off screen
        if (self.y > self.screen_height + 20 or
                self.x < -20 or
                self.x > self.screen_width + 20):
            self.reset()

    def draw(self, surface):
        # Pulsing effect
        pulse = (math.sin(self.pulse_offset) + 1) / 2
        current_alpha = int(self.alpha * (0.7 + 0.3 * pulse))

        # Create particle surface
        particle_surf = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)

        # Draw glowing spore
        pygame.draw.circle(
            particle_surf,
            (*self.color[:3], current_alpha),
            (self.size, self.size),
            self.size
        )

        # Add glow effect
        glow_size = self.size + 2
        glow_surf = pygame.Surface((glow_size * 2, glow_size * 2), pygame.SRCALPHA)
        pygame.draw.circle(
            glow_surf,
            (*self.color[:3], current_alpha // 3),
            (glow_size, glow_size),
            glow_size
        )

        surface.blit(glow_surf, (self.x - glow_size, self.y - glow_size))
        surface.blit(particle_surf, (self.x - self.size, self.y - self.size))


class FungalGrowth:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.time = 0
        self.growth_points = []
        self.generate_growth_pattern()

    def generate_growth_pattern(self):
        # Create random fungal growth points around the edges
        for _ in range(8):
            side = random.choice(['top', 'right', 'bottom', 'left'])
            if side == 'top':
                x = random.randint(0, self.screen_width)
                y = 0
            elif side == 'right':
                x = self.screen_width
                y = random.randint(0, self.screen_height)
            elif side == 'bottom':
                x = random.randint(0, self.screen_width)
                y = self.screen_height
            else:  # left
                x = 0
                y = random.randint(0, self.screen_height)

            self.growth_points.append({
                'x': x, 'y': y,
                'speed': random.uniform(0.1, 0.3),
                'size': random.randint(20, 60),
                'pulse_speed': random.uniform(0.02, 0.08)
            })

    def update(self, dt):
        self.time += dt / 1000

    def draw(self, surface):
        for point in self.growth_points:
            pulse = (math.sin(self.time * point['pulse_speed']) + 1) / 2
            current_size = point['size'] * (0.8 + 0.2 * pulse)
            alpha = int(80 + 40 * pulse)

            # Draw fungal growth
            growth_surf = pygame.Surface((current_size * 2, current_size * 2), pygame.SRCALPHA)

            # Draw organic, irregular shape
            points = []
            for i in range(8):
                angle = (i / 8) * math.pi * 2
                variation = random.uniform(0.7, 1.3)
                radius = current_size * variation
                px = current_size + math.cos(angle) * radius
                py = current_size + math.sin(angle) * radius
                points.append((px, py))

            pygame.draw.polygon(
                growth_surf,
                (*FUNGAL_PURPLE[:3], alpha),
                points
            )

            surface.blit(growth_surf, (point['x'] - current_size, point['y'] - current_size))


class Button:
    def __init__(self, x, y, width, height, text, color=BUTTON_COLOR, hover_color=BUTTON_HOVER):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.is_hovered = False
        self.glow_timer = 0

    def update(self, dt):
        self.glow_timer += dt / 1000

    def draw(self, surface):
        # Pulsing glow effect when hovered
        if self.is_hovered:
            glow = (math.sin(self.glow_timer * 4) + 1) / 2
            glow_color = (
                int(self.hover_color[0] * (0.8 + 0.2 * glow)),
                int(self.hover_color[1] * (0.8 + 0.2 * glow)),
                int(self.hover_color[2] * (0.8 + 0.2 * glow))
            )
            color = glow_color
        else:
            color = self.color

        # Draw button with glow effect
        pygame.draw.rect(surface, color, self.rect, border_radius=8)

        # Draw eerie border
        border_color = (150, 255, 150, 100) if self.is_hovered else (100, 200, 100, 50)
        border_surf = pygame.Surface((self.rect.width + 8, self.rect.height + 8), pygame.SRCALPHA)
        pygame.draw.rect(border_surf, border_color, border_surf.get_rect(), border_radius=12, width=3)
        surface.blit(border_surf, (self.rect.x - 4, self.rect.y - 4))

        text_surf = button_font.render(self.text, True, TEXT_COLOR)
        text_rect = text_surf.get_rect(center=self.rect.center)

        # Text shadow for better readability
        shadow_surf = button_font.render(self.text, True, (0, 0, 0, 150))
        surface.blit(shadow_surf, (text_rect.x + 2, text_rect.y + 2))
        surface.blit(text_surf, text_rect)

    def check_hover(self, pos):
        self.is_hovered = self.rect.collidepoint(pos)
        return self.is_hovered

    def is_clicked(self, pos, click):
        return self.rect.collidepoint(pos) and click


class ConfirmationDialog:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.active = False
        self.glow_timer = 0

        # Dialog dimensions
        self.width = 600
        self.height = 300
        self.x = (screen_width - self.width) // 2
        self.y = (screen_height - self.height) // 2

        # Buttons
        button_width = 120
        button_height = 50
        button_y = self.y + self.height - 80

        self.yes_button = Button(
            self.x + self.width // 2 - button_width - 20,
            button_y,
            button_width,
            button_height,
            "YES",
            CONFIRM_COLOR,
            (100, 255, 100)
        )

        self.no_button = Button(
            self.x + self.width // 2 + 20,
            button_y,
            button_width,
            button_height,
            "NO",
            CANCEL_COLOR,
            (255, 100, 100)
        )

    def update(self, dt):
        self.glow_timer += dt / 1000
        self.yes_button.update(dt)
        self.no_button.update(dt)

    def show(self):
        self.active = True

    def hide(self):
        self.active = False

    def handle_events(self, events):
        if not self.active:
            return None

        mouse_pos = pygame.mouse.get_pos()
        mouse_click = False

        for event in events:
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_click = True
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_y or event.key == pygame.K_RETURN:
                    return "yes"
                elif event.key == pygame.K_n or event.key == pygame.K_ESCAPE:
                    return "no"

        # Update button hover states
        self.yes_button.check_hover(mouse_pos)
        self.no_button.check_hover(mouse_pos)

        if self.yes_button.is_clicked(mouse_pos, mouse_click):
            return "yes"
        if self.no_button.is_clicked(mouse_pos, mouse_click):
            return "no"

        return None

    def draw(self, surface):
        if not self.active:
            return

        # Draw semi-transparent overlay
        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        surface.blit(overlay, (0, 0))

        # Draw dialog box with pulsing border
        dialog_rect = pygame.Rect(self.x, self.y, self.width, self.height)
        glow = (math.sin(self.glow_timer * 3) + 1) / 2

        # Main dialog
        pygame.draw.rect(surface, (30, 20, 40), dialog_rect, border_radius=15)

        # Pulsing border
        border_color = (
            int(WARNING_COLOR[0] * (0.7 + 0.3 * glow)),
            int(WARNING_COLOR[1] * (0.7 + 0.3 * glow)),
            int(WARNING_COLOR[2] * (0.7 + 0.3 * glow))
        )
        pygame.draw.rect(surface, border_color, dialog_rect, 3, border_radius=15)

        # Draw title with glow
        title_text = warning_font.render("LEVEL 2 WARNING", True, WARNING_COLOR)
        title_rect = title_text.get_rect(center=(self.x + self.width // 2, self.y + 50))

        # Title shadow
        shadow_text = warning_font.render("LEVEL 2 WARNING", True, (0, 0, 0, 100))
        surface.blit(shadow_text, (title_rect.x + 2, title_rect.y + 2))
        surface.blit(title_text, title_rect)

        # Draw message
        messages = [
            "Have you played Level 1?",
            "We suggest completing Level 1 first",
            "to understand the game mechanics.",
            "",
            "Are you sure you want to proceed to Level 2?"
        ]

        for i, message in enumerate(messages):
            text = dialog_font.render(message, True, TEXT_COLOR)
            text_rect = text.get_rect(center=(self.x + self.width // 2, self.y + 100 + i * 25))
            surface.blit(text, text_rect)

        # Draw buttons
        self.yes_button.draw(surface)
        self.no_button.draw(surface)

        # Draw keyboard hints
        hint_text = info_font.render("Press Y for Yes, N for No, ESC to cancel", True, (200, 200, 200))
        hint_rect = hint_text.get_rect(center=(self.x + self.width // 2, self.y + self.height - 20))
        surface.blit(hint_text, hint_rect)


class MainMenu:
    def __init__(self):
        self.buttons = []
        self.confirmation_dialog = ConfirmationDialog(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.spores = [SporeParticle(SCREEN_WIDTH, SCREEN_HEIGHT) for _ in range(50)]
        self.fungal_growth = FungalGrowth(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.title_glow_timer = 0
        self.setup_buttons()

    def setup_buttons(self):
        center_x = SCREEN_WIDTH // 2
        button_width, button_height = 300, 60
        spacing = 80
        start_y = 250

        self.buttons = [
            Button(center_x - 150, start_y, button_width, button_height, "LEVEL 1"),
            Button(center_x - 150, start_y + spacing, button_width, button_height, "LEVEL 2"),
            Button(center_x - 150, start_y + spacing * 2, button_width, button_height, "QUIT")
        ]

    def update(self, dt):
        self.title_glow_timer += dt / 1000

        # Update spores
        for spore in self.spores:
            spore.update()

        # Update fungal growth
        self.fungal_growth.update(dt)

        # Update buttons
        for button in self.buttons:
            button.update(dt)

        # Update dialog
        self.confirmation_dialog.update(dt)

    def handle_events(self, events):
        # If confirmation dialog is active, handle its events first
        if self.confirmation_dialog.active:
            dialog_result = self.confirmation_dialog.handle_events(events)
            if dialog_result == "yes":
                self.confirmation_dialog.hide()
                return "dungeon"
            elif dialog_result == "no":
                self.confirmation_dialog.hide()
                return None
            # If no result from dialog, continue showing it
            return None

        # Normal menu event handling
        mouse_pos = pygame.mouse.get_pos()
        mouse_click = False

        for event in events:
            if event.type == pygame.QUIT:
                return "quit"
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_click = True
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return "quit"

        # Update button hover states
        for button in self.buttons:
            button.check_hover(mouse_pos)

            if button.is_clicked(mouse_pos, mouse_click):
                if button.text == "LEVEL 2":
                    # Show confirmation dialog instead of immediately returning
                    self.confirmation_dialog.show()
                    return None
                elif button.text == "LEVEL 1":
                    return "platformer"
                elif button.text == "QUIT":
                    return "quit"

        return None

    def draw(self, surface):
        # Dark background gradient
        for y in range(SCREEN_HEIGHT):
            # Create gradient from dark purple to dark green
            ratio = y / SCREEN_HEIGHT
            r = int(DARK_PURPLE[0] * (1 - ratio) + DARK_GREEN[0] * ratio)
            g = int(DARK_PURPLE[1] * (1 - ratio) + DARK_GREEN[1] * ratio)
            b = int(DARK_PURPLE[2] * (1 - ratio) + DARK_GREEN[2] * ratio)
            pygame.draw.line(surface, (r, g, b), (0, y), (SCREEN_WIDTH, y))

        # Draw fungal growth
        self.fungal_growth.draw(surface)

        # Draw spores
        for spore in self.spores:
            spore.draw(surface)

        # Pulsing title with glow effect
        glow = (math.sin(self.title_glow_timer * 2) + 1) / 2
        title_color = (
            int(TITLE_GLOW[0] * (0.7 + 0.3 * glow)),
            int(TITLE_GLOW[1] * (0.7 + 0.3 * glow)),
            int(TITLE_GLOW[2] * (0.7 + 0.3 * glow))
        )

        title_text = title_font.render("Fungal Nightmare", True, title_color)
        title_rect = title_text.get_rect(center=(SCREEN_WIDTH // 2, 120))

        # Title glow effect
        glow_surf = pygame.Surface((title_rect.width + 20, title_rect.height + 20), pygame.SRCALPHA)
        glow_text = title_font.render("Fungal Nightmare", True, (*title_color, 100))
        glow_rect = glow_text.get_rect(center=(glow_surf.get_width() // 2, glow_surf.get_height() // 2))
        glow_surf.blit(glow_text, glow_rect)

        surface.blit(glow_surf, (title_rect.x - 10, title_rect.y - 10))
        surface.blit(title_text, title_rect)

        # Subtitle
        subtitle_font = pygame.font.SysFont("arial", 24)
        subtitle_text = subtitle_font.render("The Infection Awaits...", True, (180, 180, 180))
        subtitle_rect = subtitle_text.get_rect(center=(SCREEN_WIDTH // 2, 180))
        surface.blit(subtitle_text, subtitle_rect)

        # Draw buttons
        for button in self.buttons:
            button.draw(surface)

        # Eerie footer text
        footer_text = info_font.render("The spores are watching... ESC to quit", True, (150, 150, 150))
        surface.blit(footer_text, (20, SCREEN_HEIGHT - 30))

        # Draw confirmation dialog if active (on top of everything)
        self.confirmation_dialog.draw(surface)


def run_dungeon_adventure():
    try:
        # Close pygame before launching the game
        pygame.quit()

        current_dir = os.path.dirname(os.path.abspath(__file__))
        lvl2_dir = os.path.join(current_dir, "lvl2")

        # Check if the lvl2 directory exists
        if not os.path.exists(lvl2_dir):
            raise FileNotFoundError(f"Level 2 directory not found: {lvl2_dir}")

        lvl2_cutscene_path = os.path.join(lvl2_dir, "lvl2CutScene.py")

        # Check if the cutscene file exists
        if not os.path.exists(lvl2_cutscene_path):
            raise FileNotFoundError(f"Cutscene file not found: {lvl2_cutscene_path}")

        print(f"Running cutscene: {lvl2_cutscene_path}")

        # Actually run the game!
        result = subprocess.run([sys.executable, "lvl2CutScene.py"], cwd=lvl2_dir)

        # Reinitialize pygame after the game closes
        pygame.init()
        return True

    except Exception as e:
        print(f"Error: {e}")
        # Reinitialize pygame even if there's an error
        pygame.init()
        show_error_message(f"Error: {str(e)}")
        return False

def run_platformer():
    try:
        # Close pygame before launching the game
        pygame.quit()

        current_dir = os.path.dirname(os.path.abspath(__file__))
        platformer_dir = os.path.join(current_dir, "wizzerd", "wizzerd-game", "game")

        # Run the game
        result = subprocess.run([sys.executable, "wizzerd.py"], cwd=platformer_dir)

        # Reinitialize pygame after the game closes
        pygame.init()
        return True

    except Exception as e:
        print(f"Error: {e}")
        # Reinitialize pygame even if there's an error
        pygame.init()
        show_error_message(f"Error: {str(e)}")
        return False


def show_error_message(message):
    """Show an error message on the screen"""
    error_font = pygame.font.SysFont("arial", 24)
    error_text = error_font.render(message, True, (255, 50, 50))
    error_rect = error_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))

    # Draw semi-transparent background
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 180))
    screen.blit(overlay, (0, 0))

    # Draw error message
    screen.blit(error_text, error_rect)

    # Draw continue instruction
    continue_font = pygame.font.SysFont("arial", 18)
    continue_text = continue_font.render("Press any key to continue...", True, (200, 200, 200))
    continue_rect = continue_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 50))
    screen.blit(continue_text, continue_rect)

    pygame.display.flip()

    # Wait for key press
    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                waiting = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                waiting = False


def show_missing_files(missing):
    """Explain which files are missing, in the terminal and in the window"""
    max_shown = 8
    lines = [f"The game cannot start. Missing files: {len(missing)}", ""]
    lines += missing[:max_shown]
    if len(missing) > max_shown:
        lines.append(f"... and {len(missing) - max_shown} more")
    lines += ["", "The artwork and sound are not part of the repository.",
              "ASSETS.md lists every file and where to put it."]

    print("\n".join(lines))

    screen.fill(DARK_PURPLE)
    title = warning_font.render("Missing files", True, WARNING_COLOR)
    screen.blit(title, (40, 40))
    for i, line in enumerate(lines):
        screen.blit(info_font.render(line, True, TEXT_COLOR), (40, 100 + i * 26))
    hint = info_font.render("Press any key to close", True, (150, 150, 150))
    screen.blit(hint, (40, SCREEN_HEIGHT - 50))
    pygame.display.flip()

    while True:
        event = pygame.event.wait()
        if event.type in (pygame.QUIT, pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            return


def main():
    # Reinitialize display in main to ensure it exists
    global screen
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Fungal Nightmare")

    missing = find_missing_files()
    if missing:
        show_missing_files(missing)
        pygame.quit()
        sys.exit(1)

    menu = MainMenu()
    running = True

    while running:
        dt = clock.tick(60)  # Get delta time for smooth animations
        events = pygame.event.get()

        # Update menu animations
        menu.update(dt)

        # Handle menu events
        result = menu.handle_events(events)

        if result == "dungeon":
            print("Launching Dungeon Adventure...")
            if run_dungeon_adventure():
                # Recreate the display after returning from game
                screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
                pygame.display.set_caption("Fungal Nightmare")
                # Recreate the menu
                menu = MainMenu()

        elif result == "platformer":
            print("Launching Wizzard Platformer...")
            if run_platformer():
                # Recreate the display after returning from game
                screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
                pygame.display.set_caption("Fungal Nightmare")
                # Recreate the menu
                menu = MainMenu()

        elif result == "quit":
            running = False

        # Draw menu
        menu.draw(screen)
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()