#!/bin/bash

# DB Migration
flask db upgrade

gunicorn --config /opt/bbb-visio/gunicorn.conf.py wsgi:app
