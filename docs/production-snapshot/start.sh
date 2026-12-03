#!/bin/sh
set -eu
sed "s/__PORT__/${PORT:-3000}/g" /app/cfb-nginx.conf > /tmp/cfb-nginx.conf
python /app/cfb_feed.py &
python /app/react_api.py &
exec nginx -c /tmp/cfb-nginx.conf -g 'daemon off;'
