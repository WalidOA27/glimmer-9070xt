#!/usr/bin/env bash
set -euo pipefail
root=${GLIMMER_ROOT:-"$PWD/lab"}
mkdir -p "$root"
cd "$root"
commit=fdf733d9307ee462d1ac270973b7b7c18fde8609
patches=6d0880f99a069c176cd03522fb6fced9c300dd45
if [[ ! -d src/.git ]]; then
    git init -q src
    git -C src fetch --depth 1 https://github.com/davetha/radiance.git "$commit"
fi
if [[ ! -d recipe/.git ]]; then
    git clone --depth 1 https://github.com/bernardolsp/rx-9070-xt-local-ai.git recipe
fi
git -C recipe cat-file -e "$patches^{commit}" || git -C recipe fetch --depth 1 origin "$patches"
git -C recipe checkout --detach "$patches"
git -C src checkout --detach "$commit"
if [[ ! -f .wave5 ]]; then
    for patch in radiance-2.13.0-glimmer-turbo.patch radiance-2.13.0-glimmer-rotkv.patch \
        radiance-wave3/00a-pr-1561-autochunk-checkpoint-inside.patch \
        radiance-wave3/00b-pr-1685-dsa-score8-prefill.patch \
        radiance-wave3/radiance-2.13.0-wave3-full.patch \
        radiance-wave3/07-pr-1790-pixtral-resize.patch \
        radiance-wave4/radiance-2.13.0-wave4-delta.patch \
        radiance-wave5/radiance-2.13.0-wave5-delta.patch
    do
        git -C src apply "$PWD/recipe/patches/$patch"
    done
    touch .wave5
fi
export ROCM_PATH=/opt/rocm HIP_PATH=/opt/rocm
export PATH="$ROCM_PATH/llvm/bin:$ROCM_PATH/bin:$PATH"
export CC="$ROCM_PATH/llvm/bin/clang" CXX="$ROCM_PATH/llvm/bin/clang++"
cmake -S src -B build -G Ninja -DRAD_GPU_TARGETS=gfx1201 -DRAD_WITH_HIP=ON \
    -DRAD_BUILD_TESTS=OFF -DRAD_WITH_FFMPEG=OFF -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel "${JOBS:-2}" --target radiance museglimmer libgeneric libr4d libquant
