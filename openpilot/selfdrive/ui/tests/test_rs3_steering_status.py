from types import SimpleNamespace
from unittest.mock import Mock, patch

import pyray as rl

from openpilot.common.test import OpenpilotTestCase
from openpilot.selfdrive.ui.sunnypilot.onroad import hud_renderer as hud


class TestRs3SteeringStatus(OpenpilotTestCase):
  def test_display_preference_freshness_and_alert_placement(self):
    class Messages(dict):
      alive = {"carStateIC": True}
      valid = {"carStateIC": True, "carParams": True}
      recv_frame = {"carStateIC": 2, "carParams": 2}

    rack = SimpleNamespace(steeringRackStatus="READY", steeringRackStatusMonoTime=1)
    sm = Messages(carParams=SimpleNamespace(carFingerprint=hud.VolkswagenCar.AUDI_A3_MK4), carStateIC=rack,
                  driverMonitoringState=SimpleNamespace(isRHD=False))
    state = SimpleNamespace(sm=sm, started_frame=1, show_rs3_steering_status=True)
    screen = rl.Rectangle(30, 30, 2100, 1020)
    renderer = SimpleNamespace(_font_semi_bold=Mock())

    with (patch.object(hud, "ui_state", state), patch.object(hud, "get_bottom_dev_ui_offset", return_value=0),
          patch.object(hud, "measure_text_cached", return_value=rl.Vector2(105, 35)),
          patch.object(rl, "draw_rectangle_rounded") as panel, patch.object(rl, "draw_text_ex") as text):
      def render(alert=None):
        text.reset_mock()
        hud.HudRendererSP.draw_rs3_rack_status(renderer, screen, alert)
        return text.call_args.args[1] if text.called else None

      for status in ("READY", "ACTIVE"):
        rack.steeringRackStatus = status
        assert render() == status
        assert text.call_args.args[-1] is hud.RACK_STATUS_COLORS[status]
      state.show_rs3_steering_status = False
      assert render() is None
      state.show_rs3_steering_status = True
      assert render() == "ACTIVE"
      sm.valid["carStateIC"] = False
      assert render() == "UNKNOWN"
      sm.valid["carStateIC"] = True
      banner = rl.Rectangle(70, 840, 2020, 170)
      assert render(banner) == "ACTIVE"
      badge = panel.call_args.args[0]
      assert badge.y + badge.height < banner.y
      assert render(screen) is None
      sm["carParams"].carFingerprint = hud.VolkswagenCar.CUPRA_BORN_MK1
      assert render() is None
