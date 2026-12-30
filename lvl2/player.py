import pygame
import os


# --- FUNCTIONS (only define them) ---
def load_action_frames(base_folder, action_name, scale=0.5):
    action_path = os.path.join(base_folder, action_name)
    files = sorted([f for f in os.listdir(action_path) if f.endswith(".png")],
                   key=lambda x: int(os.path.splitext(x)[0]))
    frames = []
    for f in files:
        img = pygame.image.load(os.path.join(action_path, f)).convert_alpha()
        if scale != 1.0:
            w = int(img.get_width() * scale)
            h = int(img.get_height() * scale)
            img = pygame.transform.scale(img, (w, h))
        frames.append(img)
    return frames


def flip_frames(frames, shift_x=0):
    new_frames = []
    for f in frames:
        flipped = pygame.transform.flip(f, True, False)
        shifted = pygame.Surface((f.get_width(), f.get_height()), pygame.SRCALPHA)
        shifted.blit(flipped, (shift_x, 0))
        new_frames.append(shifted)
    return new_frames


# --- PLAYER CLASS ---
class Player(pygame.sprite.Sprite):
    def __init__(self, idle_r, idle_l, walk_r, walk_l, run_r, run_l, attack_r, attack_l, hurt_r, hurt_l, dead_r, dead_l,
                 game_over_ref,
                 walls=None, doors=None, map_w=0, map_h=0, get_traps_func=None):
        super().__init__()
        self.idle_frames_right = idle_r
        self.idle_frames_left = idle_l
        self.walk_frames_right = walk_r
        self.walk_frames_left = walk_l
        self.run_frames_right = run_r
        self.run_frames_left = run_l
        self.attack_frames_right = attack_r
        self.attack_frames_left = attack_l
        self.hurt_frames_right = hurt_r
        self.hurt_frames_left = hurt_l
        self.dead_frames_right = dead_r
        self.dead_frames_left = dead_l

        self.image = self.idle_frames_right[0]
        self.rect = self.image.get_rect(bottomleft=(190, 896))
        self.state = "idle"
        self.prev_state = "idle"
        self.facing_right = True
        self.frame_index = 0
        self.animation_speeds = {
            "idle": 0.05,
            "walk": 0.08,
            "run": 0.08,
            "attack": 0.15,
            "hurt": 0.12,
            "dead": 0.05
        }

        self.base_speed = 0.7
        self.run_speed = 1.2
        self.speed = self.base_speed
        self._move_accumulator_x = 0.0
        self._move_accumulator_y = 0.0
        self.speed = self.base_speed
        self.max_health = 100
        self.health = self.max_health
        self.rage = 0
        self.vision = 1.0

        self.wall_rects = walls if walls else []
        self.door_rects = doors if doors else []
        self.map_width = map_w
        self.map_height = map_h
        self.get_active_trap_rects = get_traps_func
        self.game_over_ref = game_over_ref

        self.attacking = False
        self.current_attack_rect = None
        self.attack_radius = 20
        self.hit_targets = set()

        # Damage system
        self.invulnerable = False
        self.invulnerability_timer = 0
        self.invulnerability_duration = 1000  # 1 second of invulnerability after being hit
        self.damage_flash = False
        self.flash_timer = 0

        # Animation states
        self.hurt_animation = False
        self.hurt_animation_timer = 0
        self.hurt_animation_duration = 300  # ms
        self.dead_animation = False
        self.dead_animation_complete = False

        # Visual feedback for damage
        self.hit_effect_timer = 0
        self.hit_effect_duration = 200  # ms

        # Chest rewards
        self.damage_multiplier = 1.0  # Default no multiplier
        self.speed_multiplier = 1.0  # Default no multiplier
        self.vision_multiplier = 1.0  # Default no multiplier
        self.effect_timer = 0  # Timer for temporary effects

        self.attack_sound = pygame.mixer.Sound("audio/attack.mp3")
        self.hurt_sound = pygame.mixer.Sound("audio/hurt.mp3")
        self.death_sound = pygame.mixer.Sound("audio/dead.mp3")

        # Set volume levels (adjust as needed)
        self.attack_sound.set_volume(0.3)
        self.hurt_sound.set_volume(0.5)
        self.death_sound.set_volume(0.5)

    # --- Input & Movement ---
    def handle_input(self):
        # Don't process input if dead or in hurt animation
        if self.dead_animation or self.hurt_animation or self.attacking:
            return False, False

        keys = pygame.key.get_pressed()
        dx, dy = 0, 0
        moving = False
        running = False

        if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]:
            running = True

        # Apply speed multiplier from chest rewards
        current_base_speed = self.base_speed * self.speed_multiplier
        current_run_speed = self.run_speed * self.speed_multiplier
        speed = current_run_speed if running else current_base_speed

        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx -= 1
            self.facing_right = False
            moving = True
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx += 1
            self.facing_right = True
            moving = True
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy -= 1
            moving = True
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy += 1
            moving = True

        # Normalize diagonal movement
        if dx and dy:
            dx *= 0.7071
            dy *= 0.7071

        # Apply speed and accumulate fractional movement
        self._move_accumulator_x += dx * speed
        self._move_accumulator_y += dy * speed

        # Convert accumulated movement to integers
        move_x = int(self._move_accumulator_x)
        move_y = int(self._move_accumulator_y)

        # Keep the fractional part for next frame
        self._move_accumulator_x -= move_x
        self._move_accumulator_y -= move_y

        if move_x != 0:
            self.move_axis(move_x, "x")
        if move_y != 0:
            self.move_axis(move_y, "y")

        self.stay_in_bounds()
        return moving, running

    def move_axis(self, amount, axis):
        if amount == 0:
            return

        # Store original position for collision recovery
        original_x = self.rect.x
        original_y = self.rect.y

        # Move the full amount at once (convert to int to avoid teleportation)
        if axis == "x":
            self.rect.x += int(amount)  # Convert to int to prevent teleportation
        else:
            self.rect.y += int(amount)  # Convert to int to prevent teleportation

        # Check collision and resolve
        if self.check_collision(axis):
            # If collision occurred, revert to original position
            if axis == "x":
                self.rect.x = original_x
            else:
                self.rect.y = original_y
            return False
        return True

    def check_collision(self, axis):
        for wall in self.wall_rects + self.door_rects:
            if self.rect.colliderect(wall):
                if axis == "x":
                    if self.rect.centerx < wall.centerx:
                        self.rect.right = wall.left
                    else:
                        self.rect.left = wall.right
                else:
                    if self.rect.centery < wall.centery:
                        self.rect.bottom = wall.top
                    else:
                        self.rect.top = wall.bottom
                return True
        return False

    def stay_in_bounds(self):
        self.rect.left = max(0, self.rect.left)
        self.rect.right = min(self.map_width, self.rect.right)
        self.rect.top = max(0, self.rect.top)
        self.rect.bottom = min(self.map_height, self.rect.bottom)

    # --- Stats Methods ---
    def heal(self, amount):
        self.health = min(self.max_health, self.health + amount)
        print(f"💛 Healed {amount}, Health: {self.health}")

    def increase_rage(self, amount):
        self.rage += amount
        print(f"🔥 Rage +{amount}, Total: {self.rage}")

    def boost_speed(self, multiplier):
        self.speed = self.base_speed * multiplier
        print(f"⚡ Speed boosted to {self.speed}")

    def improve_vision(self, multiplier):
        self.vision *= multiplier
        print(f"👁 Vision x{self.vision}")

    def reset_speed(self):
        self.speed = self.base_speed

    def reset_vision(self):
        self.vision = 1.0

    def reset_position(self):
        self.rect.bottomleft = (190, 896)

    def take_damage(self, damage_amount):
        """Handle player taking damage with invulnerability frames and hurt animation"""
        if not self.invulnerable and not self.game_over_ref["game_over"] and not self.dead_animation:
            self.health -= damage_amount
            self.invulnerable = True
            self.invulnerability_timer = 0
            self.damage_flash = True
            self.flash_timer = 0
            self.hit_effect_timer = self.hit_effect_duration

            # Start hurt animation
            self.hurt_animation = True
            self.hurt_animation_timer = 0
            self.frame_index = 0  # Reset animation frame

            # Play hurt sound
            if self.hurt_sound:
                self.hurt_sound.play()

            print(f"💔 Player took {damage_amount} damage! Health: {self.health}/{self.max_health}")

            # Check for death
            if self.health <= 0:
                self.health = 0
                self.start_death_animation()
                return True

            return True
        return False

    def start_death_animation(self):
        """Start the death animation sequence"""
        self.dead_animation = True
        self.dead_animation_complete = False
        self.frame_index = 0
        # Play death sound
        if self.death_sound:
            self.death_sound.play()

        print("💀 Player died! Starting death animation...")

    def update_damage_state(self, dt):
        """Update invulnerability and visual effects"""
        if self.invulnerable:
            self.invulnerability_timer += dt
            if self.invulnerability_timer >= self.invulnerability_duration:
                self.invulnerable = False
                self.damage_flash = False

        # Handle damage flash effect
        if self.damage_flash:
            self.flash_timer += dt
            # Flash every 100ms
            if self.flash_timer >= 100:
                self.flash_timer = 0

        # Handle hit effect timer
        if self.hit_effect_timer > 0:
            self.hit_effect_timer -= dt

        # Update hurt animation
        if self.hurt_animation:
            self.hurt_animation_timer += dt
            if self.hurt_animation_timer >= self.hurt_animation_duration:
                self.hurt_animation = False
                # Return to idle state after hurt animation
                self.state = "idle"
                self.frame_index = 0

        # Update dead animation
        if self.dead_animation and not self.dead_animation_complete:
            self.frame_index += self.animation_speeds["dead"]
            if int(self.frame_index) >= len(self.dead_frames_right if self.facing_right else self.dead_frames_left):
                self.dead_animation_complete = True
                self.game_over_ref["game_over"] = True
                self.game_over_ref["timer"] = pygame.time.get_ticks()
                print("💀 Death animation complete!")

    def draw_with_effects(self, surface):
        """Draw player with damage effects applied"""
        if self.damage_flash and (self.invulnerability_timer // 100) % 2 == 0:
            # Create a red-tinted version of the sprite
            tinted_image = self.image.copy()
            tint_surface = pygame.Surface(self.image.get_size(), pygame.SRCALPHA)
            tint_surface.fill((255, 0, 0, 80))  # Red tint with alpha
            tinted_image.blit(tint_surface, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
            surface.blit(tinted_image, self.rect)
        else:
            surface.blit(self.image, self.rect)

    def update(self, dt=16):
        # Update damage state and effects first
        self.update_damage_state(dt)

        # Handle dead animation (highest priority)
        if self.dead_animation:
            self.handle_dead_animation()
            return

        # Handle hurt animation
        if self.hurt_animation:
            self.handle_hurt_animation(dt)
            return

        # Handle attack animation
        if self.attacking:
            self.handle_attack_animation(dt)
            return

        # Normal movement and state handling
        self.handle_normal_animation(dt)

    def handle_dead_animation(self):
        """Handle death animation sequence"""
        frames = self.dead_frames_right if self.facing_right else self.dead_frames_left

        if not self.dead_animation_complete:
            # Advance animation
            self.frame_index += self.animation_speeds["dead"]

            # Check if animation is complete
            if int(self.frame_index) >= len(frames):
                self.dead_animation_complete = True
                self.frame_index = len(frames) - 1  # Stay on last frame
                self.game_over_ref["game_over"] = True
                self.game_over_ref["timer"] = pygame.time.get_ticks()

            self.image = frames[int(self.frame_index)]
        else:
            # Stay on the last frame after animation completes
            self.image = frames[-1]

    def handle_hurt_animation(self, dt):
        """Handle hurt animation sequence"""
        frames = self.hurt_frames_right if self.facing_right else self.hurt_frames_left

        # Update animation
        self.frame_index += self.animation_speeds["hurt"]

        # Loop or complete the hurt animation
        if int(self.frame_index) >= len(frames):
            self.hurt_animation = False
            self.frame_index = 0
            # Return to idle state after hurt animation
            self.state = "idle"
            self.image = self.idle_frames_right[0] if self.facing_right else self.idle_frames_left[0]
        else:
            self.image = frames[int(self.frame_index)]

    def handle_attack_animation(self, dt):
        """Handle attack animation sequence with fixed positioning"""
        frames = self.attack_frames_right if self.facing_right else self.attack_frames_left

        # Store the actual game position separately from the animation rect
        if not hasattr(self, 'attack_start_pos'):
            self.attack_start_pos = (self.rect.centerx, self.rect.centery)

        # Update animation
        self.frame_index += self.animation_speeds["attack"]

        # Check if attack animation is complete
        if int(self.frame_index) >= len(frames):
            self.attacking = False
            self.frame_index = 0
            self.current_attack_rect = None
            # Clear hit targets - use clear() for sets
            self.hit_targets.clear()  # FIXED: Use clear() instead of treating as list
            self.state = "idle"
            self.image = self.idle_frames_right[0] if self.facing_right else self.idle_frames_left[0]
            # Return to using the actual position for the rect
            self.rect = self.image.get_rect(center=self.attack_start_pos)
            del self.attack_start_pos
        else:
            self.image = frames[int(self.frame_index)]
            # Use the stored position for animation, not for hitbox calculation
            self.rect = self.image.get_rect(center=self.attack_start_pos)

            # Create attack hitbox during specific frames
            attack_frame_start = 2
            attack_frame_end = 4
            current_frame = int(self.frame_index)

            if attack_frame_start <= current_frame <= attack_frame_end:
                self._create_attack_hitbox()
            else:
                self.current_attack_rect = None

    def _create_attack_hitbox(self):
        """Simple attack hitbox - attacks all around player"""
        attack_range = 30  # How far the attack reaches

        player_x, player_y = self.attack_start_pos

        # Create a circular hitbox around the player
        self.current_attack_rect = pygame.Rect(
            player_x - attack_range // 2,  # Center on player
            player_y - attack_range // 2,  # Center on player
            attack_range,
            attack_range
        )

    def update_attack(self, slimes):
        """Check for damage during attack frames - simple version"""
        if not self.attacking or not self.current_attack_rect:
            return

        base_damage = 10
        actual_damage = base_damage * self.damage_multiplier

        # Simple damage to all slimes in range
        hits = 0
        for slime in slimes:
            if (slime not in self.hit_targets and
                    self.current_attack_rect.colliderect(slime.rect)):
                print(f"🎯 Hit slime at {slime.rect.center}!")
                hits += 1

                # Simple knockback away from player
                knockback_dir = pygame.Vector2(
                    slime.rect.centerx - self.attack_start_pos[0],
                    slime.rect.centery - self.attack_start_pos[1]
                )
                slime.take_damage(actual_damage, knockback_dir)
                self.hit_targets.add(slime)

        if hits > 0:
            print(f"✅ Hit {hits} slimes!")

    def handle_normal_animation(self, dt):
        """Handle normal movement animations (idle, walk, run)"""
        moving, running = self.handle_input()

        # Determine state based on movement
        if running and moving:
            self.state = "run"
        elif moving:
            self.state = "walk"
        else:
            self.state = "idle"

        # Select appropriate frames
        frames = {
            "idle": self.idle_frames_right if self.facing_right else self.idle_frames_left,
            "walk": self.walk_frames_right if self.facing_right else self.walk_frames_left,
            "run": self.run_frames_right if self.facing_right else self.run_frames_left,
        }[self.state]

        # Reset frame index if state changed
        if self.state != self.prev_state:
            self.frame_index = 0
            self.prev_state = self.state

        # Update animation
        self.frame_index += self.animation_speeds[self.state]
        self.frame_index %= len(frames)
        self.image = frames[int(self.frame_index)]

        # Check for trap collisions
        if self.get_active_trap_rects and not self.dead_animation:
            for trap in self.get_active_trap_rects():
                if self.rect.colliderect(trap) and not self.game_over_ref["game_over"]:
                    print("💀 You died (trap)!")
                    self.start_death_animation()

    def attack(self):
        """Start attack animation"""
        if self.attacking or self.health <= 0 or self.hurt_animation or self.dead_animation:
            return None

        self.attacking = True
        self.frame_index = 0
        self.hit_targets = set()  # Initialize as set for efficient lookups

        # Play attack sound
        if self.attack_sound:
            self.attack_sound.play()
        return True  # Return True to indicate attack started

    def update_attack(self, slimes):
        """Check for damage during attack frames - called from main game loop"""
        if not self.attacking or not self.current_attack_rect:
            return

        # Calculate damage with multiplier
        base_damage = 10
        actual_damage = base_damage * self.damage_multiplier


        # Apply damage to slimes in attack range
        for i, slime in enumerate(slimes):
            collision = self.current_attack_rect.colliderect(slime.rect)
            already_hit = slime in self.hit_targets

            if not already_hit and collision:
                knockback_dir = pygame.Vector2(
                    slime.rect.centerx - self.attack_start_pos[0],
                    slime.rect.centery - self.attack_start_pos[1]
                )
                slime.take_damage(actual_damage, knockback_dir)
                self.hit_targets.add(slime)

    def get_total_vision(self):
        """Calculate total vision including multiplier"""
        return self.vision * self.vision_multiplier

    def reset_health(self):
        """Reset player health to maximum"""
        self.health = self.max_health

    def reset_upgrades(self):
        """Reset all player states, animations, and upgrades"""
        # Reset multipliers
        self.damage_multiplier = 1.0
        self.speed_multiplier = 1.0
        self.vision_multiplier = 1.0

        # Reset base stats
        self.speed = self.base_speed
        self.vision = 1.0
        self.rage = 0

        # Fully reset animation and combat flags
        self.dead_animation = False
        self.dead_animation_complete = False
        self.hurt_animation = False
        self.attacking = False
        self.invulnerable = False
        self.damage_flash = False
        self.frame_index = 0
        self.state = "idle"
        self.prev_state = "idle"
        self.image = self.idle_frames_right[0] if self.facing_right else self.idle_frames_left[0]

        # Reset attack-related
        self.current_attack_rect = None
        self.hit_targets.clear()

        print("✅ Player fully reset to idle and ready to move again")

    def apply_chest_reward(self, reward_index):
        """Apply the effect of the chest reward to the player."""
        if reward_index is None:
            return

        if reward_index == 0:  # Heal
            self.heal(50)
            print("🎯 Chest Reward: Player healed +50 HP!")

        elif reward_index == 1:  # Rage / Damage boost
            self.damage_multiplier = 1.5  # Increase damage by 50%
            print("🎯 Chest Reward: Player damage increased ")

        elif reward_index == 2:  # Speed boost
            self.speed_multiplier = 1.5  # Increase movement speed
            print("🎯 Chest Reward: Player speed increased ")

        elif reward_index == 3:  # Vision boost
            self.vision_multiplier = 1.5  # Increase vision
            print("🎯 Chest Reward: Player vision improved ")