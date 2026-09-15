#!/usr/bin/env bash
# Source from the dedicated server checkout before launching either experiment.
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
export NO_PROXY='*'
export no_proxy='*'
export HF_ENDPOINT=https://hf-mirror.com
export PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple
export UV_DEFAULT_INDEX=https://mirrors.aliyun.com/pypi/simple
export TABPFN_MODEL_CACHE_DIR=/home/z/Projects/TabPFN/weights
export CUDA_VISIBLE_DEVICES=0,1,2
export OMP_NUM_THREADS=4
export MKL_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=4
export PYTHONUNBUFFERED=1
export PATH=/home/z/Projects/TFM-Project/.venv/bin:$PATH
export PYTHONPATH="$PWD/projects/unify_tfm/src:$PWD/projects/uni_pe/src${PYTHONPATH:+:$PYTHONPATH}"
