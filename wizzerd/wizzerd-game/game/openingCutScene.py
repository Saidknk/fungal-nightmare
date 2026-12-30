import pygame
import math
import time
import random
import os

pygame.init()

# --- Window Setup ---
screen = pygame.display.set_mode((800, 600))
pygame.display.set_caption("Cutscene: Spores of Dread - Opening")
clock = pygame.time.Clock()

# --- Audio ---
try:
    pygame.mixer.init()
    start_sound = pygame.mixer.Sound(os.path.join('audio', 'start.wav'))
    start_sound.set_volume(0.6)
    cutscene_music = pygame.mixer.Sound(os.path.join('audio', 'cutscene.wav'))
    cutscene_music.set_volume(0.4)
    low_growl = pygame.mixer.Sound(os.path.join('audio', 'Low growl.wav'))
    low_growl.set_volume(0.7)
    SOUND_OK = True
except Exception:
    start_sound = None
    cutscene_music = None
    low_growl = None
    SOUND_OK = False

# --- Colors ---
WHITE = (255, 255, 255)
GREEN = (100, 200, 100)
RED = (200, 50, 50)
BLACK = (0, 0, 0)
DARK_GREEN = (20, 60, 20)
PURPLE = (120, 50, 120)
GRAY = (100, 100, 100)
LIGHTGRAY = (230, 230, 230)
DARK_GRAY = (40, 40, 40)
ORANGE = (255, 140, 0)
BROWN = (101, 67, 33)

# --- Fonts ---
title_font = pygame.font.Font(None, 48)
dialog_font = pygame.font.Font(None, 26)
small_font = pygame.font.Font(None, 20)

# --- Global flag to skip typing ---
skip_typing = False


# 💬 Typing dialog with skip feature
def draw_text_dialog(surface, text, pos, color=WHITE, speed=0.03):
    global skip_typing
    x, y = pos
    displayed_text = ""

    for char in text:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                skip_typing = True

        if skip_typing:  # show full line instantly
            displayed_text = text
            break

        displayed_text += char
        txt_surface = dialog_font.render(displayed_text, True, color)
        surface.fill(DARK_GRAY, (50, 420, 700, 150))
        pygame.draw.rect(surface, ORANGE, (45, 415, 710, 160), 4)
        surface.blit(txt_surface, (x, y))
        pygame.display.flip()
        pygame.time.delay(int(speed * 1000))

    # Draw final full text (in case user skipped or finished typing)
    surface.fill(DARK_GRAY, (50, 420, 700, 150))
    pygame.draw.rect(surface, ORANGE, (45, 415, 710, 160), 4)
    txt_surface = dialog_font.render(text, True, color)
    surface.blit(txt_surface, (x, y))
    pygame.display.flip()

    skip_typing = False

    # ⏸ Wait for user to press any key or click to continue
    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                waiting = False
        clock.tick(30)


# 💬 Multi-line text dialog for longer passages
def draw_multiline_dialog(surface, lines, pos, color=WHITE, speed=0.03):
    global skip_typing
    x, y = pos
    
    for line in lines:
        displayed_text = ""
        
        for char in line:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    exit()
                if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                    skip_typing = True

            if skip_typing:
                displayed_text = line
                break

            displayed_text += char
            surface.fill(DARK_GRAY, (50, 420, 700, 150))
            pygame.draw.rect(surface, ORANGE, (45, 415, 710, 160), 4)
            
            # Draw all completed lines and current line
            for i, completed_line in enumerate(lines[:lines.index(line)]):
                txt = dialog_font.render(completed_line, True, color)
                surface.blit(txt, (x, y + i * 30))
            
            txt_surface = dialog_font.render(displayed_text, True, color)
            surface.blit(txt_surface, (x, y + lines.index(line) * 30))
            pygame.display.flip()
            pygame.time.delay(int(speed * 1000))

        skip_typing = False

    # Draw all final text
    surface.fill(DARK_GRAY, (50, 420, 700, 150))
    pygame.draw.rect(surface, ORANGE, (45, 415, 710, 160), 4)
    for i, line in enumerate(lines):
        txt_surface = dialog_font.render(line, True, color)
        surface.blit(txt_surface, (x, y + i * 30))
    pygame.display.flip()

    # Wait for user input
    waiting = True
    while waiting:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                waiting = False
        clock.tick(30)


