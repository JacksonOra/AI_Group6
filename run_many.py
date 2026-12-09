import subprocess, shutil, sys
N = 3
for i in range(1, N + 1):
    print(f"=== run {i} of {N} ===", flush=True)
    subprocess.run([sys.executable, "run_experiments.py"], check=True)
    shutil.copy("results/results.csv", f"results/run_{i}.csv")
