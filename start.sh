#!/bin/bash
echo "Lancement..."

# Lancement
./llama-b7268-bin-ubuntu-vulkan-x64/build/bin/llama-server -m ./models/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf -c 4096 --port 8080 --host 127.0.0.1 -ngl 99