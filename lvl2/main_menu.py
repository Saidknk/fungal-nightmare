import pygame
import sys


# --- MENU STATES ---
class MenuState:
    MAIN_MENU = "main_menu"
    PAUSE_MENU = "pause_menu"
    SETTINGS = "settings"
    GAME_OVER = "game_over"


# --- BUTTON CLASS ---
class Button:
    def __init__(self, x, y, width, height, text, color=(100, 100, 255), hover_color=(150, 150, 255),
                 text_color=(255, 255, 255), font_size=32, border_radius=10):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.text_color = text_color
        self.font = pygame.font.SysFont("arial", font_size, bold=True)
        self.border_radius = border_radius
        self.is_hovered = False

    def draw(self, screen):
        color = self.hover_color if self.is_hovered else self.color
        pygame.draw.rect(screen, color, self.rect, border_radius=self.border_radius)
        pygame.draw.rect(screen, (255, 255, 255), self.rect, 2, border_radius=self.border_radius)

        text_surface = self.font.render(self.text, True, self.text_color)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)

    def check_hover(self, pos):
        self.is_hovered = self.rect.collidepoint(pos)
        return self.is_hovered

    def is_clicked(self, pos, click):
        return self.rect.collidepoint(pos) and click


# --- MENU MANAGER CLASS ---
class MenuManager:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.current_state = MenuState.MAIN_MENU
        self.buttons = {}
        self.setup_menus()

    def setup_menus(self):
        # Main Menu Buttons
        center_x = self.screen_width // 2
        button_width, button_height = 300, 60
        spacing = 80

        self.buttons[MenuState.MAIN_MENU] = [
            Button(center_x - 150, 300, button_width, button_height, "START GAME"),
            Button(center_x - 150, 300 + spacing, button_width, button_height, "SETTINGS"),
            Button(center_x - 150, 300 + spacing * 2, button_width, button_height, "QUIT")
        ]

        # Pause Menu Buttons
        self.buttons[MenuState.PAUSE_MENU] = [
            Button(center_x - 150, 300, button_width, button_height, "RESUME"),
            Button(center_x - 150, 300 + spacing, button_width, button_height, "SETTINGS"),
            Button(center_x - 150, 300 + spacing * 2, button_width, button_height, "MAIN MENU")
        ]

        # Settings Menu Buttons
        self.buttons[MenuState.SETTINGS] = [
            Button(center_x - 150, 250, button_width, button_height, "SOUND: ON", (80, 180, 80)),
            Button(center_x - 150, 250 + spacing, button_width, button_height, "MUSIC: ON", (80, 180, 80)),
            Button(center_x - 150, 250 + spacing * 2, button_width, button_height, "BACK", (180, 80, 80))
        ]

        # Game Over Menu Buttons
        self.buttons[MenuState.GAME_OVER] = [
            Button(center_x - 150, 350, button_width, button_height, "RESTART", (180, 80, 80)),
            Button(center_x - 150, 350 + spacing, button_width, button_height, "MAIN MENU"),
            Button(center_x - 150, 350 + spacing * 2, button_width, button_height, "QUIT")
        ]

        # Settings state
        self.sound_enabled = True
        self.music_enabled = True

    def handle_events(self, events):
        mouse_pos = pygame.mouse.get_pos()
        mouse_click = False

        for event in events:
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    mouse_click = True
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.current_state == MenuState.PAUSE_MENU:
                        return "resume_game"
                    elif self.current_state == MenuState.MAIN_MENU:
                        pygame.quit()
                        sys.exit()

        # Update button hover states
        for button in self.buttons[self.current_state]:
            button.check_hover(mouse_pos)

            if button.is_clicked(mouse_pos, mouse_click):
                return self.handle_button_click(button.text)

        return None

    def handle_button_click(self, button_text):
        if self.current_state == MenuState.MAIN_MENU:
            if button_text == "START GAME":
                return "start_game"
            elif button_text == "SETTINGS":
                self.current_state = MenuState.SETTINGS
            elif button_text == "QUIT":
                pygame.quit()
                sys.exit()

        elif self.current_state == MenuState.PAUSE_MENU:
            if button_text == "RESUME":
                return "resume_game"
            elif button_text == "SETTINGS":
                self.current_state = MenuState.SETTINGS
            elif button_text == "MAIN MENU":
                return "main_menu"

        elif self.current_state == MenuState.SETTINGS:
            if button_text == "SOUND: ON":
                self.sound_enabled = not self.sound_enabled
                self.buttons[MenuState.SETTINGS][0].text = f"SOUND: {'ON' if self.sound_enabled else 'OFF'}"
                self.buttons[MenuState.SETTINGS][0].color = (80, 180, 80) if self.sound_enabled else (180, 80, 80)
            elif button_text == "MUSIC: ON":
                self.music_enabled = not self.music_enabled
                self.buttons[MenuState.SETTINGS][1].text = f"MUSIC: {'ON' if self.music_enabled else 'OFF'}"
                self.buttons[MenuState.SETTINGS][1].color = (80, 180, 80) if self.music_enabled else (180, 80, 80)
            elif button_text == "BACK":
                if self.previous_state:
                    self.current_state = self.previous_state
                else:
                    self.current_state = MenuState.MAIN_MENU

        elif self.current_state == MenuState.GAME_OVER:
            if button_text == "RESTART":
                return "restart_game"
            elif button_text == "MAIN MENU":
                return "main_menu"
            elif button_text == "QUIT":
                pygame.quit()
                sys.exit()

        return None

    def set_state(self, state, previous_state=None):
        self.current_state = state
        self.previous_state = previous_state

    def draw(self, screen, game_over_stats=None):
        # Draw background based on menu state
        if self.current_state == MenuState.MAIN_MENU:
            self.draw_main_menu(screen)
        elif self.current_state == MenuState.PAUSE_MENU:
            self.draw_pause_menu(screen)
        elif self.current_state == MenuState.SETTINGS:
            self.draw_settings_menu(screen)
        elif self.current_state == MenuState.GAME_OVER:
            self.draw_game_over_menu(screen, game_over_stats)

    def draw_main_menu(self, screen):
        # Background
        screen.fill((20, 20, 40))

        # Title
        title_font = pygame.font.SysFont("arial", 72, bold=True)
        title_text = title_font.render("DUNGEON ADVENTURE", True, (255, 215, 0))
        title_rect = title_text.get_rect(center=(self.screen_width // 2, 150))
        screen.blit(title_text, title_rect)

        # Subtitle
        subtitle_font = pygame.font.SysFont("arial", 24)
        subtitle_text = subtitle_font.render("Embark on an epic journey through dark dungeons", True, (200, 200, 200))
        subtitle_rect = subtitle_text.get_rect(center=(self.screen_width // 2, 220))
        screen.blit(subtitle_text, subtitle_rect)

        # Draw buttons
        for button in self.buttons[MenuState.MAIN_MENU]:
            button.draw(screen)

        # Footer
        footer_font = pygame.font.SysFont("arial", 16)
        footer_text = footer_font.render("Press ESC to quit", True, (150, 150, 150))
        screen.blit(footer_text, (20, self.screen_height - 30))

    def draw_pause_menu(self, screen):
        # Semi-transparent overlay
        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        # Title
        title_font = pygame.font.SysFont("arial", 72, bold=True)
        title_text = title_font.render("PAUSED", True, (255, 255, 255))
        title_rect = title_text.get_rect(center=(self.screen_width // 2, 150))
        screen.blit(title_text, title_rect)

        # Draw buttons
        for button in self.buttons[MenuState.PAUSE_MENU]:
            button.draw(screen)

        # Instructions
        font = pygame.font.SysFont("arial", 18)
        instructions = font.render("Press ESC to resume", True, (200, 200, 200))
        screen.blit(instructions, (self.screen_width // 2 - instructions.get_width() // 2, 500))

    def draw_settings_menu(self, screen):
        # Background
        screen.fill((30, 30, 60))

        # Title
        title_font = pygame.font.SysFont("arial", 72, bold=True)
        title_text = title_font.render("SETTINGS", True, (255, 255, 255))
        title_rect = title_text.get_rect(center=(self.screen_width // 2, 150))
        screen.blit(title_text, title_rect)

        # Draw buttons
        for button in self.buttons[MenuState.SETTINGS]:
            button.draw(screen)

    def draw_game_over_menu(self, screen, stats=None):
        # Dark overlay
        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 220))
        screen.blit(overlay, (0, 0))

        # Title
        title_font = pygame.font.SysFont("arial", 72, bold=True)
        title_text = title_font.render("GAME OVER", True, (220, 20, 60))
        title_rect = title_text.get_rect(center=(self.screen_width // 2, 150))
        screen.blit(title_text, title_rect)

        # Stats
        if stats:
            stats_font = pygame.font.SysFont("arial", 24)
            stats_text = [
                f"Slimes Defeated: {stats.get('slimes_killed', 0)}",
                f"Chests Opened: {stats.get('chests_opened', 0)}",
                f"Time Survived: {stats.get('time_survived', 0):.1f}s"
            ]

            for i, text in enumerate(stats_text):
                stat_surface = stats_font.render(text, True, (255, 255, 255))
                stat_rect = stat_surface.get_rect(center=(self.screen_width // 2, 220 + i * 40))
                screen.blit(stat_surface, stat_rect)

        # Draw buttons
        for button in self.buttons[MenuState.GAME_OVER]:
            button.draw(screen)