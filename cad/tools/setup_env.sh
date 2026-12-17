#!/usr/bin/env bash
# Sets up a throwaway Python environment for the Sparsh CAD scripts in /tmp.
# Usage:  source sparsh/cad/tools/setup_env.sh   then run:  $PY sparsh/cad/sparsh_cad.py
# On a normal desktop, `pip install cadquery==2.8.0 matplotlib` is all you need.
ENV=/tmp/cq
if [ ! -x "$ENV/bin/python" ]; then
  python3 -m venv "$ENV"
  "$ENV/bin/pip" install -q --no-cache-dir "cadquery==2.8.0" matplotlib 2>&1 | grep -v -i notice || true
fi
# OpenCASCADE/VTK link libGL even when nothing is drawn. This sandbox has none, so
# fetch the packages and unpack them in /tmp (nothing is installed system-wide).
if [ ! -e /tmp/gl/usr/lib64/libGL.so.1 ]; then
  mkdir -p /tmp/rpms /tmp/gl
  dnf install -y -q --downloadonly --downloaddir=/tmp/rpms --setopt=cachedir=/tmp/dnfcache \
      --setopt=logdir=/tmp --setopt=persistdir=/tmp/dnfp mesa-libGL libglvnd-glx \
      libXrender libXcursor libXft libXinerama libXfixes libXext libSM libICE >/dev/null 2>&1 || true
  for f in /tmp/rpms/*.rpm; do
    rpm2archive - < "$f" | tar -xz -C /tmp/gl 2>/dev/null
  done
fi
export LD_LIBRARY_PATH=/tmp/gl/usr/lib64:${LD_LIBRARY_PATH:-}
export MPLCONFIGDIR=/tmp/mpl
export PY="$ENV/bin/python"
