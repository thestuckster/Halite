#!/bin/bash
# The starter kit uses the classic GOPATH layout (src/hlt), so turn modules off.
export GOPATH="$(pwd)"
export GO111MODULE=off

go build -o MyBot MyBot.go && go build -o RandomBot RandomBot.go && \
    ./halite -d "30 30" "./MyBot" "./RandomBot"
