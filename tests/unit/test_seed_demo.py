from sqlalchemy.orm import Session

from scripts.seed_demo import SAMPLES, seed_demo_papers


def test_demo_data_can_be_seeded_twice(seeded: Session) -> None:
    assert seed_demo_papers(seeded) == len(SAMPLES)
    assert seed_demo_papers(seeded) == 0
