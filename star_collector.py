"""
거북이 별 수집가 (Turtle Star Collector)
-----------------------------------------
Python turtle 모듈만으로 만든 아케이드 게임.

조작법
  ← → ↑ ↓ : 거북이 이동
  SPACE   : 게임 시작 / 다시 시작
  P       : 일시정지 / 계속
  ESC     : 종료

규칙
  - 노란 별(★)을 먹으면 +10점
  - 분홍 하트(♥)를 먹으면 목숨 +1 (최대 5)
  - 붉은 운석에 부딪히면 목숨 -1, 목숨이 0이 되면 게임 오버
  - 100점마다 레벨이 오르고 떨어지는 속도와 운석 수가 늘어난다
  - 최고 점수는 highscore.txt 에 저장된다
"""

import math
import os
import random
import turtle

# ---------------------------------------------------------------- 설정값
WIDTH, HEIGHT = 800, 600
HALF_W, HALF_H = WIDTH // 2, HEIGHT // 2
FPS_MS = 20                    # 한 프레임 간격(ms) → 약 50fps
PLAYER_SPEED = 7
HIT_DIST = 25                  # 충돌 판정 거리
MAX_LIVES = 5
FONT = "Malgun Gothic"         # 윈도우 기본 한글 폰트
HIGHSCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscore.txt")


# ---------------------------------------------------------------- 도형 등록
def register_shapes(screen):
    """별, 하트, 운석 모양을 직접 좌표로 만들어 등록한다."""
    # 별: 바깥 꼭짓점과 안쪽 꼭짓점을 번갈아 찍은 10각형
    star = []
    for i in range(10):
        r = 12 if i % 2 == 0 else 5
        a = math.radians(90 + i * 36)
        star.append((r * math.cos(a), r * math.sin(a)))
    screen.register_shape("star", tuple(star))

    # 하트: 하트 곡선 방정식
    heart = []
    for i in range(0, 360, 15):
        t = math.radians(i)
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        heart.append((x * 0.7, y * 0.7))
    screen.register_shape("heart", tuple(heart))

    # 운석: 울퉁불퉁한 다각형
    rock = []
    for i in range(10):
        r = random.choice([11, 13, 15])
        a = math.radians(i * 36)
        rock.append((r * math.cos(a), r * math.sin(a)))
    screen.register_shape("rock", tuple(rock))


# ---------------------------------------------------------------- 떨어지는 물체
class FallingItem:
    """하늘에서 떨어지는 아이템 하나 (별 / 하트 / 운석)."""

    COLORS = {"star": "gold", "heart": "hot pink", "rock": "firebrick"}

    def __init__(self, kind):
        self.kind = kind
        self.t = turtle.Turtle(shape=kind)
        self.t.color(self.COLORS[kind])
        self.t.penup()
        self.spin = random.choice([-6, -3, 3, 6]) if kind != "heart" else 0
        self.reset(base_speed=2)

    def reset(self, base_speed):
        """화면 위쪽 임의의 위치로 되돌린다."""
        self.t.goto(random.randint(-HALF_W + 30, HALF_W - 30),
                    random.randint(HALF_H, HALF_H + 300))
        self.speed = base_speed + random.random() * 1.5

    def move(self):
        self.t.sety(self.t.ycor() - self.speed)
        if self.spin:
            self.t.right(self.spin)

    def is_out(self):
        return self.t.ycor() < -HALF_H - 20

    def hide(self):
        self.t.hideturtle()
        self.t.goto(0, HALF_H + 1000)


