#!/bin/bash
# Runs the RI-RS benchmark tests one after the other on one exclusive node.
# Usage:   ./run_benchmark.sh <cp2k.psmp> <name of this run> [test ...]        (without tests: all of tests.txt)
# Example: ./run_benchmark.sh /path/to/master/cp2k.psmp master
#          ./run_benchmark.sh /path/to/pull_request/cp2k.psmp pull_request
#          ./compare.py results/master results/pull_request
# LAYOUT gives the MPI ranks and the OpenMP threads per rank and has to fill the node (24 8 for 192 cores, 16 8 for
# 128 cores). A test with a file "threads" runs with this number of threads and more ranks on the same cores.
# The MPI start command can be changed with LAUNCH; RANKS and THREADS are replaced by the numbers of the test,
# e.g. LAUNCH="mpirun -n RANKS --map-by slot:pe=THREADS --bind-to core".
# Always run the current CP2K master first and then the pull request, on the same machine with the same settings:
# times of another machine cannot be compared. One run of each is enough; repeat only the tests that compare.py reports.
cd "$(dirname "$0")" || exit 1
HERE=$PWD; CP2K=$(realpath "$1"); RUN=$2; shift 2
TESTS=${*:-$(cat tests.txt)}
LAUNCH=${LAUNCH:-srun -n RANKS -c THREADS --cpu-bind=cores}
LAYOUT=${LAYOUT:-24 8}  # MPI ranks and OpenMP threads per rank
TIME_LIMIT=${TIME_LIMIT:-1200}  # s per calculation
export OMP_PLACES=${OMP_PLACES:-cores} OMP_PROC_BIND=${OMP_PROC_BIND:-close} OMP_STACKSIZE=256M
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
ulimit -s unlimited 2>/dev/null

available_memory() { awk '/MemAvailable/ {print $2}' /proc/meminfo; }  # kB

for test in $TESTS; do
  folder=$HERE/results/$RUN/$test
  if [ -e "$folder" ]; then echo "$folder exists already, test not run again (delete the folder to repeat it)"; continue; fi
  mkdir -p "$folder"; cd "$folder" || exit 1
  read -r ranks threads <<< "$LAYOUT"
  if [ -e "$HERE/tests/$test/threads" ]; then cores=$((ranks * threads)); threads=$(cat "$HERE/tests/$test/threads"); ranks=$((cores / threads)); fi
  launch=${LAUNCH//RANKS/$ranks}; launch=${launch//THREADS/$threads}; export OMP_NUM_THREADS=$threads
  # start.inp: PBE orbitals for the hybrid functionals, not part of the measured time
  if [ -e "$HERE/tests/$test/start.inp" ]; then
    timeout $TIME_LIMIT $launch "$CP2K" -i "$HERE/tests/$test/start.inp" -o start.out < /dev/null > start.err 2>&1
    if [ $? != 0 ] || ! ls start-RESTART* > /dev/null 2>&1; then echo "$test: start.inp failed, test not run"; echo 1 > exit_code; continue; fi
  fi
  before=$(available_memory)
  ( lowest=$before; while sleep 0.5; do now=$(available_memory); [ "$now" -lt "$lowest" ] && lowest=$now
      echo $(( (before - lowest) / 1000 )) > node_memory_MB; done ) & sampler=$!
  timeout $TIME_LIMIT $launch "$CP2K" -i "$HERE/tests/$test/run.inp" -o run.out < /dev/null > run.err 2>&1; code=$?; echo $code > exit_code
  kill $sampler; wait $sampler 2>/dev/null
  rm -f ./*RESTART* ./*.restart ./*.wfn* ./*.kp ./*.Hessian ./*.bak*
  printf '%-48s exit %3d  %8s s\n' "$test" $code "$(awk '$1 == "CP2K" && NF == 7 {print $7}' run.out 2>/dev/null | tail -1)"
done
