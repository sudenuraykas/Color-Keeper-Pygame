import pygame
import random
import sys

pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 960, 540
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Color Keeper - Storybook Venture")
clock = pygame.time.Clock()

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
CREAM = (255, 248, 220)
TARGET_COLORS = {
    "BLUE": (65, 175, 255),
    "RED": (255, 85, 85),
    "YELLOW": (255, 225, 75),
}

title_font = pygame.font.SysFont("courier", 58, bold=True)
font = pygame.font.SysFont("courier", 26, bold=True)
small_font = pygame.font.SysFont("courier", 20, bold=True)
pop_font = pygame.font.SysFont("courier", 22, bold=True)


# --- HELPER FUNCTIONS ---
def load_image(name, size=None):
    try:
        img = pygame.image.load(name).convert_alpha()
        if size:
            img = pygame.transform.scale(img, size)
        return img
    except Exception:
        return None


def load_sound(base_name):
    for ext in (".wav", ".mp3", ".ogg"):
        try:
            return pygame.mixer.Sound(base_name + ext)
        except Exception:
            continue
    return None


def crop_grid(sheet, col, row, cell_w, cell_h, out_size):
    if sheet is None:
        return None
    rect = pygame.Rect(col * cell_w, row * cell_h, cell_w, cell_h)
    if rect.right <= sheet.get_width() and rect.bottom <= sheet.get_height():
        sub = sheet.subsurface(rect).copy()
        return pygame.transform.scale(sub, out_size)
    return None