# 🪄 Fade in transition
def fade_in(surface, duration=2):
    fade = pygame.Surface((800, 600))
    fade.fill(BLACK)
    for alpha in range(255, 0, -5):
        fade.set_alpha(alpha)
        surface.blit(fade, (0, 0))
        pygame.display.flip()
        pygame.time.delay(int(duration * 5))


# 🪄 Fade out transition
def fade_out(surface, duration=2):
    fade = pygame.Surface((800, 600))
    fade.fill(BLACK)
    for alpha in range(0, 255, 5):
        fade.set_alpha(alpha)
        surface.blit(fade, (0, 0))
        pygame.display.flip()
        pygame.time.delay(int(duration * 5))


# 🌲 Draw a spooky forest scene
def draw_forest_scene(surface, spore_particles):
    surface.fill(BLACK)
    
    # Foggy background gradient
    for i in range(600):
        darkness = int(20 + (i / 600) * 40)
        pygame.draw.line(surface, (darkness, darkness + 10, darkness), (0, i), (800, i))
    
    # Draw dead trees
    for tree_x in [100, 250, 550, 680]:
        tree_height = 350
        tree_y = 250
        pygame.draw.line(surface, BROWN, (tree_x, tree_y), (tree_x, tree_y + tree_height), 8)
        # Bare branches
        pygame.draw.line(surface, BROWN, (tree_x, tree_y + 50), (tree_x - 30, tree_y + 20), 3)
        pygame.draw.line(surface, BROWN, (tree_x, tree_y + 50), (tree_x + 30, tree_y + 20), 3)
        pygame.draw.line(surface, BROWN, (tree_x, tree_y + 120), (tree_x - 25, tree_y + 100), 3)
        pygame.draw.line(surface, BROWN, (tree_x, tree_y + 120), (tree_x + 25, tree_y + 100), 3)
    
    # Glowing mushrooms on ground
    for mushroom_x in [80, 150, 320, 480, 600, 730]:
        # Bad mushrooms - glowing purple/red
        pygame.draw.circle(surface, PURPLE, (mushroom_x, 580), 15)
        pygame.draw.circle(surface, (200, 100, 200), (mushroom_x, 580), 12)
        # Glow effect
        glow_surf = pygame.Surface((40, 40), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (120, 50, 120, 30), (20, 20), 20)
        surface.blit(glow_surf, (mushroom_x - 20, 560))
    
    # Draw spore particles
    for particle in spore_particles:
        pygame.draw.circle(surface, (150, 100, 150, 100), (int(particle[0]), int(particle[1])), 2)


# 🧑 Draw the Hunter character (hooded figure with gas mask)
def draw_hunter(surface, x, y, scale=1.0):
    # Hooded cloak
    cloak_color = (60, 60, 80)
    hood_points = [
        (x, y - 40 * scale),  # top of hood
        (x - 25 * scale, y - 20 * scale),  # left side
        (x - 20 * scale, y + 20 * scale),  # left bottom
        (x + 20 * scale, y + 20 * scale),  # right bottom
        (x + 25 * scale, y - 20 * scale),  # right side
    ]
    pygame.draw.polygon(surface, cloak_color, hood_points)
    
    # Gas mask (oval with tubes)
    mask_color = (100, 100, 100)
    pygame.draw.ellipse(surface, mask_color, (x - 15 * scale, y - 10 * scale, 30 * scale, 25 * scale))
    
    # Mask filters (two circles on sides)
    pygame.draw.circle(surface, (80, 80, 80), (int(x - 12 * scale), int(y + 5 * scale)), int(5 * scale))
    pygame.draw.circle(surface, (80, 80, 80), (int(x + 12 * scale), int(y + 5 * scale)), int(5 * scale))
    
    # Eye visor (glowing)
    pygame.draw.rect(surface, (200, 220, 255), (x - 12 * scale, y - 5 * scale, 24 * scale, 6 * scale))
    
    # Lantern in hand (glowing)
    lantern_x = x + 30 * scale
    lantern_y = y + 10 * scale
    pygame.draw.rect(surface, (150, 120, 80), (lantern_x - 5 * scale, lantern_y - 8 * scale, 10 * scale, 16 * scale))
    pygame.draw.circle(surface, (255, 220, 100), (int(lantern_x), int(lantern_y)), int(6 * scale))
    
    # Glow from lantern
    glow_surf = pygame.Surface((60, 60), pygame.SRCALPHA)
    pygame.draw.circle(glow_surf, (255, 220, 100, 40), (30, 30), 30)
    surface.blit(glow_surf, (lantern_x - 30, lantern_y - 30))


