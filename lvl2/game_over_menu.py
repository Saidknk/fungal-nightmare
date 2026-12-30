import pygame
import math
import random
import os


class Droplet:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.reset()

    def reset(self):
        self.x = random.randint(0, self.screen_width)
        self.y = random.randint(-100, -20)
        self.speed = random.uniform(3, 8)
        self.size = random.randint(2, 6)
        self.alpha = random.randint(150, 255)
        self.wobble_speed = random.uniform(0.05, 0.1)
        self.wobble_amount = random.uniform(0.5, 2)
        self.wobble_offset = random.uniform(0, math.pi * 2)

    def update(self):
        self.y += self.speed
        self.x += math.sin(pygame.time.get_ticks() * self.wobble_speed + self.wobble_offset) * self.wobble_amount

        # Reset if off screen
        if self.y > self.screen_height + 20:
            self.reset()

    def draw(self, screen):
        # Create droplet surface
        droplet_surf = pygame.Surface((self.size * 3, self.size * 4), pygame.SRCALPHA)

        # Draw teardrop shape
        points = []
        for i in range(12):
            angle = (i / 12) * math.pi
            if i < 6:  # Top half (circle)
                radius = self.size
                x = self.size + math.cos(angle) * radius
                y = self.size + math.sin(angle) * radius
            else:  # Bottom half (point)
                progress = (i - 6) / 6
                radius = self.size * (1 - progress * 0.8)
                x = self.size + math.cos(angle) * radius
                y = self.size * 2 + math.sin(angle) * radius * 2
            points.append((x, y))

        pygame.draw.polygon(droplet_surf, (255, 50, 50, self.alpha), points)
        screen.blit(droplet_surf, (self.x - self.size, self.y - self.size))


class BloodSplash:
    def __init__(self, x, y, screen_width, screen_height):
        self.x = x
        self.y = y
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.particles = []
        self.create_particles()
        self.timer = 0
        self.duration = 1000  # 1 second

    def create_particles(self):
        for _ in range(15):
            angle = random.uniform(0, math.pi * 2)
            speed = random.uniform(2, 8)
            size = random.randint(2, 8)
            life = random.uniform(400, 800)
            self.particles.append({
                'x': self.x,
                'y': self.y,
                'vx': math.cos(angle) * speed,
                'vy': math.sin(angle) * speed,
                'size': size,
                'life': life,
                'max_life': life,
                'alpha': random.randint(180, 255)
            })

    def update(self, dt):
        self.timer += dt
        for p in self.particles[:]:
            p['x'] += p['vx']
            p['y'] += p['vy']
            p['vy'] += 0.2  # gravity
            p['life'] -= dt
            p['vx'] *= 0.98  # friction
            p['vy'] *= 0.98

            if p['life'] <= 0:
                self.particles.remove(p)

    def draw(self, screen):
        for p in self.particles:
            alpha = int(p['alpha'] * (p['life'] / p['max_life']))
            color = (180, 0, 0, alpha)

            # Create particle surface
            particle_surf = pygame.Surface((p['size'] * 2, p['size'] * 2), pygame.SRCALPHA)
            pygame.draw.circle(particle_surf, color, (p['size'], p['size']), p['size'])
            screen.blit(particle_surf, (p['x'] - p['size'], p['y'] - p['size']))


