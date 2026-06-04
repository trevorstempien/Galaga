import pygame
import random
import math
import sys
import os

pygame.init()

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

BLACK   = (0, 0, 0)
WHITE   = (255, 255, 255)
RED     = (255, 50, 50)
GREEN   = (0, 220, 0)
CYAN    = (0, 220, 255)
YELLOW  = (255, 230, 0)
MAGENTA = (255, 0, 200)
ORANGE  = (255, 160, 0)

# ── SPRITE PATHS ──────────────────────────────────────────────────────────────
# Drop PNG files into ~/PyCharmMiscProject/Galaga/Sprites/ then swap each
# None below for the matching filename string.  Leave as None to keep the
# built-in procedural graphics for that sprite.
_SPRITE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Sprites")

# Player ship
_PLAYER_PNG = None         # e.g.  os.path.join(_SPRITE_DIR, "player.png")

# Enemy sprites — one entry per enemy type
_ENEMY_PNGS = [
    None,   # type 0  Bee        e.g.  os.path.join(_SPRITE_DIR, "bee.png")
    None,   # type 1  Butterfly  e.g.  os.path.join(_SPRITE_DIR, "butterfly.png")
    None,   # type 2  Boss       e.g.  os.path.join(_SPRITE_DIR, "boss.png")
]

# Pixel size (width, height) each sprite is scaled to when drawn
_PLAYER_SPR_SIZE = (44, 44)
_ENEMY_SPR_SIZES = [
    (36, 36),   # bee
    (44, 44),   # butterfly
    (56, 56),   # boss
]
# ─────────────────────────────────────────────────────────────────────────────


def _load_sprite(path, size):
    """Return a scaled Surface from path, or None if path is None / load fails."""
    if path is None:
        return None
    try:
        img = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(img, size)
    except Exception:
        return None


# Loaded once at startup; None means fall back to procedural drawing
_player_spr = _load_sprite(_PLAYER_PNG, _PLAYER_SPR_SIZE)
_enemy_sprs = [_load_sprite(_ENEMY_PNGS[i], _ENEMY_SPR_SIZES[i]) for i in range(3)]


class Star:
    def __init__(self):
        self.reset(random.randint(0, SCREEN_HEIGHT))

    def reset(self, y=0):
        self.x = random.randint(0, SCREEN_WIDTH)
        self.y = y
        self.speed = random.uniform(0.4, 2.0)
        self.bright = random.randint(80, 220)

    def update(self):
        self.y += self.speed
        if self.y > SCREEN_HEIGHT:
            self.reset()

    def draw(self, surf):
        c = self.bright
        pygame.draw.circle(surf, (c, c, c), (int(self.x), int(self.y)), 1)


