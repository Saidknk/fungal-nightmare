import numpy
import pygame
import sys
import math
import random
import os
import subprocess

# Initialize Pygame
pygame.init()

# Screen dimensions
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Adventure Cut Scene")

# Colors
BACKGROUND = (20, 12, 36)
TEXT_COLOR = (240, 240, 240)
HIGHLIGHT_COLOR = (255, 215, 0)
MUSHROOM_RED = (220, 20, 60)
MUSHROOM_WHITE = (255, 250, 250)
MUSHROOM_BROWN = (139, 69, 19)

# Font
font = pygame.font.SysFont('Arial', 24)
title_font = pygame.font.SysFont('Arial', 32, bold=True)
instruction_font = pygame.font.SysFont('Arial', 18, bold=True)


class MushroomAnimation:
    def __init__(self):
        self.x = WIDTH // 2
        self.y = HEIGHT // 2 - 50
        self.size = 10  # Start very small
        self.target_size = 120  # End size
        self.growing = False
        self.visible = False
        self.particles = []
        self.glow_radius = 0
        self.glow_alpha = 0
        self.animation_complete = False

    def start_animation(self):
        self.growing = True
        self.visible = True
        self.size = 10
        self.animation_complete = False
        self.glow_alpha = 0

    def update(self):
        if self.growing and self.visible:
            # Grow the mushroom
            self.size += 1.5
            if self.size >= self.target_size:
                self.growing = False
                self.animation_complete = True

            # Add glow effect
            self.glow_radius = self.size * 1.2
            self.glow_alpha = min(100, self.glow_alpha + 2)

            # Add particles during growth
            if len(self.particles) < 20 and pygame.time.get_ticks() % 5 == 0:
                self.add_particle()

        # Update particles
        self.particles = [p for p in self.particles if p.update()]

    def add_particle(self):
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(self.size * 0.3, self.size * 0.6)
        x = self.x + math.cos(angle) * distance
        # Spawn particles from the lower cap area instead of above the mushroom
        cap_y = self.y - self.size * 0.7
        y = cap_y + random.uniform(-10, 10)  # Around the cap area

        self.particles.append(Particle(x, y, MUSHROOM_RED))

    def draw(self, surface):
        if not self.visible:
            return

        # Draw glow effect
        if self.glow_alpha > 0:
            glow_surf = pygame.Surface((self.glow_radius * 2, self.glow_radius * 2), pygame.SRCALPHA)
            glow_color = (255, 200, 200, int(self.glow_alpha))
            pygame.draw.circle(glow_surf, glow_color,
                               (self.glow_radius, self.glow_radius), self.glow_radius)
            surface.blit(glow_surf, (self.x - self.glow_radius, self.y - self.glow_radius))

        # Draw mushroom stem
        stem_width = self.size * 0.4
        stem_height = self.size * 0.8
        pygame.draw.ellipse(surface, MUSHROOM_BROWN,
                            (self.x - stem_width / 2, self.y - stem_height / 2,
                             stem_width, stem_height))

        # Draw mushroom cap
        cap_width = self.size
        cap_height = self.size * 0.5
        cap_y = self.y - self.size * 0.5
        pygame.draw.ellipse(surface, MUSHROOM_RED,
                            (self.x - cap_width / 2, cap_y,
                             cap_width, cap_height))

        # Draw mushroom spots
        spot_count = max(3, int(self.size / 20))
        for i in range(spot_count):
            angle = (i / spot_count) * 2 * math.pi
            distance = random.uniform(0, cap_width * 0.3)
            spot_x = self.x + math.cos(angle) * distance
            spot_y = cap_y + cap_height * 0.5 + math.sin(angle) * distance * 0.5
            spot_size = max(3, self.size / 15)
            pygame.draw.circle(surface, MUSHROOM_WHITE, (int(spot_x), int(spot_y)), int(spot_size))

        # Draw particles
        for particle in self.particles:
            particle.draw(surface)


