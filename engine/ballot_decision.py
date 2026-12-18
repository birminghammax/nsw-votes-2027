"""Reproduce the private ballot study from the repository root."""
import os

if __name__ == "__main__":
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    from ballot import experiment, report
    experiment.main()
    report.main()
