#!/bin/sh

S3_DIR="s3://optiprime-storage/$USER_ID/$JOB_ID"
INPUT_FILE="$S3_DIR/$JOB_ID""_DEDUP.json"

aws s3 cp $INPUT_FILE /tmp/input.json

python DESIGN_PE.py run \
  --graph_rx pe_model_2.rx \
  --weight_dirs weights/* \
  --run_data /tmp/input.json \
  --out_path /tmp/output

cd /tmp/output

for d in *; do aws s3 cp --recursive $d "$S3_DIR/output/$d"; done
