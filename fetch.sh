#!/usr/bin/env bash
set -euo pipefail
root=${GLIMMER_ROOT:-"$PWD/lab"}
mkdir -p "$root/models/adapter"
cd "$root/models"

get() {
    local source=$1 target=$2 hash=$3
    if [[ ! -f $target ]] || ! sha256sum --check --status <<<"$hash  $target"; then
        curl -fsSL --retry 4 --continue-at - -o "$target" "https://huggingface.co/$source/resolve/main/${target##*/}"
    fi
    sha256sum -c <<<"$hash  $target"
}

case "${1:-radiance}" in
    radiance)
        adapter=grumd0/Muse-Glimmer-1.5-30B-NVFP4-OpenUncensored-LoRA
        get "$adapter" adapter/adapter_config.json b701d9abf7bcd54c2a83c849f9ea89bed21428196bb89f62c9ef4e902bbb63eb
        get "$adapter" adapter/adapter_model.safetensors 2d2f3761dd0d28c0532ddc925390cab998a985851fbc390d1baa0e038818c1e0
        get eumesmobernas/Muse-Glimmer-1.5-30B-Coder393-IQ4R-S-V4-Calib-Radiance \
            glimmer-1.5-coder393-iq4r-s-v4-calib-i8head.rad 6410bd2238a98ac9048fddacb45bfb21db43f359c26ced9034054fefee52bc9f
        ;;
    tempest)
        get nokeepai/Muse-Glimmer-1.5-30B-Unbound-Basalt \
            Muse-Glimmer-1.5-30B-Unbound-STQ-3.00bpw-Attn3.50.basalt 027bad91b78c1417379ca0ebe92baa74da395099af8d7e17b11e441fa8cb19b5
        ;;
    *) exit 2 ;;
esac
