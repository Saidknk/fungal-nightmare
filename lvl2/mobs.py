import pygame
import os
import math

class Slime(pygame.sprite.Sprite):
    def __init__(self, x, y, player_ref, walls, doors, map_width, map_height):
        super().__init__()
        self.player_ref = player_ref
        self.walls = walls  # Should be a pygame.sprite.Group() of wall tiles
        self.doors = doors  # Same for doors
        self.map_width = map_width
        self.map_height = map_height


        # Position and movement
        self.spawn_x = x
        self.spawn_y = y
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(0, 0)
        self.speed = 0.3
        self.state = "idle"

        # Detection and attack ranges
        self.detect_radius = 120
        self.attack_radius = 1

        # Combat
        self.max_health = 50
        self.health = self.max_health
        self.alive = True
        self.is_attacking = False
        self.attack_cooldown = 1000  # ms
        self.last_attack_time = 0
        self.attack_delay = 400  # ms
        self.attack_started_at = 0
        self.pending_attack = False
        self.knockback_timer = 0
        self.knockback_speed = 1
        self.knockback_dir = pygame.Vector2(0, 0)
        self.vel = pygame.math.Vector2(0, 0)
        self.hurt_timer = 0
        self.is_dead = False
        self.death_fade_timer = 5000  # milliseconds
        self.alpha = 255

        # Load animations
        self.idle_frames = self.load_individual_frames("images/Mobs/Slime1/Idle")
        self.run_frames = self.load_individual_frames("images/Mobs/Slime1/Run")
        self.attack_frames = self.load_individual_frames("images/Mobs/Slime1/Attack")
        self.death_frames = self.load_individual_frames("images/Mobs/Slime1/Death")
        self.take_hit_frames = self.load_individual_frames("images/Mobs/Slime1/Hurt")

        # Animation control
        self.current_frames = self.idle_frames
        self.frame_index = 0
        self.animation_speeds = {
            "idle": 0.03, "run": 0.05, "attack": 0.08, "hurt": 0.25, "death": 0.10
        }
        self.current_action = "idle"

        # Image and rect setup
        self.image = self.current_frames[self.frame_index]
        self.rect = self.image.get_rect(center=(x, y))

    # === Load Frames ===
    def load_individual_frames(self, folder_path):
        frames = []
        for filename in sorted(os.listdir(folder_path)):
            if filename.endswith(".png"):
                img = pygame.image.load(os.path.join(folder_path, filename)).convert_alpha()
                img = pygame.transform.scale(img, (20, 20))
                frames.append(img)
        return frames

    # === Animation Update ===
    def update_animation(self):
        speed = self.animation_speeds.get(self.current_action, 0.1)
        self.frame_index += speed
        if self.frame_index >= len(self.current_frames):
            if self.current_action == "death":
                self.frame_index = len(self.current_frames) - 1
                self.alive = False
            else:
                self.frame_index = 0
        self.image = self.current_frames[int(self.frame_index)]

    # === State Management ===
    def change_action(self, action_name):
        if self.current_action != action_name:
            self.current_action = action_name
            if action_name == "idle":
                self.current_frames = self.idle_frames
            elif action_name == "run":
                self.current_frames = self.run_frames
            elif action_name == "attack":
                self.current_frames = self.attack_frames
            elif action_name == "hurt":
                self.current_frames = self.take_hit_frames
            elif action_name == "death":
                self.current_frames = self.death_frames
            self.frame_index = 0

    # === Collision Check ===
    def move_and_collide(self):
        """Move slime smoothly and handle collisions with walls and doors."""
        # Save original position
        start_pos = self.pos.copy()

        # Move horizontally
        self.pos.x += self.vel.x
        self.rect.centerx = int(self.pos.x)

        for group in [self.walls, self.doors]:
            for sprite in group:
                rect = sprite if isinstance(sprite, pygame.Rect) else sprite.rect
                if self.rect.colliderect(rect):
                    if self.vel.x > 0:  # moving right
                        self.rect.right = rect.left
                    elif self.vel.x < 0:  # moving left
                        self.rect.left = rect.right
                    self.pos.x = self.rect.centerx  # sync position

        # Move vertically
        self.pos.y += self.vel.y
        self.rect.centery = int(self.pos.y)

        for group in [self.walls, self.doors]:
            for sprite in group:
                rect = sprite if isinstance(sprite, pygame.Rect) else sprite.rect
                if self.rect.colliderect(rect):
                    if self.vel.y > 0:  # moving down
                        self.rect.bottom = rect.top
                    elif self.vel.y < 0:  # moving up
                        self.rect.top = rect.bottom
                    self.pos.y = self.rect.centery  # sync position

    # === Chase and Attack ===
    def update_behavior(self):
        # --- If dead, play death animation ---
        if not self.alive:
            if self.frame_index < len(self.death_frames) - 1:
                self.frame_index += 0.1
            else:
                self.frame_index = len(self.death_frames) - 1
                self.image = self.death_frames[int(self.frame_index)]

                # Optional fade-out effect after 5s
                if hasattr(self, "death_fade_timer"):
                    self.death_fade_timer -= 16
                    if self.death_fade_timer <= 0 and self.alpha > 0:
                        self.alpha -= 2
                        self.image.set_alpha(self.alpha)
            return

        # --- Knockback logic ---
        if self.knockback_timer > 0:
            self.knockback_timer -= 16
            self.pos += self.vel
            self.vel *= 0.9
            self.rect.center = self.pos
            self.move_and_collide()
            if self.knockback_timer <= 0:
                self.vel.update(0, 0)
                self.change_action("idle")
            return

        # --- Hurt delay logic ---
        if self.hurt_timer > 0:
            self.hurt_timer -= 16
            self.vel.update(0, 0)
            if self.hurt_timer <= 0:
                # Resume chase if player still nearby
                player_pos = pygame.Vector2(self.player_ref.rect.center)
                if self.pos.distance_to(player_pos) <= self.detect_radius:
                    self.change_action("run")
            return

        # --- Normal chase/attack/idle AI ---
        player_pos = pygame.Vector2(self.player_ref.rect.center)
        distance = self.pos.distance_to(player_pos)
        now = pygame.time.get_ticks()

        if distance <= self.attack_radius:
            self.vel.update(0, 0)

            # Begin attack only if cooldown ready
            if not self.is_attacking and now - self.last_attack_time > self.attack_cooldown:
                self.is_attacking = True
                self.attack_started_at = now
                self.pending_attack = True
                self.last_attack_time = now
                self.change_action("attack")
                self.frame_index = 0  # reset animation properly

            # Wait until halfway through animation before dealing damage
            if self.pending_attack and now - self.attack_started_at >= self.attack_delay:
                if hasattr(self.player_ref, "take_damage"):
                    if self.pos.distance_to(player_pos) <= self.attack_radius:
                        self.player_ref.take_damage(10)
                        print("🗡️ Slime hit player!")
                self.pending_attack = False

            # Let attack animation finish fully before changing to "run"
            if self.is_attacking:
                if self.frame_index >= len(self.attack_frames) - 1:
                    self.is_attacking = False
                    self.change_action("run")

        elif distance <= self.detect_radius:
            direction = (player_pos - self.pos).normalize()
            self.vel = direction * self.speed
            self.change_action("run")
        else:
            self.vel.update(0, 0)
            self.change_action("idle")

        self.move_and_collide()

    def take_damage(self, damage, knockback_dir):
        if not self.alive:
            return

        self.health -= damage
        print(f"💥 Slime took {damage} damage! HP: {self.health}")

        # Play hurt animation immediately
        self.change_action("hurt")
        self.frame_index = 0

        # Apply knockback safely
        if knockback_dir.length_squared() > 0:
            self.vel = knockback_dir.normalize() * self.knockback_speed
        else:
            self.vel = pygame.Vector2(0, 0)

        self.knockback_timer = 200
        self.hurt_timer = 400  # short stun after hit

        # Check for death
        if self.health <= 0:
            self.health = 0
            self.change_action("death")
            self.death_started = pygame.time.get_ticks()
            self.alive = False
            self.is_dead = True
            print("☠️ Slime died!")

            # increment global kill stat
            import __main__
            __main__.slime_stats["killed"] += 1

    def draw_health_bar(self, surface, camera_offset, zoom):
        if self.health <= 0:
            return

        # --- Convert slime position to screen position ---
        # Apply zoom and offset so health bar stays locked to slime
        screen_x = int(self.rect.centerx * zoom - camera_offset.x)
        screen_y = int(self.rect.top * zoom - camera_offset.y)

        # --- Health bar dimensions (stay readable under zoom) ---
        bar_width = int(20 * zoom)
        bar_height = int(3 * zoom)
        fill_width = (self.health / 50) * bar_width  # assuming max HP = 50

        # --- Adjust vertical offset slightly to keep bar above slime head ---
        bar_y_offset = int(8 * zoom)  # control height of bar above slime

        outline_rect = pygame.Rect(
            screen_x - bar_width // 2,
            screen_y - bar_y_offset,
            bar_width,
            bar_height
        )
        fill_rect = pygame.Rect(outline_rect.x, outline_rect.y, fill_width, bar_height)

        # --- Draw health bar ---
        pygame.draw.rect(surface, (255, 0, 0), fill_rect)
        pygame.draw.rect(surface, (255, 255, 255), outline_rect, max(1, int(zoom)))

    def reset(self):
        """Reset slime to its initial state when level resets."""
        self.health = self.max_health
        self.is_dead = False
        self.attacking = False
        self.chasing = False
        self.vel = pygame.Vector2(0, 0)
        if hasattr(self, "spawn_point"):
            self.rect.topleft = self.spawn_point
        self.change_action("idle")

    # === Update ===
    def update(self):
        self.update_behavior()
        self.update_animation()


def spawn_slimes_from_tmx(tmx_data, player_ref, walls, doors, map_width, map_height):
    import __main__
    slimes = pygame.sprite.Group()
    slime_count = 0

    for obj in tmx_data.objects:
        if obj.name == "SlimeSpawn":
            slime = Slime(obj.x, obj.y, player_ref, walls, doors, map_width, map_height)
            slimes.add(slime)
            slime_count += 1

    # set original_spawned only the first time
    if __main__.slime_stats.get("original_spawned") is None:
        __main__.slime_stats["original_spawned"] = slime_count

    # always keep "spawned" equal to the original expected total
    __main__.slime_stats["spawned"] = __main__.slime_stats["original_spawned"]

    print(f"🎯 Total slimes successfully spawned: {slime_count}")
    return slimes

