from types import SimpleNamespace
from unittest.mock import patch

from openpilot.common.test import OpenpilotTestCase
from openpilot.selfdrive.ui.onroad.alert_renderer import (
  ALERT_COLORS, ALERT_CRITICAL_TIMEOUT, Alert, AlertRenderer, AlertSize, AlertStatus, _alert_background_color,
)


def rgba(color):
  return color.r, color.g, color.b, color.a


class TestSteerWarningRenderer(OpenpilotTestCase):
  def test_pulse_is_limited_to_exact_alert_type(self):
    base = ALERT_COLORS[AlertStatus.userPrompt]
    initial = rgba(base)
    alert = Alert(status=AlertStatus.userPrompt, alert_type="steerFaultWarning/warning")
    assert rgba(_alert_background_color(alert, 0.0)) == initial
    dim = rgba(_alert_background_color(alert, 0.5))
    assert dim == tuple(round(c * 0.55) for c in initial[:3]) + (initial[3],)
    assert rgba(_alert_background_color(alert, 1.0)) == initial
    for t in (0.1, 0.25, 0.4, 0.75):
      current = rgba(_alert_background_color(alert, t))
      assert all(lo <= x <= hi for x, lo, hi in zip(current[:3], dim[:3], initial[:3], strict=True))
      assert current[3] == initial[3]
    assert rgba(base) == initial
    for other in (Alert(status=AlertStatus.userPrompt), Alert(status=AlertStatus.userPrompt, alert_type="steerFaultWarning"),
                  ALERT_CRITICAL_TIMEOUT, Alert(status=999)):
      assert rgba(_alert_background_color(other, 0.0)) == rgba(_alert_background_color(other, 0.5))

  def test_alert_type_is_taken_from_selfdrive_state(self):
    state = SimpleNamespace(alertText1="Steering Fault May Be Imminent", alertText2="",
                            alertSize=SimpleNamespace(raw=AlertSize.small), alertStatus=SimpleNamespace(raw=AlertStatus.userPrompt),
                            alertType="steerFaultWarning/warning")
    sm = {'selfdriveState': state}
    class SubMaster(dict):
      recv_frame = {'selfdriveState': 1}
      updated = {'selfdriveState': True}
    with patch('openpilot.selfdrive.ui.onroad.alert_renderer.ui_state', SimpleNamespace(started_frame=1)):
      alert = AlertRenderer.get_alert(None, SubMaster(sm))
    assert alert.alert_type == state.alertType
    assert alert.text1 == state.alertText1
