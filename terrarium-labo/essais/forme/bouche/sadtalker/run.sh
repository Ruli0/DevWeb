#!/bin/bash
# usage: run.sh perso
cd /tmp/sadt/code; export OMP_NUM_THREADS=1 TORCH_HOME=/tmp/sadt/torchhome
( time taskset -c 3 /tmp/venv-bouche/bin/python inference.py --driven_audio /tmp/sadt/in/l7_3s.wav --source_image /tmp/sadt/in/$1.png --result_dir /tmp/sadt/out_$1 --cpu --size 256 --preprocess crop --still --batch_size 1 --verbose ) > /tmp/sadt/run_$1.log 2>&1