# 🍄 Draw corrupted mushroom enemy
def draw_corrupted_mushroom(surface, x, y, pulse=0):
    size = 30 + int(pulse * 5)
    # Evil mushroom cap
    pygame.draw.circle(surface, (150, 50, 50), (x, y), size)
    pygame.draw.circle(surface, (100, 20, 20), (x, y), size - 5)
    
    # Glowing eyes
    pygame.draw.circle(surface, (255, 0, 0), (x - 10, y), 5)
    pygame.draw.circle(surface, (255, 0, 0), (x + 10, y), 5)
    
    # Stem
    pygame.draw.rect(surface, (80, 70, 60), (x - 8, y + 10, 16, 30))


# 🧩 Opening Cutscene Function
def play_opening_cutscene(screen, clock):
    global skip_typing
    running = True
    stage = 0
    
    # Play cutscene background music
    if cutscene_music:
        try:
            cutscene_music.play(-1)  # Loop indefinitely
        except Exception:
            pass
    
    # Spore particle system (x, y, dx, dy)
    spore_particles = [[random.randint(0, 800), random.randint(0, 600), 
                       random.uniform(-0.5, 0.5), random.uniform(0.5, 2)] 
                       for _ in range(50)]
    
    dialogs = [
        "The Rotting Forest... once a place of life.",
        "Now consumed by corruption.",
        "The spores spread like a plague.",
        "Turning all they touch into twisted horrors.",
        "You are The Hunter - humanity's last hope.",
        "Your mission: Find the pure mushrooms.",
        "They hold the cure to stop the infection.",
        "But beware... the corrupted sense your presence.",
        "Survive. Find the cure. Save what remains.",
        "Your journey begins now..."
    ]
    
    pulse_counter = 0
    
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        # --- Stage-based Cutscene ---
        
        # Stage 0: Title screen
        if stage == 0:
            screen.fill(BLACK)
            title = title_font.render("SPORES OF DREAD", True, (200, 50, 50))
            subtitle = dialog_font.render("The Hunter's Journey", True, GRAY)
            screen.blit(title, (800 // 2 - title.get_width() // 2, 200))
            screen.blit(subtitle, (800 // 2 - subtitle.get_width() // 2, 260))
            
            # Pulsing effect
            pulse_counter += 0.05
            glow_alpha = int(100 + abs(math.sin(pulse_counter)) * 100)
            glow_surf = pygame.Surface((800, 600), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (200, 50, 50, glow_alpha // 4), (400, 230), 200)
            screen.blit(glow_surf, (0, 0))
            
            instruction = small_font.render("Press any key to continue...", True, WHITE)
            screen.blit(instruction, (800 // 2 - instruction.get_width() // 2, 500))
            pygame.display.flip()
            
            # Wait for input
            waiting = True
            while waiting and running:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                        waiting = False
                    if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                        waiting = False
                clock.tick(30)
            
            fade_out(screen, 1)
            stage += 1

        # Stage 1: Forest scene intro
        elif stage == 1:
            draw_forest_scene(screen, spore_particles)
            
            # Update spore particles
            for particle in spore_particles:
                particle[0] += particle[2]
                particle[1] += particle[3]
                if particle[1] > 600:
                    particle[1] = 0
                    particle[0] = random.randint(0, 800)
            
            pygame.display.flip()
            draw_text_dialog(screen, dialogs[0], (60, 440))
            stage += 1

        # Stage 2: More forest exposition
        elif stage == 2:
            draw_forest_scene(screen, spore_particles)
            for particle in spore_particles:
                particle[0] += particle[2]
                particle[1] += particle[3]
                if particle[1] > 600:
                    particle[1] = 0
                    particle[0] = random.randint(0, 800)
            pygame.display.flip()
            draw_text_dialog(screen, dialogs[1], (60, 440))
            stage += 1

        # Stage 3: Spore spread
        elif stage == 3:
            draw_forest_scene(screen, spore_particles)
            for particle in spore_particles:
                particle[0] += particle[2]
                particle[1] += particle[3]
                if particle[1] > 600:
                    particle[1] = 0
                    particle[0] = random.randint(0, 800)
            pygame.display.flip()
            draw_text_dialog(screen, dialogs[2], (60, 440))
            stage += 1

        # Stage 4: Show corrupted mushroom
        elif stage == 4:
            pulse_counter += 0.1
            draw_forest_scene(screen, spore_particles)
            for particle in spore_particles:
                particle[0] += particle[2]
                particle[1] += particle[3]
                if particle[1] > 600:
                    particle[1] = 0
                    particle[0] = random.randint(0, 800)
            
            # Draw menacing mushroom
            draw_corrupted_mushroom(screen, 400, 250, abs(math.sin(pulse_counter)))
            
            # Play low growl sound for this ominous moment
            if low_growl:
                try:
                    low_growl.play()
                except Exception:
                    pass
            
            pygame.display.flip()
            draw_text_dialog(screen, dialogs[3], (60, 440))
            stage += 1

        # Stage 5: Introduce the Hunter
        elif stage == 5:
            screen.fill((20, 30, 20))
            draw_hunter(screen, 400, 300, 2.0)
            pygame.display.flip()
            draw_text_dialog(screen, dialogs[4], (60, 440))
            stage += 1

        # Stage 6: Mission briefing
        elif stage == 6:
            screen.fill((20, 30, 20))
            draw_hunter(screen, 400, 300, 2.0)
            pygame.display.flip()
            draw_multiline_dialog(screen, [dialogs[5], dialogs[6]], (60, 440))
            stage += 1

        # Stage 7: Warning
        elif stage == 7:
            draw_forest_scene(screen, spore_particles)
            for particle in spore_particles:
                particle[0] += particle[2]
                particle[1] += particle[3]
                if particle[1] > 600:
                    particle[1] = 0
                    particle[0] = random.randint(0, 800)
            
            draw_hunter(screen, 200, 400, 1.5)
            draw_corrupted_mushroom(screen, 600, 380, 0.5)
            
            pygame.display.flip()
            draw_text_dialog(screen, dialogs[7], (60, 440))
            stage += 1

        # Stage 8: Final message
        elif stage == 8:
            draw_forest_scene(screen, spore_particles)
            for particle in spore_particles:
                particle[0] += particle[2]
                particle[1] += particle[3]
                if particle[1] > 600:
                    particle[1] = 0
                    particle[0] = random.randint(0, 800)
            
            draw_hunter(screen, 400, 400, 1.5)
            
            pygame.display.flip()
            draw_multiline_dialog(screen, [dialogs[8], dialogs[9]], (60, 440))
            stage += 1

        # Stage 9: Final fade and exit
        elif stage == 9:
            screen.fill(BLACK)
            final_text = title_font.render("BEGIN", True, ORANGE)
            screen.blit(final_text, (800 // 2 - final_text.get_width() // 2, 250))
            pygame.display.flip()
            
            # Stop cutscene music and play start sound when "BEGIN" appears
            if cutscene_music:
                try:
                    cutscene_music.stop()
                except Exception:
                    pass
            
            if start_sound:
                try:
                    start_sound.play()
                except Exception:
                    pass
            
            pygame.time.delay(2000)
            fade_out(screen)
            running = False

        clock.tick(60)


# --- Run Opening Cutscene ---
if __name__ == "__main__":
    play_opening_cutscene(screen, clock)
    pygame.quit()