class GameOverMenu:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.shake_x = 0
        self.shake_y = 0

        # Load background image
        self.background = self.load_background()

        # Create effects
        self.droplets = [Droplet(screen_width, screen_height) for _ in range(30)]
        self.splashes = []

        # Fonts
        self.title_font = pygame.font.SysFont('arial', 120, bold=True)
        self.stats_font = pygame.font.SysFont('arial', 48, bold=True)
        self.button_font = pygame.font.SysFont('arial', 42)
        self.hint_font = pygame.font.SysFont('arial', 24)

        # Colors
        self.title_color = (200, 0, 0)
        self.stats_color = (255, 200, 200)
        self.respawn_button_color = (0, 150, 0)  # Green for respawn
        self.respawn_button_hover_color = (0, 200, 0)
        self.menu_button_color = (150, 0, 0)  # Red for menu
        self.menu_button_hover_color = (200, 0, 0)

        # Animation
        self.pulse_timer = 0
        self.shake_intensity = 0

        self.game_over_sound = pygame.mixer.Sound("audio/game_over.wav")
        self.game_over_sound.set_volume(0.5)
        self.sound_played = False

    def load_background(self):
        # Try to load background image, create fallback if not found
        try:
            bg_path = "images/Background/game_over_bg.jpg"
            if os.path.exists(bg_path):
                bg = pygame.image.load(bg_path).convert()
                return pygame.transform.scale(bg, (self.screen_width, self.screen_height))
        except:
            pass

        # Fallback: create dark red background
        bg = pygame.Surface((self.screen_width, self.screen_height))
        bg.fill((30, 0, 0))
        return bg

    def update(self, dt):
        # Play game over sound once when menu appears
        if not self.sound_played and self.game_over_sound:
            self.game_over_sound.play()
            self.sound_played = True

        # Update droplets
        for droplet in self.droplets:
            droplet.update()

        # Update blood splashes
        for splash in self.splashes[:]:
            splash.update(dt)
            if splash.timer >= splash.duration:
                self.splashes.remove(splash)

        # Update animations
        self.pulse_timer += dt / 1000  # Convert to seconds
        self.shake_intensity = max(0, self.shake_intensity - dt / 100)

        # Randomly create new splashes
        if random.random() < 0.02 and len(self.splashes) < 3:  # 2% chance per frame
            x = random.randint(100, self.screen_width - 100)
            y = random.randint(100, self.screen_height - 100)
            self.splashes.append(BloodSplash(x, y, self.screen_width, self.screen_height))
            self.shake_intensity = 5

    def draw(self, screen, slimes_killed=0, total_slimes=0):
        # Apply screen shake
        shake_x = random.randint(-int(self.shake_intensity), int(self.shake_intensity))
        shake_y = random.randint(-int(self.shake_intensity), int(self.shake_intensity))

        # --- Draw background and overlay with shake ---
        screen.blit(self.background, (shake_x, shake_y))

        overlay = pygame.Surface((self.screen_width, self.screen_height))
        overlay.fill((150, 0, 0))
        overlay.set_alpha(80)
        screen.blit(overlay, (shake_x, shake_y))

        # Draw droplets and splashes with shake
        for droplet in self.droplets:
            droplet.draw(screen)
        for splash in self.splashes:
            splash.draw(screen)

        # ✅ After drawing all shaken elements, reset offsets
        shake_x = 0
        shake_y = 0

        # --- Draw UI elements WITHOUT shake ---
        center_x = self.screen_width // 2
        center_y = self.screen_height // 2

        # Title
        title_surf = self.title_font.render("GAME OVER", True, self.title_color)
        title_rect = title_surf.get_rect(center=(center_x, center_y - 140))
        screen.blit(title_surf, title_rect)

        # Slime kill count
        kill_text = f"Slimes Defeated: {slimes_killed}/{total_slimes}"
        kill_surf = self.stats_font.render(kill_text, True, self.stats_color)
        kill_rect = kill_surf.get_rect(center=(center_x, center_y - 40))
        screen.blit(kill_surf, kill_rect)

        # Buttons
        button_width = 220
        button_height = 60
        button_y_start = center_y + 20

        # Get mouse position first
        mouse_pos = tuple(map(int, pygame.mouse.get_pos()))

        # Respawn button
        respawn_rect = pygame.Rect(center_x - button_width // 2, button_y_start, button_width, button_height)
        respawn_hover = respawn_rect.collidepoint(mouse_pos)
        respawn_color = self.respawn_button_hover_color if respawn_hover else self.respawn_button_color
        pygame.draw.rect(screen, respawn_color, respawn_rect, border_radius=12)
        pygame.draw.rect(screen, (255, 255, 255), respawn_rect, 3, border_radius=12)

        respawn_surf = self.button_font.render("RESPAWN", True, (255, 255, 255))
        respawn_text_rect = respawn_surf.get_rect(center=respawn_rect.center)
        screen.blit(respawn_surf, respawn_text_rect)

        # Menu button
        menu_rect = pygame.Rect(center_x - button_width // 2, button_y_start + button_height + 20, button_width,
                                button_height)
        menu_hover = menu_rect.collidepoint(mouse_pos)
        menu_color = self.menu_button_hover_color if menu_hover else self.menu_button_color
        pygame.draw.rect(screen, menu_color, menu_rect, border_radius=12)
        pygame.draw.rect(screen, (255, 255, 255), menu_rect, 3, border_radius=12)

        menu_surf = self.button_font.render("MAIN MENU", True, (255, 255, 255))
        menu_text_rect = menu_surf.get_rect(center=menu_rect.center)
        screen.blit(menu_surf, menu_text_rect)

        # Inflate rects for forgiving clicks
        respawn_click_rect = respawn_rect.inflate(4, 4)
        menu_click_rect = menu_rect.inflate(4, 4)

        # Hint
        hint_surf = self.hint_font.render("Press R to respawn or M for menu", True, (200, 200, 200))
        hint_rect = hint_surf.get_rect(center=(center_x, button_y_start + (button_height * 2) + 40))
        screen.blit(hint_surf, hint_rect)

        return respawn_click_rect, menu_click_rect

        # DEBUG: Draw button outlines to see their exact positions (remove this later)
        if False:  # Set to True to see button boundaries
            pygame.draw.rect(screen, (255, 0, 0), respawn_rect, 2)
            pygame.draw.rect(screen, (0, 255, 0), menu_rect, 2)

            # Show mouse position for debugging
            mouse_font = pygame.font.SysFont('arial', 16)
            mouse_text = f"Mouse: {mouse_pos}"
            mouse_surf = mouse_font.render(mouse_text, True, (255, 255, 255))
            screen.blit(mouse_surf, (10, 10))

        return respawn_rect, menu_rect

    def handle_events(self, events, respawn_rect, menu_rect):
        for event in events:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

                if respawn_rect.collidepoint(event.pos):
                    print("RESPAWN button clicked!")
                    return "respawn"
                elif menu_rect.collidepoint(event.pos):
                    print("MENU button clicked!")
                    return "menu"
                else:
                    print("Click missed buttons")

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    print("R key pressed - respawning")
                    return "respawn"
                elif event.key == pygame.K_m:
                    print("M key pressed - going to menu")
                    return "menu"
        return None