class Bullet:
    def __init__(self, x, y, vy, color=WHITE):
        self.x = x
        self.y = y
        self.vy = vy
        self.color = color
        self.active = True
        self.w, self.h = 3, 12

    def update(self):
        self.y += self.vy
        if self.y < -self.h or self.y > SCREEN_HEIGHT + self.h:
            self.active = False

    def draw(self, surf):
        pygame.draw.rect(surf, self.color, (int(self.x - self.w // 2), int(self.y), self.w, self.h))

    def rect(self):
        return pygame.Rect(int(self.x - self.w // 2), int(self.y), self.w, self.h)


class Particle:
    __slots__ = ('x', 'y', 'vx', 'vy', 'life', 'max_life', 'color')

    def __init__(self, x, y, color):
        self.x, self.y = float(x), float(y)
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(1.5, 5.5)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.max_life = random.randint(18, 35)
        self.life = self.max_life
        self.color = color

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.1
        self.life -= 1

    def draw(self, surf):
        alpha = self.life / self.max_life
        r, g, b = self.color
        c = (min(255, int(r * alpha)), min(255, int(g * alpha)), min(255, int(b * alpha)))
        pygame.draw.circle(surf, c, (int(self.x), int(self.y)), max(1, int(2 * alpha)))


class Explosion:
    def __init__(self, x, y, color):
        self.particles = [Particle(x, y, color) for _ in range(20)]

    def update(self):
        for p in self.particles:
            p.update()
        self.particles = [p for p in self.particles if p.life > 0]
        return bool(self.particles)

    def draw(self, surf):
        for p in self.particles:
            p.draw(surf)


class Player:
    def __init__(self):
        self.x = SCREEN_WIDTH // 2
        self.y = SCREEN_HEIGHT - 60
        self.speed = 6
        self.lives = 3
        self.shoot_cd = 0
        self.shoot_delay = 14
        self.inv = 0  # invincibility frames

    def update(self, keys):
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.x -= self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.x += self.speed
        self.x = max(22, min(SCREEN_WIDTH - 22, self.x))
        if self.shoot_cd > 0:
            self.shoot_cd -= 1
        if self.inv > 0:
            self.inv -= 1

    def shoot(self):
        if self.shoot_cd <= 0:
            self.shoot_cd = self.shoot_delay
            return Bullet(self.x, self.y - 18, -13, WHITE)
        return None

    def hit(self):
        if self.inv > 0:
            return False
        self.lives -= 1
        self.inv = 120
        return True

    def draw(self, surf):
        if self.inv > 0 and (self.inv // 5) % 2 == 1:
            return
        x, y = int(self.x), int(self.y)
        if _player_spr:
            w, h = _player_spr.get_size()
            surf.blit(_player_spr, (x - w // 2, y - h // 2))
        else:
            # Built-in procedural ship (used when _PLAYER_PNG is None)
            pygame.draw.polygon(surf, CYAN, [(x, y - 20), (x - 20, y + 14), (x + 20, y + 14)])
            pygame.draw.polygon(surf, WHITE, [(x, y - 14), (x - 7, y + 14), (x + 7, y + 14)])
            pygame.draw.circle(surf, (180, 240, 255), (x, y - 4), 5)
            pygame.draw.rect(surf, ORANGE, (x - 6, y + 13, 12, 6))

    def rect(self):
        return pygame.Rect(int(self.x) - 18, int(self.y) - 18, 36, 36)


# Enemy types: 0=bee, 1=butterfly, 2=boss
_ECOLORS = [YELLOW, MAGENTA, RED]
_ESIZES  = [18, 22, 28]
_ESCORES = [50, 80, 150]


def _draw_bee(surf, x, y, t, color):
    s = 9
    wa = int(math.sin(t * 0.18) * 4)
    pygame.draw.polygon(surf, color, [(x, y - s), (x + s, y + 2), (x, y + s), (x - s, y + 2)])
    pygame.draw.ellipse(surf, color, (x - s - 8, y - 4 + wa, 10, 6))
    pygame.draw.ellipse(surf, color, (x + s - 2, y - 4 + wa, 10, 6))
    pygame.draw.circle(surf, WHITE, (x, y - 2), 2)


def _draw_butterfly(surf, x, y, t, color):
    s = 11
    wa = int(math.sin(t * 0.15) * 5)
    inner = tuple(min(255, c + 70) for c in color)
    pygame.draw.ellipse(surf, color, (x - s - 8, y - s + wa, s + 8, s * 2))
    pygame.draw.ellipse(surf, color, (x, y - s + wa, s + 8, s * 2))
    pygame.draw.ellipse(surf, inner, (x - s - 2, y - s // 2 + wa, s, s))
    pygame.draw.ellipse(surf, inner, (x + 2, y - s // 2 + wa, s, s))
    pygame.draw.ellipse(surf, color, (x - 5, y - s, 10, s * 2))
    pygame.draw.circle(surf, WHITE, (x, y - s + 4), 2)


def _draw_boss(surf, x, y, t, color):
    s = 14
    wa = int(math.sin(t * 0.12) * 6)
    # wings
    pygame.draw.polygon(surf, color, [
        (x - 2, y - s // 2), (x - s - 8, y - s + wa), (x - s - 2, y + s // 2 + wa), (x - 2, y + s // 4)
    ])
    pygame.draw.polygon(surf, color, [
        (x + 2, y - s // 2), (x + s + 8, y - s + wa), (x + s + 2, y + s // 2 + wa), (x + 2, y + s // 4)
    ])
    # body
    pygame.draw.ellipse(surf, color, (x - 7, y - s, 14, s * 2))
    # markings
    inner = tuple(min(255, c + 60) for c in color)
    pygame.draw.ellipse(surf, inner, (x - 4, y - s + 4, 8, s))
    # eyes
    pygame.draw.circle(surf, RED, (x - 4, y - s // 3), 3)
    pygame.draw.circle(surf, RED, (x + 4, y - s // 3), 3)
    pygame.draw.circle(surf, WHITE, (x, y - s + 4), 2)


_DRAWERS = [_draw_bee, _draw_butterfly, _draw_boss]


class Enemy:
    def __init__(self, x, y, etype, home_x, home_y):
        self.x = float(x)
        self.y = float(y)
        self.home_x = float(home_x)
        self.home_y = float(home_y)
        self.etype = etype
        self.size = _ESIZES[etype]
        self.color = _ECOLORS[etype]
        self.score = _ESCORES[etype]
        self.active = True
        self.t = random.randint(0, 100)

        # Dive state
        self.diving = False
        self.returning = False
        self._path = []
        self._pidx = 0

    def start_dive(self, tx, ty):
        self.diving = True
        self.returning = False
        # Cubic bezier to target then off screen
        sx, sy = self.x, self.y
        cx1 = sx + random.randint(-120, 120)
        cy1 = sy + 180
        cx2 = tx + random.randint(-60, 60)
        cy2 = ty - 60
        path = []
        for i in range(61):
            t = i / 60
            bx = (1-t)**3*sx + 3*(1-t)**2*t*cx1 + 3*(1-t)*t**2*cx2 + t**3*tx
            by = (1-t)**3*sy + 3*(1-t)**2*t*cy1 + 3*(1-t)*t**2*cy2 + t**3*ty
            path.append((bx, by))
        # Continue down and off screen
        lx, ly = path[-1]
        for i in range(1, 40):
            path.append((lx + i * random.uniform(-2, 2), ly + i * 8))
        self._path = path
        self._pidx = 0

    def update(self, fx):
        self.t += 1
        if self.diving:
            if self._pidx < len(self._path):
                self.x, self.y = self._path[self._pidx]
                self._pidx += 1
            if self.y > SCREEN_HEIGHT + 40:
                # Reappear from top
                self.y = -40
                self.x = self.home_x + fx
                self.diving = False
                self.returning = True
        elif self.returning:
            tx = self.home_x + fx
            ty = self.home_y
            dx, dy = tx - self.x, ty - self.y
            dist = math.hypot(dx, dy)
            if dist < 4:
                self.x, self.y = tx, ty
                self.returning = False
            else:
                speed = 4.5
                self.x += dx / dist * speed
                self.y += dy / dist * speed
        else:
            self.x = self.home_x + fx
            self.y = self.home_y

    def draw(self, surf):
        spr = _enemy_sprs[self.etype]
        if spr:
            w, h = spr.get_size()
            surf.blit(spr, (int(self.x) - w // 2, int(self.y) - h // 2))
        else:
            # Built-in procedural enemy (used when the matching _ENEMY_PNGS entry is None)
            _DRAWERS[self.etype](surf, int(self.x), int(self.y), self.t, self.color)

    def rect(self):
        s = self.size // 2
        return pygame.Rect(int(self.x) - s, int(self.y) - s, self.size, self.size)

    def in_formation(self):
        return not self.diving and not self.returning


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("GALAGA")
        self.clock = pygame.time.Clock()
        self.font_xl  = pygame.font.Font(None, 80)
        self.font_lg  = pygame.font.Font(None, 52)
        self.font_md  = pygame.font.Font(None, 36)
        self.font_sm  = pygame.font.Font(None, 28)
        self.stars = [Star() for _ in range(120)]
        self.high_score = 0
        self.state = 'title'
        self._init_game()

    def _init_game(self):
        self.score = 0
        self.level = 1
        self.player = Player()
        self.p_bullets: list[Bullet] = []
        self.e_bullets: list[Bullet] = []
        self.explosions: list[Explosion] = []
        self.fx = 0.0
        self.fx_dir = 1
        self._spawn_enemies()
        self.e_shoot_cd = 80
        self.dive_cd = 160
        self.level_timer = 0

    def _spawn_enemies(self):
        self.enemies: list[Enemy] = []
        layout = [
            (2, 4,  55),
            (1, 8,  105),
            (1, 8,  150),
            (0, 10, 195),
            (0, 10, 240),
        ]
        for etype, count, oy in layout:
            spacing = 58
            total = (count - 1) * spacing
            sx = (SCREEN_WIDTH - total) // 2
            for i in range(count):
                x = sx + i * spacing
                self.enemies.append(Enemy(x, oy, etype, x, oy))

        spd_scale = 1 + (self.level - 1) * 0.25
        self.fx_speed = 1.4 * spd_scale
        self.fx_range = 75.0
        self.e_shoot_base = max(40, 80 - (self.level - 1) * 7)
        self.dive_base = max(80, 160 - (self.level - 1) * 12)
        self.max_divers = min(3, 1 + (self.level - 1) // 2)

    # ------------------------------------------------------------------ events

    def _events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if self.state == 'title' and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self.state = 'playing'
                    self._init_game()
                elif self.state == 'game_over' and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    self.state = 'title'
                elif self.state == 'playing' and event.key == pygame.K_ESCAPE:
                    self.state = 'title'
        return True

    # ------------------------------------------------------------------ update

    def _update_stars(self):
        for s in self.stars:
            s.update()

    def _update_game(self):
        keys = pygame.key.get_pressed()
        self.player.update(keys)

        if keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]:
            b = self.player.shoot()
            if b:
                self.p_bullets.append(b)

        for b in self.p_bullets:
            b.update()
        self.p_bullets = [b for b in self.p_bullets if b.active]

        for b in self.e_bullets:
            b.update()
        self.e_bullets = [b for b in self.e_bullets if b.active]

        # Formation oscillation
        if any(e.active and e.in_formation() for e in self.enemies):
            self.fx += self.fx_speed * self.fx_dir
            if abs(self.fx) >= self.fx_range:
                self.fx_dir *= -1

        for e in self.enemies:
            if e.active:
                e.update(self.fx)

        # Dive trigger
        self.dive_cd -= 1
        if self.dive_cd <= 0:
            self.dive_cd = self.dive_base
            self._trigger_dives()

        # Enemy shoot trigger
        self.e_shoot_cd -= 1
        if self.e_shoot_cd <= 0:
            self.e_shoot_cd = self.e_shoot_base
            self._enemy_shoot()

        # Player bullets vs enemies
        for b in self.p_bullets:
            if not b.active:
                continue
            for e in self.enemies:
                if e.active and b.rect().colliderect(e.rect()):
                    b.active = False
                    e.active = False
                    self.score += e.score * self.level
                    self.explosions.append(Explosion(e.x, e.y, e.color))
                    break

        # Enemy bullets and diving enemies vs player
        pr = self.player.rect()
        for b in self.e_bullets:
            if b.active and b.rect().colliderect(pr):
                b.active = False
                self._hit_player()
                break

        for e in self.enemies:
            if e.active and e.diving and e.rect().colliderect(pr):
                e.active = False
                self.explosions.append(Explosion(e.x, e.y, e.color))
                self._hit_player()

        self.explosions = [ex for ex in self.explosions if ex.update()]

        # Level clear?
        if not any(e.active for e in self.enemies):
            self.state = 'level_clear'
            self.level_timer = 150

    def _hit_player(self):
        if self.player.hit():
            self.explosions.append(Explosion(self.player.x, self.player.y, CYAN))
            if self.player.lives <= 0:
                self.high_score = max(self.high_score, self.score)
                self.state = 'game_over'

    def _trigger_dives(self):
        pool = [e for e in self.enemies if e.active and e.in_formation()]
        random.shuffle(pool)
        for e in pool[:self.max_divers]:
            e.start_dive(
                self.player.x + random.randint(-30, 30),
                self.player.y + random.randint(-10, 10)
            )

    def _enemy_shoot(self):
        pool = [e for e in self.enemies if e.active and e.in_formation()]
        if pool:
            e = random.choice(pool)
            spd = 5 + self.level * 0.4
            self.e_bullets.append(Bullet(e.x, e.y + e.size // 2, spd, RED))

    def _update_level_clear(self):
        self.level_timer -= 1
        if self.level_timer <= 0:
            self.level += 1
            self.p_bullets.clear()
            self.e_bullets.clear()
            self.fx = 0.0
            self._spawn_enemies()
            self.state = 'playing'

    def update(self):
        self._update_stars()
        if self.state == 'playing':
            self._update_game()
        elif self.state == 'level_clear':
            self._update_level_clear()

    # ------------------------------------------------------------------ draw

    def _draw_stars(self):
        for s in self.stars:
            s.draw(self.screen)

    def _draw_hud(self):
        self.screen.blit(self.font_md.render(f"SCORE  {self.score:06d}", True, WHITE), (10, 8))
        hi = self.font_md.render(f"BEST  {self.high_score:06d}", True, YELLOW)
        self.screen.blit(hi, hi.get_rect(centerx=SCREEN_WIDTH // 2, top=8))
        lv = self.font_md.render(f"LV {self.level}", True, CYAN)
        self.screen.blit(lv, (SCREEN_WIDTH - 80, 8))
        # Lives
        pygame.draw.line(self.screen, (40, 40, 80), (0, SCREEN_HEIGHT - 42), (SCREEN_WIDTH, SCREEN_HEIGHT - 42))
        for i in range(self.player.lives):
            bx = 16 + i * 34
            by = SCREEN_HEIGHT - 22
            pygame.draw.polygon(self.screen, CYAN, [(bx + 10, by - 12), (bx, by + 8), (bx + 20, by + 8)])

    def _draw_game(self):
        for e in self.enemies:
            if e.active:
                e.draw(self.screen)
        for b in self.p_bullets:
            b.draw(self.screen)
        for b in self.e_bullets:
            b.draw(self.screen)
        self.player.draw(self.screen)
        for ex in self.explosions:
            ex.draw(self.screen)
        self._draw_hud()

    def _draw_title(self):
        title = self.font_xl.render("GALAGA", True, YELLOW)
        self.screen.blit(title, title.get_rect(centerx=SCREEN_WIDTH // 2, centery=160))
        sub = self.font_md.render("BATTLE FOR THE GALAXY", True, WHITE)
        self.screen.blit(sub, sub.get_rect(centerx=SCREEN_WIDTH // 2, centery=230))

        # Show enemy types with point values
        tick = pygame.time.get_ticks()
        for i, (etype, pts, lbl) in enumerate([(2, "150 PTS", "BOSS"), (1, "80 PTS", "BUTTERFLY"), (0, "50 PTS", "BEE")]):
            ex = SCREEN_WIDTH // 2 - 180 + i * 180
            ey = 310
            dummy = Enemy(ex, ey, etype, ex, ey)
            dummy.t = tick // 16
            dummy.draw(self.screen)
            self.screen.blit(self.font_sm.render(pts, True, WHITE),
                             self.font_sm.render(pts, True, WHITE).get_rect(centerx=ex, top=ey + 28))

        controls = [
            "LEFT / RIGHT  or  A / D   –   Move",
            "SPACE  /  W  /  UP   –   Fire",
            "ESC   –   Quit to menu",
        ]
        for i, line in enumerate(controls):
            t = self.font_sm.render(line, True, (160, 160, 160))
            self.screen.blit(t, t.get_rect(centerx=SCREEN_WIDTH // 2, top=390 + i * 28))

        if (tick // 480) % 2 == 0:
            txt = self.font_lg.render("PRESS SPACE TO START", True, GREEN)
            self.screen.blit(txt, txt.get_rect(centerx=SCREEN_WIDTH // 2, centery=548))

    def _draw_overlay(self, alpha=140):
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, alpha))
        self.screen.blit(ov, (0, 0))

    def _draw_game_over(self):
        self._draw_overlay()
        go = self.font_xl.render("GAME OVER", True, RED)
        self.screen.blit(go, go.get_rect(centerx=SCREEN_WIDTH // 2, centery=230))
        sc = self.font_lg.render(f"SCORE  {self.score:06d}", True, WHITE)
        self.screen.blit(sc, sc.get_rect(centerx=SCREEN_WIDTH // 2, centery=310))
        if self.score and self.score >= self.high_score:
            hi = self.font_md.render("NEW HIGH SCORE!", True, YELLOW)
            self.screen.blit(hi, hi.get_rect(centerx=SCREEN_WIDTH // 2, centery=365))
        if (pygame.time.get_ticks() // 480) % 2 == 0:
            cont = self.font_sm.render("PRESS SPACE TO CONTINUE", True, WHITE)
            self.screen.blit(cont, cont.get_rect(centerx=SCREEN_WIDTH // 2, centery=430))

    def _draw_level_clear(self):
        self._draw_overlay(100)
        txt = self.font_lg.render(f"STAGE {self.level} CLEAR!", True, GREEN)
        self.screen.blit(txt, txt.get_rect(centerx=SCREEN_WIDTH // 2, centery=SCREEN_HEIGHT // 2))

    def draw(self):
        self.screen.fill(BLACK)
        self._draw_stars()
        if self.state == 'title':
            self._draw_title()
        elif self.state in ('playing', 'level_clear', 'game_over'):
            self._draw_game()
            if self.state == 'level_clear':
                self._draw_level_clear()
            elif self.state == 'game_over':
                self._draw_game_over()
        pygame.display.flip()

    # ------------------------------------------------------------------ main loop

    def run(self):
        while True:
            if not self._events():
                break
            self.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()