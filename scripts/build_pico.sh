#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PICO_SDK_PATH="${PICO_SDK_PATH:-/home/mazedrone/BinaryLED-tools/pico-sdk}"
cmake -S . -B build/pico2_w -G Ninja -DNDN_PICO=ON -DPICO_BOARD=pico2_w -DNDN_WIFI="${NDN_WIFI:-OFF}" -DCMAKE_BUILD_TYPE=Release
cmake --build build/pico2_w -j4
mkdir -p delivery
cp build/pico2_w/NDNMesh-AI.uf2 build/pico2_w/NDNMesh-AI.elf build/pico2_w/NDNMesh-AI.elf.map delivery/
arm-none-eabi-size -A delivery/NDNMesh-AI.elf > delivery/size.txt
