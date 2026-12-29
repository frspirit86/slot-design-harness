"""검증 도구 자체를 검증한다. 정상은 통과시키고, 일부러 낸 고장은 잡아야 한다."""
import copy
import itertools
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from calc import calculate  # noqa: E402
from simulate import evaluate, simulate, windows  # noqa: E402
from slot_data import SCATTER, WILD, load, structure_errors  # noqa: E402
from verify import agreement_checks, experience_checks, target_checks  # noqa: E402


def failed(checks):
    return [name for name, ok, _ in checks if not ok]


class Formula(unittest.TestCase):
    def test_matches_every_screen_of_small_machine(self):
        """6칸짜리 작은 기계의 화면 7,776개를 전부 판정한 값이 확률식과 정확히 같아야 한다."""
        d = load()
        d["strips"] = [
            ["DRAGON", "A", SCATTER, "TIGER", "A", "J"],
            ["DRAGON", WILD, SCATTER, "A", "TIGER", "J"],
            [WILD, "A", SCATTER, "DRAGON", "TIGER", "A"],
            ["A", "DRAGON", SCATTER, WILD, "TIGER", "J"],
            ["DRAGON", "A", SCATTER, "TIGER", "K", "A"]]
        results = [evaluate(d, s) for s in itertools.product(*windows(d))]
        n = len(results)
        self.assertEqual(n, 6 ** 5)
        d["config"]["free_spins"] = 0
        r = calculate(d)
        self.assertEqual(Fraction(sum(w for w, _ in results), n * len(d["lines"])), r["base"])
        self.assertEqual(Fraction(sum(s >= 3 for _, s in results), n), r["trigger"])


class FaultInjection(unittest.TestCase):
    def setUp(self):
        self.d = load()

    def test_current_data_is_clean(self):
        self.assertEqual(structure_errors(self.d), [])

    def test_catches_wrong_payout(self):
        self.d["pays"]["TIGER"][3] *= 2
        self.assertIn("이론 RTP가 목표 범위", failed(target_checks(self.d, calculate(self.d))))

    def test_catches_reversed_payout(self):
        self.d["pays"]["DRAGON"][4] = 5000
        self.assertTrue(any("순서" in e for e in structure_errors(self.d)))

    def test_catches_wild_on_first_reel(self):
        self.d["strips"][0][0] = WILD
        self.assertTrue(any("WILD" in e for e in structure_errors(self.d)))

    def test_catches_two_scatters_on_screen(self):
        strip = self.d["strips"][1]
        strip[(strip.index(SCATTER) + 1) % len(strip)] = SCATTER
        self.assertTrue(any("SCATTER가 2개" in e for e in structure_errors(self.d)))

    def test_catches_calc_and_game_disagreement(self):
        """기획 데이터와 게임 구현의 배당이 다르면 일치 검사가 실패해야 한다."""
        game = copy.deepcopy(self.d)
        game["pays"]["A"][3] = 30
        checks = agreement_checks(self.d, calculate(self.d), simulate(game, 800_000))
        self.assertIn("계산과 시뮬레이션의 RTP 일치", failed(checks))


class ExperienceFaults(unittest.TestCase):
    """이론 RTP 검사만으로는 드러나지 않는 체감의 붕괴를 잡아야 한다."""

    def setUp(self):
        self.d = load()

    def check(self):
        s = simulate(self.d, 800_000)
        return s, failed(experience_checks(self.d, s))

    def test_catches_lost_volatility(self):
        """고변동성 전환 전의 배당표. RTP는 통과하지만 변동성은 실패해야 한다."""
        self.d["pays"].update(DRAGON={3: 75, 4: 250, 5: 1500}, TIGER={3: 60, 4: 200, 5: 800},
                              CRANE={3: 40, 4: 120, 5: 400}, TURTLE={3: 30, 4: 80, 5: 300})
        self.assertEqual(failed(target_checks(self.d, calculate(self.d))), [])
        self.assertIn("변동성(표준편차)이 목표 범위", self.check()[1])

    def test_catches_wins_parked_at_break_even(self):
        """3개 배당을 본전(20)에 맞추면 본전 이상 당첨률은 그대로지만 이익은 사라진다."""
        for s in ("DRAGON", "TIGER", "CRANE", "TURTLE"):
            self.d["pays"][s][3] = 20
        s, bad = self.check()
        self.assertGreater(s["even_rate"], 0.25)
        self.assertIn("본전 초과 당첨률", bad)

    def test_catches_high_bust_rate(self):
        """환수를 DRAGON 5개에 몰면 대부분의 세션이 파산해야 한다."""
        for s, t in self.d["pays"].items():
            if s != "DRAGON":
                self.d["pays"][s] = {k: v // 2 for k, v in t.items()}
        self.d["pays"]["DRAGON"][5] = 40000
        self.assertIn("300스핀 전 파산율", self.check()[1])


if __name__ == "__main__":
    unittest.main(verbosity=2)
