#!/bin/bash

INSTALL_DIR="$HOME/ffmpeg"
mkdir -p "$INSTALL_DIR"
cd "$INSTALL_DIR" || exit
wget https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz
tar -xf ffmpeg-release-amd64-static.tar.xz
cd ffmpeg-*-static || exit
cp ffmpeg "$INSTALL_DIR/"
cp ffprobe "$INSTALL_DIR/"
cd "$INSTALL_DIR" || exit
rm -rf ffmpeg-*-static ffmpeg-release-amd64-static.tar.xz

echo ""
echo "FFmpeg Installed!"
echo "Path Of FFmpeg:"
echo "$INSTALL_DIR/ffmpeg"