#!/bin/bash
# Runs the whole suite against the mock TV (needs python3 and ffmpeg).
set -e
cd "$(dirname "$0")"
exec python3 -W ignore::ResourceWarning -m unittest test_crypto test_enc test_secure_transport test_plaintext_serving test_e2e test_ai test_assistant test_mirror test_cast test_agents test_stats test_grokbot test_theme_set test_no_theme test_liftoff_power test_living test_omastorm test_media test_session_daemon test_tailnet test_mcp_bridge test_forget_tv test_bar_popup test_bar_features test_tv_223 test_camera test_actions test_netpolicy test_maker test_newyear test_wrapped test_diagnostics test_on_air test_briefing test_local_model test_monitor_packs test_photos "$@"
