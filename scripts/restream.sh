#!/usr/bin/env bash
set -Eeuo pipefail

if [ "$#" -lt 3 ]; then
  echo "usage: $0 <sample_rate> <channels> <ffmpeg args...>" >&2
  exit 2
fi

sample_rate="$1"
shift
channels="$1"
shift
queue_size="${THREAD_QUEUE_SIZE:-1024}"
retry_delay="${FFMPEG_RESTART_DELAY:-0.5}"

# Preserve the incoming PCM stream on fd 3 so ffmpeg restarts keep reading it.
exec 3<&0
trap '' PIPE
# Hide RTMP stream keys (last URL path segment) from ffmpeg's output. Flushes at every \r or \n
# so ffmpeg's \r-terminated progress line still updates live.
exec 2> >(perl -e '
  $| = 1;
  sub r { $_[0] =~ s{(rtmps?://\S+/)[^/\s:\x27"]+}{$1<redacted>}gr }
  while (sysread(STDIN, $buf, 4096, length $buf)) {
    print r($1) and $buf = $2 if $buf =~ /\A(.*[\r\n])(.*)\z/s;
  }
  print r($buf);
' >&2)

while true; do
  if "${FFMPEG:-ffmpeg}" -hide_banner -loglevel info \
    -thread_queue_size "$queue_size" \
    -f s16le -ar "$sample_rate" -ac "$channels" -i pipe:3 \
    "$@"; then
    status=0
  else
    status=$?
  fi
  printf 'ffmpeg exited (%s); retrying in %ss\n' "$status" "$retry_delay" >&2
  sleep "$retry_delay"
done
