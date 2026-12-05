"""
Run every step up to the halfway milestone, in order.

    python -m src.run_milestone                 # all steps
    python -m src.run_milestone --from clean    # start at a later step
    python -m src.run_milestone --only report   # one step

Steps (each one saves its output, so you can stop and restart):
    ingest    download FAERS into DuckDB               (partner's ingest_faers.py)
    rxnorm    match drug names to RxNorm               (needs internet)
    clean     versions, case drugs, case side effects
    counts    monthly 2x2 counts for every pair
    srlc      download each drug's SrLC page (the label change text)   (needs internet)
    answers   FDA + EMA answer keys with the LLM       (needs internet + OPENAI_API_KEY)
    report    baselines, targets, splits, milestone report

Between `answers` and `report`, fill in data/handcheck_sample.csv by hand.
The report runs fine without it; the accuracy table just stays empty.
"""

import argparse
import subprocess
import sys

STEPS = ["ingest", "rxnorm", "clean", "counts", "srlc", "answers", "report"]


def run(step: str) -> None:
    print(f"\n=== {step} ===")
    if step == "ingest":
        # The partner's script is run as a plain script with its own arguments.
        subprocess.run([sys.executable, "src/ingest_faers.py", "--start", "2012Q4", "--end", "2023Q4"],
                       check=True)
    elif step == "rxnorm":
        from src.rxnorm_map import main
        main()
    elif step == "clean":
        from src.clean_faers import main
        main()
    elif step == "counts":
        from src.pair_counts import main
        main()
    elif step == "srlc":
        from src.srlc_pages import main
        main()
    elif step == "answers":
        from src.build_answer_key import main
        main()
    elif step == "report":
        from src.milestone_report import main
        main()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--from", dest="start", choices=STEPS, default=STEPS[0])
    p.add_argument("--only", choices=STEPS)
    args = p.parse_args()
    steps = [args.only] if args.only else STEPS[STEPS.index(args.start):]
    for s in steps:
        run(s)


if __name__ == "__main__":
    main()
