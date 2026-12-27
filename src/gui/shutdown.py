# Decompiled with PyLingual (https://pylingual.io)
# Internal filename: 'src\\gui\\shutdown.py'
# Bytecode version: 3.12.0rc2 (3531)
# Source timestamp: 1970-01-01 00:00:00 UTC (0)

"""Helpers for shutting down GUI-owned background services."""
def _call_if_exists(target, method_name: str, *args, **kwargs):
    if target is None:
        return
    else:
        method = getattr(target, method_name, None)
        if callable(method):
            try:
                method(*args, **kwargs)
            except TypeError:
                method()
def shutdown_main_window_services(window, immediate=False):
    """Stop non-worker services so the app can exit cleanly."""
    _call_if_exists(getattr(window, 'input_controller', None), 'stop_listening', immediate=immediate)