class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.size = random.uniform(2, 5)
        self.speed_x = random.uniform(-1, 1)
        self.speed_y = random.uniform(-2, -0.5)
        self.lifetime = random.randint(30, 60)
        self.alpha = 255

    def update(self):
        self.x += self.speed_x
        self.y += self.speed_y
        self.lifetime -= 1
        self.alpha = max(0, self.alpha - 4)
        return self.lifetime > 0 and self.alpha > 0

    def draw(self, surface):
        if self.alpha > 0:
            particle_surf = pygame.Surface((int(self.size * 2), int(self.size * 2)), pygame.SRCALPHA)
            pygame.draw.circle(particle_surf, (*self.color, int(self.alpha)),
                               (int(self.size), int(self.size)), int(self.size))
            surface.blit(particle_surf, (int(self.x - self.size), int(self.y - self.size)))


class CutScene:
    def __init__(self):
        self.text_lines = [
            "Congratulations! You have collected all the good mushrooms\nand fought all the mushroom soldiers.",
            "Now the mushroom evolves and will give us a special power-up!",
            "You can get it in the chest to power up.",
            "OUCH!!!!",
            "Now we are stuck in a dungeon...",
            "We have to find the correct door to exit!"
        ]
        self.current_text = ""
        self.text_index = 0
        self.char_index = 0
        self.text_timer = 0
        self.typing_delay = 6
        self.waiting_for_input = False
        self.skip_requested = False
        self.final_message_shown = False
        self.mushroom_animation = MushroomAnimation()
        self.animation_started = False

        # Sound effects
        self.typing_sound = None
        self.load_sounds()
        self.typing_active = False

        # Character falling animation for OUCH scene
        self.character_falling = False
        self.character_y = 100
        self.character_fall_speed = 0
        self.character_sprite = None
        self.load_character_sprite()

        # Black hole animation for OUCH scene
        self.black_hole_visible = False
        self.black_hole_radius = 0
        self.black_hole_target_radius = 60
        self.black_hole_growing = False
        self.falling_started = False
        self.fall_timer = 0
        self.fall_delay = 30

        # Level 2 auto-transition
        self.level2_timer = 0
        self.level2_started = False

    def load_sounds(self):
        """Create varied typing sounds"""
        try:
            # Create multiple typing sounds with different pitches
            self.typing_sounds = []
            for freq in [440, 523, 659, 784]:  # Different frequencies (A, C, E, G notes)
                sound = self.generate_beep(freq, 50)  # 50ms duration
                sound.set_volume(0.1)
                self.typing_sounds.append(sound)
            self.sound_index = 0
        except:
            print("Could not create typing sounds")
            self.typing_sounds = None

    def generate_beep(self, frequency, duration):
        """Generate a simple beep sound"""
        sample_rate = 44100
        n_samples = int(round(duration * sample_rate / 1000))
        buf = numpy.zeros((n_samples, 2), dtype=numpy.int16)
        max_sample = 2 ** (16 - 1) - 1
        for s in range(n_samples):
            t = float(s) / sample_rate
            buf[s][0] = int(round(max_sample * math.sin(2 * math.pi * frequency * t)))
            buf[s][1] = int(round(max_sample * math.sin(2 * math.pi * frequency * t)))
        return pygame.sndarray.make_sound(buf)

    def load_character_sprite(self):
        """Load your character sprite - try multiple paths"""
        sprite_paths = [
            "images/Character/Wizard/idle/1.png",
            "../../../lvl2/images/Character/Wizard/idle/1.png",
            "../../../../lvl2/images/Character/Wizard/idle/1.png"
        ]

        for sprite_path in sprite_paths:
            try:
                if os.path.exists(sprite_path):
                    self.character_sprite = pygame.image.load(sprite_path)
                    self.character_sprite = pygame.transform.scale(self.character_sprite, (23 * 2, 63 * 2))
                    print(f"Successfully loaded sprite from: {sprite_path}")
                    return
            except:
                continue

        # Fallback if all paths fail
        print("Could not load sprite from any path, using fallback")
        self.character_sprite = pygame.Surface((50, 80))
        self.character_sprite.fill((70, 130, 180))

    def start_falling_animation(self):
        """Start the falling animation for OUCH scene"""
        self.character_falling = True
        self.character_y = 100  # Reset position
        self.character_fall_speed = 0
        self.black_hole_visible = True
        self.black_hole_growing = True
        self.black_hole_radius = 10
        self.falling_started = False
        self.fall_timer = 0

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN or event.type == pygame.MOUSEBUTTONDOWN:
            if self.waiting_for_input:
                # Move to next line
                self.text_index += 1
                self.char_index = 0
                self.current_text = ""
                self.waiting_for_input = False
                self.skip_requested = False
                self.typing_active = False  # Stop sound

                # Check if we've shown all text
                if self.text_index >= len(self.text_lines):
                    self.final_message_shown = True
            else:
                # Skip typing animation for current line
                self.skip_requested = True
                self.typing_active = False  # Stop sound immediately when skipping

    def update(self):
        # Handle text display
        if self.text_index < len(self.text_lines):
            if self.skip_requested:
                # Skip to end of current line
                self.current_text = self.text_lines[self.text_index]
                self.waiting_for_input = True
                self.skip_requested = False
                self.typing_active = False  # Stop typing sound
            elif not self.waiting_for_input:
                # Type text character by character
                if self.char_index < len(self.text_lines[self.text_index]):
                    self.current_text += self.text_lines[self.text_index][self.char_index]
                    self.char_index += 1
                    self.text_timer = self.typing_delay

                    # PLAY TYPING SOUND
                    if self.typing_sounds and self.char_index % 2 == 0:
                        self.typing_sounds[self.sound_index % len(self.typing_sounds)].play()
                        self.sound_index += 1
                else:
                    # Finished typing current line, wait for input
                    self.waiting_for_input = True
                    self.typing_active = False  # Stop typing sound when line is complete
            elif self.text_timer > 0:
                self.text_timer -= 1
        else:
            # No more text to type
            self.typing_active = False

        # Handle mushroom animation - ONLY show in scene 2
        if self.text_index == 1 and not self.animation_started:
            self.mushroom_animation.start_animation()
            self.animation_started = True

        # Handle falling animation - ONLY show in OUCH scene (scene 3)
        if self.text_index == 3 and not self.character_falling:
            self.start_falling_animation()

        # Update black hole and falling animation - FIX INDENTATION
        if self.text_index == 3 and self.black_hole_visible:
            # Grow black hole
            if self.black_hole_growing:
                self.black_hole_radius += 1
                if self.black_hole_radius >= self.black_hole_target_radius:
                    self.black_hole_growing = False

            # Start falling after delay
            if not self.falling_started:
                self.fall_timer += 1
                if self.fall_timer >= self.fall_delay:
                    self.falling_started = True
                    self.character_falling = True

        # Update falling animation
        if self.character_falling and self.falling_started:
            self.character_fall_speed += 0.5  # Gravity
            self.character_y += self.character_fall_speed

            # Stop when character falls into black hole
            if self.character_y > HEIGHT // 2 - 50:
                self.character_falling = False
                self.black_hole_visible = False

        # Update animation only if we're in scene 2
        if self.text_index == 1:
            self.mushroom_animation.update()
        else:
            # Hide animation in other scenes
            self.mushroom_animation.visible = False
            self.animation_started = False

        # Auto-transition to level 2 after final message
        if self.final_message_shown and not self.level2_started:
            self.level2_timer += 1
            if self.level2_timer >= 120:  # 2 seconds at 60 FPS
                self.level2_started = True

    def draw_text_with_formatting(self, surface, text, x, y):
        lines = text.split('\n')
        line_height = font.get_linesize()

        for i, line in enumerate(lines):
            text_surface = font.render(line, True, TEXT_COLOR)
            surface.blit(text_surface, (x, y + i * line_height))

    def draw(self, surface):
        # Completely clear the screen with solid background
        surface.fill(BACKGROUND)

        # Draw background with gradient effect (this will overwrite everything)
        for y in range(0, HEIGHT, 2):
            alpha = 150 + int(100 * (y / HEIGHT))
            color = (max(0, 20 - alpha // 10), max(0, 12 - alpha // 15), 36)
            pygame.draw.line(surface, color, (0, y), (WIDTH, y))

        # Draw decorative border
        pygame.draw.rect(surface, (60, 40, 80), (0, 0, WIDTH, HEIGHT), 15)

        # Draw title with shadow effect
        title_text = "ADVENTURE PROGRESS"
        title_shadow = title_font.render(title_text, True, (100, 0, 0))
        title_main = title_font.render(title_text, True, (220, 20, 60))
        surface.blit(title_shadow, (WIDTH // 2 - title_shadow.get_width() // 2 + 3, 53))
        surface.blit(title_main, (WIDTH // 2 - title_main.get_width() // 2, 50))

        # Draw mushroom animation ONLY in scene 2
        if self.text_index == 1:
            self.mushroom_animation.draw(surface)

        # Draw black hole above dialog box in OUCH scene - FIX INDENTATION
        if self.text_index == 3 and self.black_hole_visible:
            # Black hole position (above dialog box)
            hole_x = WIDTH // 2
            hole_y = 280  # Position above the dialog box

            # Draw black hole with pulsing effect
            pygame.draw.circle(surface, (0, 0, 0), (hole_x, hole_y), self.black_hole_radius)

            # Draw dark aura around black hole
            for i in range(3):
                aura_radius = self.black_hole_radius + 10 + i * 5
                alpha = 100 - i * 30
                aura_surf = pygame.Surface((aura_radius * 2, aura_radius * 2), pygame.SRCALPHA)
                pygame.draw.circle(aura_surf, (20, 20, 20, alpha), (aura_radius, aura_radius), aura_radius)
                surface.blit(aura_surf, (hole_x - aura_radius, hole_y - aura_radius))

        # Draw falling character ONLY in OUCH scene (scene 3) after delay - FIX INDENTATION
        if (self.text_index == 3 and self.character_sprite and
                self.character_falling and self.falling_started):
            surface.blit(self.character_sprite, (WIDTH // 2 - 25, self.character_y))

        # Draw text box with fancy border (positioned lower to make room for animation)
        text_box_y = 350 if self.text_index >= 1 else 180
        text_box_height = 200 if self.text_index >= 1 else 300

        text_box_rect = pygame.Rect(50, text_box_y, WIDTH - 100, text_box_height)
        pygame.draw.rect(surface, (25, 15, 35), text_box_rect)
        pygame.draw.rect(surface, (80, 60, 100), text_box_rect, 5)
        pygame.draw.rect(surface, (120, 100, 140), text_box_rect, 2)

        # Draw corner decorations
        corner_size = 20
        # Top-left
        pygame.draw.line(surface, (200, 160, 60), (50, text_box_y), (50 + corner_size, text_box_y), 3)
        pygame.draw.line(surface, (200, 160, 60), (50, text_box_y), (50, text_box_y + corner_size), 3)
        # Top-right
        pygame.draw.line(surface, (200, 160, 60), (WIDTH - 50, text_box_y), (WIDTH - 50 - corner_size, text_box_y), 3)
        pygame.draw.line(surface, (200, 160, 60), (WIDTH - 50, text_box_y), (WIDTH - 50, text_box_y + corner_size), 3)
        # Bottom-left
        pygame.draw.line(surface, (200, 160, 60), (50, text_box_y + text_box_height),
                         (50 + corner_size, text_box_y + text_box_height), 3)
        pygame.draw.line(surface, (200, 160, 60), (50, text_box_y + text_box_height),
                         (50, text_box_y + text_box_height - corner_size), 3)
        # Bottom-right
        pygame.draw.line(surface, (200, 160, 60), (WIDTH - 50, text_box_y + text_box_height),
                         (WIDTH - 50 - corner_size, text_box_y + text_box_height), 3)
        pygame.draw.line(surface, (200, 160, 60), (WIDTH - 50, text_box_y + text_box_height),
                         (WIDTH - 50, text_box_y + text_box_height - corner_size), 3)

        # Draw text with multi-line support
        if self.current_text:
            text_y = text_box_y + 40
            self.draw_text_with_formatting(surface, self.current_text, 70, text_y)

        # Show progress with a nice bar
        progress_y = text_box_y + text_box_height - 40

        if self.text_index < len(self.text_lines):
            progress_width = 200
            progress_height = 10
            progress_x = 70

            # Progress background
            pygame.draw.rect(surface, (40, 30, 50), (progress_x, progress_y, progress_width, progress_height))

            # Progress fill
            progress = (self.text_index + 1) / len(self.text_lines)
            fill_width = int(progress_width * progress)
            pygame.draw.rect(surface, (220, 20, 60), (progress_x, progress_y, fill_width, progress_height))

            # Progress text
            progress_text = instruction_font.render(f"Scene: {self.text_index + 1}/{len(self.text_lines)}", True,
                                                    (180, 180, 220))
            surface.blit(progress_text, (progress_x + progress_width + 10, progress_y - 3))

        # Draw instructions - ONLY ONE AT A TIME
        instruction_y = progress_y - 10 if self.text_index < len(self.text_lines) else text_box_y + text_box_height - 20

        if self.waiting_for_input and self.text_index < len(self.text_lines):
            # Show continue instruction
            instruction_text = "Press any key to continue..." if self.text_index < len(
                self.text_lines) - 1 else "Press any key to finish..."
            instruction = instruction_font.render(instruction_text, True, (200, 200, 100))

            # Pulsing effect for continue prompt
            pulse = abs(pygame.time.get_ticks() % 1000 - 500) / 500.0
            alpha = 150 + int(105 * pulse)
            instruction.set_alpha(alpha)

            surface.blit(instruction, (WIDTH - 250, instruction_y))

        elif not self.waiting_for_input and not self.skip_requested and self.char_index > 0:
            # Show skip instruction (only when typing is in progress)
            skip_text = instruction_font.render("Press any key to skip typing...", True, (180, 180, 220))

            pulse = abs(pygame.time.get_ticks() % 800 - 400) / 400.0
            alpha = 120 + int(100 * pulse)
            skip_text.set_alpha(alpha)

            surface.blit(skip_text, (WIDTH - 270, instruction_y))

        # Final message when all text is shown
        if self.final_message_shown:
            final_text = title_font.render("Entering Level 2...", True, (50, 200, 50))
            surface.blit(final_text, (WIDTH // 2 - final_text.get_width() // 2, HEIGHT - 170))

# Main game loop
def main():
    clock = pygame.time.Clock()
    cut_scene = CutScene()
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif cut_scene.final_message_shown and not cut_scene.level2_started:
                    # Allow manual skip by pressing any key
                    cut_scene.level2_started = True
                else:
                    cut_scene.handle_event(event)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if not cut_scene.final_message_shown:
                    cut_scene.handle_event(event)
                elif not cut_scene.level2_started:
                    # Allow manual skip by clicking
                    cut_scene.level2_started = True

        cut_scene.update()
        cut_scene.draw(screen)

        # Auto-transition to level 2
        if cut_scene.level2_started:
            pygame.quit()

            level2_paths = [
                "lvl2.py",
                "../../../lvl2/lvl2.py",
                "../../../../lvl2/lvl2.py"
            ]

            for level2_path in level2_paths:
                if os.path.exists(level2_path):
                    try:
                        subprocess.run([sys.executable, level2_path])
                        return
                    except:
                        continue

            print("Level 2 file not found in any location")

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()