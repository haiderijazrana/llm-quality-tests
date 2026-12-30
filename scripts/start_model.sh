#!/usr/bin/env bash
# Download a small open model and serve it on http://127.0.0.1:8080/v1 (Linux x64).
# Versions and checksums are pinned, so every run tests exactly the same model.
set -euo pipefail

LLAMA=b13840
LLAMA_SHA=c5162aba5617c4dc67ed8930652bd951f6711d40608a5256ef21c902a2f525a6
MODEL=qwen2.5-1.5b-instruct-q4_k_m.gguf
MODEL_REV=91cad51170dc346986eccefdc2dd33a9da36ead9
MODEL_SHA=6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e

mkdir -p models llama
if [ ! -f "models/$MODEL" ]; then
  curl -fL --retry 3 -o "models/$MODEL" "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/$MODEL_REV/$MODEL"
fi
if [ ! -f llama/llama.tar.gz ]; then
  curl -fL --retry 3 -o llama/llama.tar.gz "https://github.com/ggml-org/llama.cpp/releases/download/$LLAMA/llama-$LLAMA-bin-ubuntu-x64.tar.gz"
fi
echo "$MODEL_SHA  models/$MODEL" | sha256sum -c -
echo "$LLAMA_SHA  llama/llama.tar.gz" | sha256sum -c -
tar -xzf llama/llama.tar.gz -C llama

server=$(find "$PWD/llama" -name llama-server -type f | head -1)
LD_LIBRARY_PATH="$(dirname "$server")" nohup "$server" -m "models/$MODEL" --host 127.0.0.1 --port 8080 -c 4096 --parallel 1 > llama/server.log 2>&1 &

for _ in $(seq 60); do
  curl -sf http://127.0.0.1:8080/health > /dev/null && echo "Model is ready" && exit 0
  sleep 2
done
tail -50 llama/server.log
exit 1
