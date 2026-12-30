#!/bin/sh
set -e

flask --app wsgi db upgrade
flask --app wsgi bootstrap-admin
exec "$@"
