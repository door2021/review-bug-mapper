"""Settings are split by environment.

* base.py  - shared by every environment; reads secrets from the environment
* local.py - your machine (DEBUG on)
* test.py  - pytest (fast, isolated, telemetry off)

DJANGO_SETTINGS_MODULE picks one. Production settings arrive with deployment.
"""