def colorize_orb(base_img, tint_rgb):
    if base_img is None:
        return None
    colored = base_img.copy()
    tinted = pygame.Surface(base_img.get_size(), pygame.SRCALPHA)
    tinted.fill((*tint_rgb, 255))
    colored.blit(tinted, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return colored


# --- AUDIO ---
catch_sound = load_sound("catch")
bomb_sound = load_sound("bomb")

if catch_sound:
    catch_sound.set_volume(0.6)
if bomb_sound:
    bomb_sound.set_volume(0.5)

for ext in (".mp3", ".wav", ".ogg"):
    try:
        pygame.mixer.music.load("bg_music" + ext)
        pygame.mixer.music.set_volume(0.25)
        pygame.mixer.music.play(-1)
        break
    except Exception:
        continue


# --- ASSETS ---
bg_raw = load_image("forest_background.png", (WIDTH, HEIGHT))
player_img = load_image("player.png", (160, 180))

orb_sheet = load_image("orb.png")
if orb_sheet:
    orb_w = orb_sheet.get_width() // 8
    orb_h = orb_sheet.get_height()
    orb_blue_base = crop_grid(orb_sheet, 5, 0, orb_w, orb_h, (46, 46))
else:
    orb_blue_base = None

orb_images = {
    "BLUE": orb_blue_base,
    "RED": colorize_orb(orb_blue_base, (255, 75, 75)),
    "YELLOW": colorize_orb(orb_blue_base, (255, 225, 65)),
}

icon_sheet = load_image("heart_star_bomb_icon.png")
if icon_sheet:
    iw = icon_sheet.get_width() // 8
    ih = icon_sheet.get_height() // 5
    heart_full_img = crop_grid(icon_sheet, 6, 1, iw, ih, (36, 36))
    heart_empty_img = crop_grid(icon_sheet, 0, 2, iw, ih, (36, 36))
    bomb_img = crop_grid(icon_sheet, 0, 4, iw, ih, (50, 50))
    star_img = crop_grid(icon_sheet, 6, 4, iw, ih, (48, 48))
else:
    heart_full_img = heart_empty_img = bomb_img = star_img = None

orb_images["TRAP"] = bomb_img


# --- UI HELPERS ---
def draw_button(text, rect):
    mouse_pos = pygame.mouse.get_pos()
    is_hover = rect.collidepoint(mouse_pos)

    if "PLAY" in text and "HOW" not in text:
        main_col = (88, 195, 75) if is_hover else (62, 165, 58)
        top_col = (145, 230, 120)
        shadow_col = (36, 98, 34)
    elif "SCORES" in text or "MAIN" in text:
        main_col = (240, 150, 55) if is_hover else (215, 120, 38)
        top_col = (255, 195, 110)
        shadow_col = (128, 65, 18)
    else:
        main_col = (168, 110, 62) if is_hover else (138, 86, 46)
        top_col = (205, 148, 92)
        shadow_col = (74, 44, 22)

    shadow_rect = pygame.Rect(rect.x, rect.y + 5, rect.width, rect.height)
    pygame.draw.rect(screen, (30, 18, 10), shadow_rect, border_radius=12)

    body_rect = pygame.Rect(rect.x, rect.y + (2 if is_hover else 0), rect.width, rect.height)
    pygame.draw.rect(screen, main_col, body_rect, border_radius=12)

    highlight = pygame.Rect(body_rect.x + 8, body_rect.y + 4, body_rect.width - 16, 10)
    pygame.draw.rect(screen, top_col, highlight, border_radius=6)

    pygame.draw.rect(screen, shadow_col, body_rect, 4, border_radius=12)

    label = font.render(text, True, WHITE)
    shadow = font.render(text, True, (25, 15, 8))
    text_rect = label.get_rect(center=body_rect.center)
    screen.blit(shadow, (text_rect.x + 2, text_rect.y + 2))
    screen.blit(label, text_rect)


def draw_panel(rect):
    panel_surf = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    pygame.draw.rect(panel_surf, (48, 30, 16, 225), (0, 0, rect.width, rect.height), border_radius=16)
    screen.blit(panel_surf, rect.topleft)
    pygame.draw.rect(screen, (220, 172, 100), rect, 4, border_radius=16)


# --- CLASSES ---
class FloatingText:
    def __init__(self, text, x, y, color):
        self.text = text
        self.x = x
        self.y = y
        self.color = color
        self.life = 45

    def update(self):
        self.y -= 1.2
        self.life -= 1

    def draw(self):
        lbl = pop_font.render(self.text, True, self.color)
        shd = pop_font.render(self.text, True, BLACK)
        screen.blit(shd, (self.x + 2, self.y + 2))
        screen.blit(lbl, (self.x, self.y))


class Player:
    def __init__(self):
        self.width = 160
        self.height = 180
        self.x = WIDTH // 2 - self.width // 2
        self.y = HEIGHT - self.height - 5
        self.speed = 7.5

    def move(self, keys):
        if (keys[pygame.K_LEFT] or keys[pygame.K_a]) and self.x > -10:
            self.x -= self.speed
        if (keys[pygame.K_RIGHT] or keys[pygame.K_d]) and self.x < WIDTH - self.width + 10:
            self.x += self.speed

    def get_rect(self):
        return pygame.Rect(self.x + 32, self.y + 42, self.width - 64, self.height - 52)

    def draw(self):
        if player_img:
            screen.blit(player_img, (self.x, self.y))
        else:
            pygame.draw.rect(screen, (200, 140, 80), (self.x + 30, self.y + 30, 100, 120), border_radius=12)


class Orb:
    def __init__(self, color_type, speed):
        self.color_type = color_type
        self.radius = 23
        self.x = random.randint(45, WIDTH - 45)
        self.y = 55
        self.speed = speed

    def update(self):
        self.y += self.speed

    def get_rect(self):
        return pygame.Rect(self.x - 19, self.y - 19, 38, 38)

    def draw(self):
        img = orb_images.get(self.color_type)
        if img:
            screen.blit(img, (self.x - img.get_width() // 2, self.y - img.get_height() // 2))
        else:
            c = (80, 0, 120) if self.color_type == "TRAP" else TARGET_COLORS.get(self.color_type, WHITE)
            pygame.draw.circle(screen, c, (int(self.x), int(self.y)), self.radius)


class ScoreManager:
    def __init__(self):
        self.score = 0
        self.file_name = "scores.txt"
        self.high_scores = self.load_scores()

    def load_scores(self):
        try:
            with open(self.file_name, "r") as f:
                scores = [int(line.strip()) for line in f if line.strip().isdigit()]
            scores.sort(reverse=True)
            return scores[:5]
        except FileNotFoundError:
            return []

    def add_points(self, amount):
        self.score += amount

    def save_score(self):
        if self.score > 0:
            self.high_scores.append(self.score)
            self.high_scores.sort(reverse=True)
            self.high_scores = self.high_scores[:5]
            with open(self.file_name, "w") as f:
                for sc in self.high_scores:
                    f.write(f"{sc}\n")

    def reset(self):
        self.score = 0


class Game:
    def __init__(self):
        self.state = "MENU"
        self.player = Player()
        self.score_manager = ScoreManager()
        self.orbs = []
        self.popups = []
        self.lives = 3
        self.level = 1
        self.max_level = 5
        self.target_color = "BLUE"
        self.spawn_timer = 0
        self.level_goal = 60

        btn_x = WIDTH // 2 - 40
        self.btn_play = pygame.Rect(btn_x, 210, 260, 62)
        self.btn_how = pygame.Rect(btn_x, 290, 260, 62)
        self.btn_scores = pygame.Rect(btn_x, 370, 260, 62)
        self.btn_back = pygame.Rect(WIDTH // 2 - 125, 415, 250, 56)

    def start_game(self):
        self.player = Player()
        self.score_manager.reset()
        self.orbs.clear()
        self.popups.clear()
        self.lives = 3
        self.level = 1
        self.level_goal = 60
        self.target_color = random.choice(["BLUE", "RED", "YELLOW"])
        self.spawn_timer = 0
        self.state = "PLAYING"

    def next_level(self):
        self.level += 1
        self.level_goal = self.score_manager.score + 70
        self.orbs.clear()
        self.popups.clear()
        self.target_color = random.choice(["BLUE", "RED", "YELLOW"])
        self.state = "PLAYING"

    def spawn_orb(self):
        chance = random.random()
        if chance < 0.22:
            c_type = "TRAP"
        elif chance < 0.62:
            c_type = self.target_color
        else:
            c_type = random.choice(["BLUE", "RED", "YELLOW"])

        speed = 3.2 + (self.level * 0.4) + random.uniform(0, 1.1)
        self.orbs.append(Orb(c_type, speed))

    def update(self):
        if self.state != "PLAYING":
            return

        keys = pygame.key.get_pressed()
        self.player.move(keys)

        self.spawn_timer += 1
        spawn_rate = max(24, 50 - self.level * 4)
        if self.spawn_timer >= spawn_rate:
            self.spawn_orb()
            self.spawn_timer = 0

        player_rect = self.player.get_rect()
        for orb in self.orbs[:]:
            orb.update()
            if orb.y > HEIGHT + 40:
                self.orbs.remove(orb)
            elif player_rect.colliderect(orb.get_rect()):
                if orb.color_type == "TRAP":
                    if bomb_sound:
                        bomb_sound.play()
                    self.lives -= 1
                    self.popups.append(FloatingText("-1 LIFE!", orb.x - 36, orb.y, (255, 80, 80)))
                    if self.lives <= 0:
                        self.score_manager.save_score()
                        self.state = "GAME_OVER"
                elif orb.color_type == self.target_color:
                    if catch_sound:
                        catch_sound.play()
                    self.score_manager.add_points(10)
                    self.popups.append(FloatingText("+10", orb.x - 16, orb.y, (120, 255, 120)))
                else:
                    if catch_sound:
                        catch_sound.play()
                    self.score_manager.add_points(2)
                    self.popups.append(FloatingText("+2", orb.x - 12, orb.y, WHITE))
                self.orbs.remove(orb)

        for pop in self.popups[:]:
            pop.update()
            if pop.life <= 0:
                self.popups.remove(pop)

        if self.score_manager.score >= self.level_goal and self.state == "PLAYING":
            if self.level >= self.max_level:
                self.score_manager.save_score()
                self.state = "VICTORY"
            else:
                self.state = "LEVEL_COMPLETE"

    def draw_bg(self):
        if bg_raw:
            screen.blit(bg_raw, (0, 0))
        else:
            screen.fill((70, 150, 75))

    def draw(self):
        self.draw_bg()

        if self.state == "MENU":
            banner = pygame.Surface((WIDTH, 122), pygame.SRCALPHA)
            banner.fill((18, 32, 16, 155))
            screen.blit(banner, (0, 24))

            title_text = title_font.render("COLOR KEEPER", True, (255, 228, 88))
            tx = WIDTH // 2 - title_text.get_width() // 2
            ty = 40
            for dx, dy in [(-3, 0), (3, 0), (0, -3), (0, 3), (4, 5)]:
                outline = title_font.render("COLOR KEEPER", True, (35, 20, 10))
                screen.blit(outline, (tx + dx, ty + dy))
            screen.blit(title_text, (tx, ty))

            sub = small_font.render("Storybook Venture", True, (240, 248, 220))
            screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 104))

            glow_surf = pygame.Surface((260, 260), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (255, 248, 200, 75), (130, 130), 125)
            pygame.draw.circle(glow_surf, (255, 245, 180, 110), (130, 130), 95)
            screen.blit(glow_surf, (WIDTH // 2 - 355, 195))

            if player_img:
                hero = pygame.transform.scale(player_img, (270, 304))
                screen.blit(hero, (WIDTH // 2 - 360, 165))

            draw_button("PLAY", self.btn_play)
            draw_button("HOW TO PLAY", self.btn_how)
            draw_button("HIGH SCORES", self.btn_scores)

        elif self.state == "PLAYING":
            panel = pygame.Rect(14, 10, WIDTH - 28, 56)
            draw_panel(panel)

            for i in range(3):
                hx = 28 + i * 40
                if i < self.lives:
                    if heart_full_img:
                        screen.blit(heart_full_img, (hx, 20))
                    else:
                        pygame.draw.circle(screen, (230, 50, 50), (hx + 16, 37), 12)
                else:
                    if heart_empty_img:
                        screen.blit(heart_empty_img, (hx, 20))
                    else:
                        pygame.draw.circle(screen, (90, 90, 90), (hx + 16, 37), 12)

            target_col = TARGET_COLORS[self.target_color]
            t_lbl = font.render(f"TARGET: {self.target_color}", True, target_col)
            screen.blit(t_lbl, (WIDTH // 2 - t_lbl.get_width() // 2, 23))

            s_lbl = font.render(f"LVL {self.level}/{self.max_level}  SCORE: {self.score_manager.score}", True, WHITE)
            screen.blit(s_lbl, (WIDTH - s_lbl.get_width() - 30, 23))

            self.player.draw()
            for orb in self.orbs:
                orb.draw()
            for pop in self.popups:
                pop.draw()

        elif self.state == "HOW_TO_PLAY":
            box = pygame.Rect(140, 75, 680, 315)
            draw_panel(box)
            lines = [
                "HOW TO PLAY",
                "",
                "Use <- / ->  or  A / D  to move.",
                "Catch the TARGET color: +10 points",
                "Other colored orbs: +2 points",
                "Avoid black BOMBs: -1 life",
            ]
            for i, line in enumerate(lines):
                col = (255, 225, 80) if i == 0 else CREAM
                txt = (font if i == 0 else small_font).render(line, True, col)
                screen.blit(txt, (WIDTH // 2 - txt.get_width() // 2, 110 + i * 42))
            draw_button("BACK", self.btn_back)

        elif self.state == "HIGH_SCORES":
            box = pygame.Rect(230, 75, 500, 315)
            draw_panel(box)
            t = font.render("HIGH SCORES", True, (255, 225, 80))
            screen.blit(t, (WIDTH // 2 - t.get_width() // 2, 108))
            if not self.score_manager.high_scores:
                empty = small_font.render("No high scores yet.", True, CREAM)
                screen.blit(empty, (WIDTH // 2 - empty.get_width() // 2, 220))
            else:
                for i, sc in enumerate(self.score_manager.high_scores):
                    row = font.render(f"{i+1}.  {sc}", True, WHITE)
                    screen.blit(row, (WIDTH // 2 - row.get_width() // 2, 168 + i * 38))
            draw_button("BACK", self.btn_back)

        elif self.state == "LEVEL_COMPLETE":
            box = pygame.Rect(220, 115, 520, 270)
            draw_panel(box)
            if star_img:
                screen.blit(star_img, (WIDTH // 2 - 24, 132))
            t = font.render(f"LEVEL {self.level} COMPLETE!", True, (255, 225, 80))
            screen.blit(t, (WIDTH // 2 - t.get_width() // 2, 195))
            s = small_font.render(f"Score: {self.score_manager.score}  |  Next Goal: {self.score_manager.score + 70}", True, WHITE)
            screen.blit(s, (WIDTH // 2 - s.get_width() // 2, 240))
            draw_button("NEXT LEVEL", self.btn_back)

        elif self.state == "VICTORY":
            box = pygame.Rect(220, 115, 520, 270)
            draw_panel(box)
            if star_img:
                screen.blit(star_img, (WIDTH // 2 - 24, 132))
            t = font.render("YOU WIN!", True, (120, 255, 120))
            screen.blit(t, (WIDTH // 2 - t.get_width() // 2, 192))
            s = small_font.render(f"All {self.max_level} levels completed!  Score: {self.score_manager.score}", True, WHITE)
            screen.blit(s, (WIDTH // 2 - s.get_width() // 2, 238))
            draw_button("MAIN MENU", self.btn_back)

        elif self.state == "GAME_OVER":
            box = pygame.Rect(220, 115, 520, 270)
            draw_panel(box)
            t = font.render("GAME OVER", True, (255, 95, 95))
            screen.blit(t, (WIDTH // 2 - t.get_width() // 2, 165))
            s = font.render(f"FINAL SCORE: {self.score_manager.score}", True, WHITE)
            screen.blit(s, (WIDTH // 2 - s.get_width() // 2, 222))
            draw_button("MAIN MENU", self.btn_back)

        pygame.display.flip()

    def handle_click(self, pos):
        if self.state == "MENU":
            if self.btn_play.collidepoint(pos):
                self.start_game()
            elif self.btn_how.collidepoint(pos):
                self.state = "HOW_TO_PLAY"
            elif self.btn_scores.collidepoint(pos):
                self.state = "HIGH_SCORES"
        elif self.state in ("HOW_TO_PLAY", "HIGH_SCORES", "GAME_OVER", "VICTORY"):
            if self.btn_back.collidepoint(pos):
                self.state = "MENU"
        elif self.state == "LEVEL_COMPLETE":
            if self.btn_back.collidepoint(pos):
                self.next_level()


# --- MAIN GAME LOOP ---
def main():
    game = Game()
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                game.handle_click(event.pos)

        game.update()
        game.draw()
        clock.tick(60)


if __name__ == "__main__":
    main()