# ---------------------------------------------------------------- 게임 본체
class Game:
    def __init__(self):
        self.screen = turtle.Screen()
        self.screen.title("거북이 별 수집가 - Turtle Star Collector")
        self.screen.setup(WIDTH, HEIGHT)
        self.screen.bgcolor("midnight blue")
        self.screen.tracer(0)              # 자동 화면 갱신 끄기 → 직접 update()
        register_shapes(self.screen)

        self.draw_background()

        # 플레이어 거북이
        self.player = turtle.Turtle(shape="turtle")
        self.player.color("lime green")
        self.player.shapesize(1.6, 1.6)
        self.player.setheading(90)
        self.player.penup()

        # 글자 출력용 펜 (HUD / 메시지)
        self.hud = self._make_pen()
        self.msg = self._make_pen()

        self.items = []
        self.keys = {"Left": False, "Right": False, "Up": False, "Down": False}
        self.high_score = self.load_high_score()
        self.state = "start"               # start / play / pause / over
        self.score = 0
        self.lives = 3
        self.level = 1
        self.combo = 0

        self.bind_keys()
        self.show_start_screen()
        self.loop()

    # ------------------------------------------------ 초기화 도우미
    @staticmethod
    def _make_pen():
        pen = turtle.Turtle()
        pen.hideturtle()
        pen.penup()
        pen.color("white")
        return pen

    def draw_background(self):
        """작은 점으로 밤하늘 배경을 그린다 (한 번만 그림)."""
        sky = turtle.Turtle()
        sky.hideturtle()
        sky.penup()
        random.seed(7)
        for _ in range(120):
            sky.goto(random.randint(-HALF_W, HALF_W), random.randint(-HALF_H, HALF_H))
            sky.dot(random.choice([1, 2, 2, 3]), random.choice(["white", "light gray", "light sky blue"]))
        random.seed()
        # 바닥 땅
        sky.goto(-HALF_W, -HALF_H + 30)
        sky.color("dark olive green")
        sky.begin_fill()
        for x, y in [(HALF_W, -HALF_H + 30), (HALF_W, -HALF_H), (-HALF_W, -HALF_H), (-HALF_W, -HALF_H + 30)]:
            sky.goto(x, y)
        sky.end_fill()

    def bind_keys(self):
        s = self.screen
        for k in self.keys:
            s.onkeypress(lambda k=k: self.keys.__setitem__(k, True), k)
            s.onkeyrelease(lambda k=k: self.keys.__setitem__(k, False), k)
        s.onkeypress(self.on_space, "space")
        s.onkeypress(self.toggle_pause, "p")
        s.onkeypress(self.toggle_pause, "P")
        s.onkeypress(self.screen.bye, "Escape")
        s.listen()

    # ------------------------------------------------ 최고 점수 파일
    @staticmethod
    def load_high_score():
        try:
            with open(HIGHSCORE_FILE, encoding="utf-8") as f:
                return int(f.read().strip() or 0)
        except (FileNotFoundError, ValueError):
            return 0

    def save_high_score(self):
        with open(HIGHSCORE_FILE, "w", encoding="utf-8") as f:
            f.write(str(self.high_score))

    # ------------------------------------------------ 화면 표시
    def update_hud(self):
        self.hud.clear()
        self.hud.goto(-HALF_W + 15, HALF_H - 35)
        self.hud.write(f"점수 {self.score}   레벨 {self.level}   최고 {self.high_score}",
                       font=(FONT, 15, "bold"))
        self.hud.goto(HALF_W - 15, HALF_H - 35)
        self.hud.color("hot pink")
        self.hud.write("♥ " * self.lives, align="right", font=(FONT, 16, "bold"))
        self.hud.color("white")
        if self.combo >= 3:
            self.hud.goto(-HALF_W + 15, HALF_H - 60)
            self.hud.color("gold")
            self.hud.write(f"{self.combo} 콤보! (+{self.combo_bonus()})", font=(FONT, 12, "bold"))
            self.hud.color("white")

    def show_message(self, lines):
        """화면 가운데 여러 줄 메시지. lines = [(글자, 크기, 색), ...]"""
        self.msg.clear()
        y = 60
        for text, size, color in lines:
            self.msg.goto(0, y)
            self.msg.color(color)
            self.msg.write(text, align="center", font=(FONT, size, "bold"))
            y -= size + 22

    def show_start_screen(self):
        self.player.goto(0, -HALF_H + 70)
        self.show_message([
            ("거북이 별 수집가", 32, "gold"),
            ("★ 별 +10점    ♥ 하트 목숨+1    운석은 피하세요!", 14, "white"),
            ("방향키 이동 · P 일시정지 · ESC 종료", 12, "light gray"),
            ("SPACE 를 눌러 시작", 18, "lime green"),
        ])
        self.update_hud()
        self.screen.update()

    # ------------------------------------------------ 게임 흐름
    def on_space(self):
        if self.state in ("start", "over"):
            self.start_game()

    def toggle_pause(self):
        if self.state == "play":
            self.state = "pause"
            self.show_message([("일시정지", 28, "white"), ("P 를 눌러 계속", 14, "light gray")])
        elif self.state == "pause":
            self.state = "play"
            self.msg.clear()

    def start_game(self):
        for it in self.items:
            it.hide()
        self.items = []
        self.score, self.lives, self.level, self.combo = 0, 3, 1, 0
        self.player.goto(0, -HALF_H + 70)
        self.msg.clear()
        self.set_level(1)
        self.state = "play"

    def set_level(self, level):
        """레벨에 맞게 아이템 개수를 맞춘다."""
        self.level = level
        want = {"star": 4 + level, "rock": 2 + level * 2, "heart": 1 if level >= 2 else 0}
        for kind, n in want.items():
            have = sum(1 for it in self.items if it.kind == kind)
            for _ in range(n - have):
                it = FallingItem(kind)
                it.reset(self.base_speed())
                self.items.append(it)

    def base_speed(self):
        return 2 + (self.level - 1) * 0.8

    def combo_bonus(self):
        return min(self.combo // 3, 5) * 2

    def game_over(self):
        self.state = "over"
        self.combo = 0
        for it in self.items:          # 화면 정리
            it.hide()
        new_record = self.score > self.high_score
        if new_record:
            self.high_score = self.score
            self.save_high_score()
        lines = [("GAME OVER", 34, "tomato"),
                 (f"최종 점수 {self.score}  (레벨 {self.level})", 18, "white")]
        if new_record:
            lines.append(("★ 최고 기록 갱신! ★", 18, "gold"))
        lines.append(("SPACE 를 눌러 다시 시작", 15, "lime green"))
        self.show_message(lines)

    # ------------------------------------------------ 한 프레임 처리
    def move_player(self):
        x, y = self.player.position()
        if self.keys["Left"]:
            x -= PLAYER_SPEED
            self.player.setheading(180)
        if self.keys["Right"]:
            x += PLAYER_SPEED
            self.player.setheading(0)
        if self.keys["Up"]:
            y += PLAYER_SPEED
            self.player.setheading(90)
        if self.keys["Down"]:
            y -= PLAYER_SPEED
            self.player.setheading(270)
        # 화면 밖으로 못 나가게 제한
        x = max(-HALF_W + 20, min(HALF_W - 20, x))
        y = max(-HALF_H + 45, min(HALF_H - 80, y))
        self.player.goto(x, y)

    def step(self):
        self.move_player()
        for it in self.items:
            it.move()
            if it.t.distance(self.player) < HIT_DIST:
                self.on_hit(it)
                it.reset(self.base_speed())
            elif it.is_out():
                if it.kind == "star":      # 별을 놓치면 콤보 끊김
                    self.combo = 0
                it.reset(self.base_speed())
            if self.state != "play":
                return

        new_level = self.score // 100 + 1
        if new_level > self.level:
            self.set_level(new_level)

    def on_hit(self, item):
        if item.kind == "star":
            self.combo += 1
            self.score += 10 + self.combo_bonus()
        elif item.kind == "heart":
            self.lives = min(MAX_LIVES, self.lives + 1)
        else:  # rock
            self.lives -= 1
            self.combo = 0
            self.player.color("red")
            self.screen.ontimer(lambda: self.player.color("lime green"), 300)
            if self.lives <= 0:
                self.game_over()

    def loop(self):
        if self.state == "play":
            self.step()
        self.update_hud()
        self.screen.update()
        self.screen.ontimer(self.loop, FPS_MS)


if __name__ == "__main__":
    Game()
    turtle.mainloop()
