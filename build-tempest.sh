#!/usr/bin/env bash
set -euo pipefail
root=${GLIMMER_ROOT:-"$PWD/lab"}
mkdir -p "$root"
cd "$root"
commit=e086e54ea4146c5a05c60960dd8afd6f3d6799c6
if [[ ! -d tempest/.git ]]; then
    git init -q tempest
    git -C tempest fetch --depth 1 https://github.com/rimuwu1/tempest.git "$commit"
fi
git -C tempest checkout --detach "$commit"
export ROCM_PATH=/opt/rocm HIP_PATH=/opt/rocm
export CC="$ROCM_PATH/llvm/bin/clang" CXX="$ROCM_PATH/llvm/bin/clang++"
# GCC 16's <format> needs to precede the HIP __noinline__ macro.
cmake -S tempest -B temp-build -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DBASALT_BACKEND=HIP -DBASALT_MODELS=museglimmer -DBASALT_HIP_ARCHES=gfx1201 \
    -DCMAKE_PREFIX_PATH=/opt/rocm -DCMAKE_HIP_COMPILER="$CXX" \
    -DCMAKE_CXX_FLAGS='-include format' -DCMAKE_HIP_FLAGS='-include format'
cmake --build temp-build --parallel "${JOBS:-2}" --target tempest
