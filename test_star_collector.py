"""
거북이 별 수집가 자동 테스트

실행:  python -m unittest -v test_star_collector.py
(실제 게임 창이 잠깐 열렸다 닫힌다)
"""

import os
import tempfile
import turtle
import unittest

import star_collector as sc


def park_items(game):
    """테스트 중 우연한 충돌이 없도록 모든 아이템을 화면 위 멀리 세워 둔다."""
    for it in game.items:
        it.t.goto(0, sc.HALF_H + 500)
        it.speed = 0


def drop_on_player(game, kind):
    """지정한 종류의 아이템 하나를 플레이어 바로 위에 놓는다."""
    for it in game.items:
        if it.kind == kind:
            it.t.goto(game.player.xcor(), game.player.ycor() + it.speed)
            return it
    raise AssertionError(f"{kind} 아이템이 없음")


class StarCollectorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmpdir = tempfile.mkdtemp()
        sc.HIGHSCORE_FILE = os.path.join(cls.tmpdir, "highscore.txt")
        cls.g = sc.Game(autostart=False)

    @classmethod
    def tearDownClass(cls):
        try:
            cls.g.screen.bye()
        except turtle.Terminator:
            pass

    def setUp(self):
        self.g.high_score = 0
        if os.path.exists(sc.HIGHSCORE_FILE):
            os.remove(sc.HIGHSCORE_FILE)
        self.g.start_game()
        park_items(self.g)

    # ---------------------------------------------------- 기본 흐름
    def test_start_game_initial_values(self):
        g = self.g
        self.assertEqual(g.state, "play")
        self.assertEqual((g.score, g.lives, g.level, g.combo), (0, 3, 1, 0))
        kinds = [it.kind for it in g.items]
        self.assertEqual(kinds.count("star"), 5)
        self.assertEqual(kinds.count("rock"), 4)
        self.assertEqual(kinds.count("heart"), 0)

    def test_space_only_starts_when_not_playing(self):
        g = self.g
        g.score = 50
        g.on_space()                       # 게임 중에는 무시되어야 함
        self.assertEqual(g.score, 50)

    def test_pause_and_resume(self):
        g = self.g
        g.toggle_pause()
        self.assertEqual(g.state, "pause")
        g.toggle_pause()
        self.assertEqual(g.state, "play")

    # ---------------------------------------------------- 충돌
    def test_star_gives_10_points(self):
        drop_on_player(self.g, "star")
        self.g.step()
        self.assertEqual(self.g.score, 10)
        self.assertEqual(self.g.combo, 1)

    def test_combo_bonus(self):
        g = self.g
        for _ in range(3):
            drop_on_player(g, "star")
            g.step()
            park_items(g)
        # 1번째 10, 2번째 10, 3번째 10+2(3콤보 보너스)
        self.assertEqual(g.score, 32)

    def test_missed_star_breaks_combo(self):
        g = self.g
        g.combo = 5
        star = next(it for it in g.items if it.kind == "star")
        star.t.goto(300, -sc.HALF_H - 50)  # 이미 바닥 아래로 떨어진 별
        g.step()
        self.assertEqual(g.combo, 0)

    def test_rock_takes_life_and_gives_invincibility(self):
        g = self.g
        drop_on_player(g, "rock")
        g.step()
        self.assertEqual(g.lives, 2)
        self.assertGreater(g.invincible, 0)
        # 무적 중에 다시 맞아도 목숨이 줄지 않음
        park_items(g)
        drop_on_player(g, "rock")
        g.step()
        self.assertEqual(g.lives, 2)

    def test_invincibility_ends(self):
        g = self.g
        drop_on_player(g, "rock")
        g.step()
        park_items(g)
        for _ in range(sc.INVINCIBLE_FRAMES):
            g.step()
        self.assertEqual(g.invincible, 0)
        self.assertTrue(g.player.isvisible())

    def test_heart_restores_life_up_to_max(self):
        g = self.g
        g.score = 100
        g.step()                           # 레벨 2 → 하트 등장
        park_items(g)
        g.lives = sc.MAX_LIVES
        drop_on_player(g, "heart")
        g.step()
        self.assertEqual(g.lives, sc.MAX_LIVES)
        g.lives = 2
        park_items(g)
        drop_on_player(g, "heart")
        g.step()
        self.assertEqual(g.lives, 3)

    # ---------------------------------------------------- 레벨 / 게임 오버
    def test_level_up_adds_items(self):
        g = self.g
        g.score = 200
        g.step()
        self.assertEqual(g.level, 3)
        kinds = [it.kind for it in g.items]
        self.assertEqual(kinds.count("star"), 7)
        self.assertEqual(kinds.count("rock"), 8)
        self.assertEqual(kinds.count("heart"), 1)
        self.assertAlmostEqual(g.base_speed(), 3.6)

    def test_game_over_and_high_score_saved(self):
        g = self.g
        g.score = 130
        g.lives = 1
        drop_on_player(g, "rock")
        g.step()
        self.assertEqual(g.state, "over")
        self.assertEqual(g.lives, 0)
        self.assertEqual(g.high_score, 130)
        self.assertEqual(g.items, [])      # 화면 정리됨
        with open(sc.HIGHSCORE_FILE, encoding="utf-8") as f:
            self.assertEqual(f.read(), "130")
        self.assertEqual(g.load_high_score(), 130)

    def test_lower_score_does_not_overwrite_record(self):
        g = self.g
        g.high_score = 500
        g.score = 100
        g.game_over()
        self.assertEqual(g.high_score, 500)
        self.assertFalse(os.path.exists(sc.HIGHSCORE_FILE))

    def test_broken_high_score_file(self):
        with open(sc.HIGHSCORE_FILE, "w", encoding="utf-8") as f:
            f.write("abc")
        self.assertEqual(sc.Game.load_high_score(), 0)

    def test_restart_does_not_leak_turtles(self):
        g = self.g
        g.set_level(4)
        g.game_over()
        g.start_game()
        g.set_level(4)
        before = len(g.screen.turtles())
        for _ in range(10):
            g.game_over()
            g.start_game()
            g.set_level(4)
        self.assertEqual(len(g.screen.turtles()), before)

    # ---------------------------------------------------- 이동
    def test_player_stays_inside_screen(self):
        g = self.g
        for key, axis, limit in [("Left", 0, -sc.HALF_W + 20), ("Right", 0, sc.HALF_W - 20),
                                 ("Up", 1, sc.HALF_H - 80), ("Down", 1, -sc.HALF_H + 45)]:
            g.keys[key] = True
            for _ in range(200):
                park_items(g)
                g.step()
            g.keys[key] = False
            self.assertAlmostEqual(g.player.position()[axis], limit)

    def test_diagonal_speed_is_normalized(self):
        g = self.g
        g.player.goto(0, 0)
        g.keys["Right"] = g.keys["Up"] = True
        g.step()
        g.keys["Right"] = g.keys["Up"] = False
        self.assertAlmostEqual(g.player.distance(0, 0), sc.PLAYER_SPEED, places=3)

    def test_long_random_play_does_not_crash(self):
        """무작위로 키를 누르며 3000프레임(약 1분) 돌려 예외가 없는지 확인."""
        import random
        g = self.g
        rnd = random.Random(1)
        for frame in range(3000):
            if frame % 20 == 0:
                for k in g.keys:
                    g.keys[k] = rnd.random() < 0.3
            if g.state == "over":
                g.start_game()
            g.step()
            g.update_hud()
        for k in g.keys:
            g.keys[k] = False


if __name__ == "__main__":
    unittest.main(verbosity=2)
