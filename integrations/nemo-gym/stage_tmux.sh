apt-get update -qq
export DEBIAN_FRONTEND=noninteractive
apt-get install -qqy --no-install-recommends tmux
d=/opt/wg-terminal
mkdir -p "$d"/bin
cp /usr/bin/tmux "$d"/bin/tmux
ldd /usr/bin/tmux | awk '$1 ~ /^(libevent|libutempter|libtinfo)/ {print $3}' | xargs -I '{}' cp -L '{}' "$d"
printf '%s\n' '#!/bin/sh' 'LD_LIBRARY_PATH=/opt/wg-terminal exec /opt/wg-terminal/bin/tmux "$@"' >"$d"/tmux
chmod +x "$d"/tmux
ls "$d";tmux -V
