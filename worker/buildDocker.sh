#!/bin/sh
# Builds the bot sandbox image. docker-compose builds it too (service "sandbox").
cd "$(dirname "$0")"
docker build -t halite-sandbox:latest -f sandbox.Dockerfile .
