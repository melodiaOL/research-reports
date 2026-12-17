"""Relink selected author's benchmarks with a monotonic nanosecond timer."""
import pathlib
import shlex
import subprocess
import sys

if len(sys.argv) != 3:
    sys.exit("Usage: pqc-amx-wall-clock.py BUILD_DIR NEW_EVIDENCE_DIR")

build, evidence = (pathlib.Path(arg).resolve() for arg in sys.argv[1:])
evidence.mkdir()
source = evidence / "clock.c"
source.write_text("""#include <pthread.h>
#include <time.h>
void setup_rdtsc(void) {
    pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);
}
unsigned long long rdtsc(void) {
    return clock_gettime_nsec_np(CLOCK_MONOTONIC_RAW);
}
""")
clock = evidence / "clock.o"
binary = evidence / "speed"

def run(command, cwd=None):
    print(shlex.join(map(str, command)), flush=True)
    subprocess.run(command, cwd=cwd, check=True)

run(["clang", "-O3", "-c", source, "-o", clock])
cases = {
    "neon-ntt": [
        f"speed_{prefix}saber_stack_BHK_{variant}"
        for prefix in ("", "matrixvectormulround_")
        for variant in ("neon", "amx_polymul", "amx_matmul")
    ],
    "PQCrypto-LWEKE": [
        f"speed{batch}_{prefix}frodokem_640_AES_stack_ref_{variant}"
        for batch in ("", "4x")
        for prefix in ("", "matmul_")
        for variant in ("neon", "opt_amx")
    ],
}

for directory, targets in cases.items():
    cwd = build / directory
    for target in targets:
        link = cwd / "CMakeFiles" / (target + ".dir") / "link.txt"
        if not link.is_file():
            raise FileNotFoundError(link)
        command = shlex.split(link.read_text())
        index, = (i for i, arg in enumerate(command) if "/CMakeFiles/cycles.dir/" in arg)
        command[index] = str(clock)
        command[command.index("-o") + 1] = str(binary)
        run(command, cwd)
        for repeat in range(5):
            phase = "warmup" if repeat < 2 else "measurement"
            record = evidence / f"{target}-{phase}-{repeat + 1}.txt"
            print(shlex.join([str(binary)]), flush=True)
            with record.open("x") as stream:
                result = subprocess.run([binary], cwd=cwd, stdout=stream,
                                        stderr=subprocess.STDOUT)
            print(f"{target} {phase} {repeat + 1} exit={result.returncode}", flush=True)
            result.check_returncode()
            if repeat >= 2:
                print(record.read_text(), flush=True)
