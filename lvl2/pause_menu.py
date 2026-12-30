import pygame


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

        # Fonts
        self.title_font = pygame.font.SysFont('Futura', 72)
        self.option_font = pygame.font.SysFont('Futura', 48)
        self.stats_font = pygame.font.SysFont('Futura', 36)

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
        self.button_height = 60
        self.button_x = self.menu_x + (self.menu_width - self.button_width) // 2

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

        self.draw_main_menu(screen, player_stats)

    def draw_main_menu(self, screen, player_stats):
        """Draw the main pause menu"""
        # Title
        title_text = self.title_font.render("PAUSED", True, self.text_color)
        title_rect = title_text.get_rect(center=(self.screen_width // 2, self.menu_y + 60))
        screen.blit(title_text, title_rect)

        # Player stats (if provided)
        if player_stats:
            stats_y = self.menu_y + 120
            for stat, value in player_stats.items():
                stat_text = self.stats_font.render(f"{stat}: {value}", True, self.text_color)
                stat_rect = stat_text.get_rect(midleft=(self.menu_x + 50, stats_y))
                screen.blit(stat_text, stat_rect)
                stats_y += 35

        # Menu options
        option_y = self.menu_y + (250 if player_stats else 200)

        for i, option in enumerate(self.options):
            button_rect = pygame.Rect(
                self.button_x,
                option_y,
                self.button_width,
                self.button_height
            )

            # Draw button background
            color = self.highlight_color if i == self.selected_option else self.panel_color
            pygame.draw.rect(screen, color, button_rect, border_radius=10)
            pygame.draw.rect(screen, self.border_color, button_rect, 2, border_radius=10)

            # Draw option text
            option_text = self.option_font.render(option, True, self.text_color)
            option_rect = option_text.get_rect(center=button_rect.center)
            screen.blit(option_text, option_rect)

            option_y += self.button_height + 15