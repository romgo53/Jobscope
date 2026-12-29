"""Run with: python -m unittest discover tests"""

import unittest
from types import SimpleNamespace

from evals.models import EvalCase
from evals.runners.base import Runner

EXPECTED = {
    "seniority": "senior",
    "work_mode": "hybrid",
    "education": "bachelors",
    "min_years": 6,
    "required_skills": ["Python", "Docker"],
    "nice_to_have_skills": ["Kafka"],
}


def run_with(**wrong):
    """Score an output that matches EXPECTED except for the fields in `wrong`."""
    output = EXPECTED | wrong
    parsed = SimpleNamespace(model_dump=lambda: output)
    runner = Runner(system=lambda text: SimpleNamespace(parsed=parsed))
    case = EvalCase(id="t", split="dev", input="posting", expected=EXPECTED)
    return runner.run_case(case)


def average(result):
    return sum(result.scores.values()) / len(result.scores)


class PassRuleTest(unittest.TestCase):
    def test_all_correct_passes(self):
        self.assertTrue(run_with().passed)

    def test_each_wrong_must_pass_field_fails_the_case(self):
        for field, value in {"seniority": "junior", "work_mode": "remote"}.items():
            with self.subTest(field=field):
                result = run_with(**{field: value})
                self.assertEqual(average(result), 0.875)
                self.assertFalse(result.passed)

    def test_both_wrong_fails_and_scores_are_still_reported(self):
        result = run_with(seniority="junior", work_mode="remote")
        self.assertEqual(average(result), 0.75)
        self.assertEqual(len(result.scores), 8)
        self.assertFalse(result.passed)

    def test_wrong_averaged_field_alone_still_passes(self):
        self.assertTrue(run_with(education="phd").passed)

    def test_low_average_fails_when_must_pass_fields_are_right(self):
        result = run_with(
            education="phd",
            min_years=1,
            required_skills=["Java"],
            nice_to_have_skills=["Rust"],
        )
        self.assertEqual(average(result), 0.25)
        self.assertFalse(result.passed)

    def test_unknown_must_pass_name_is_rejected(self):
        with self.assertRaises(ValueError):
            Runner(system=lambda text: None, must_pass=frozenset({"senority"}))


if __name__ == "__main__":
    unittest.main()
