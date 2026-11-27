#!/bin/bash

# DB Migration
flask db upgrade

exec gunicorn --config /opt/bbb-visio/gunicorn.conf.py wsgi:app
