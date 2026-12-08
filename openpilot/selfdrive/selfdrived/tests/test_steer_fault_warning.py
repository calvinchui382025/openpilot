import copy

from openpilot.cereal import custom, log
from opendbc.car.structs import car
from openpilot.common.test import OpenpilotTestCase
from openpilot.common.realtime import DT_CTRL
from openpilot.selfdrive.selfdrived.alertmanager import AlertManager
from openpilot.selfdrive.selfdrived.events import EVENTS, ET
from openpilot.sunnypilot.selfdrive.selfdrived.events import EVENTS_SP
from openpilot.sunnypilot.selfdrive.selfdrived.events_base import Priority

EventName = log.OnroadEvent.EventName
VisualAlert = car.CarControl.HUDControl.VisualAlert
AudibleAlert = log.SelfdriveState.AudibleAlert


class TestSteerFaultWarning(OpenpilotTestCase):
  def test_predictive_warning_is_visible_without_sound_or_car_hud(self):
    alert = EVENTS[EventName.steerFaultWarning][ET.WARNING]
    assert alert.alert_text_1 == "Steering Fault May Be Imminent"
    assert alert.alert_size == log.SelfdriveState.AlertSize.small
    assert alert.alert_status == log.SelfdriveState.AlertStatus.userPrompt
    assert alert.priority == Priority.LOW
    assert alert.duration == int(1.8 / DT_CTRL)
    assert alert.visual_alert == VisualAlert.none
    assert alert.audible_alert == AudibleAlert.none

  def test_fault_alerts_keep_their_urgent_channels(self):
    permanent = EVENTS[EventName.steerUnavailable][ET.IMMEDIATE_DISABLE]
    mismatch = EVENTS_SP[custom.OnroadEventSP.EventName.controlsMismatchLateral][ET.IMMEDIATE_DISABLE]
    temporary = EVENTS[EventName.steerTempUnavailable][ET.SOFT_DISABLE](None, None, None, False, 100, None)
    for alert in (permanent, mismatch):
      assert alert.visual_alert == VisualAlert.steerRequired
      assert alert.audible_alert == AudibleAlert.warningImmediate
      assert alert.priority == Priority.HIGHEST
    assert temporary.visual_alert == VisualAlert.steerRequired
    assert temporary.audible_alert == AudibleAlert.warningSoft
    assert temporary.priority == Priority.MID

  def test_higher_priority_fault_wins(self):
    warning = copy.copy(EVENTS[EventName.steerFaultWarning][ET.WARNING])
    fault = copy.copy(EVENTS[EventName.steerUnavailable][ET.IMMEDIATE_DISABLE])
    warning.alert_type, fault.alert_type = "steerFaultWarning/warning", "steerUnavailable/immediateDisable"
    manager = AlertManager()
    manager.add_many(0, [fault, warning])
    manager.process_alerts(0, set())
    assert manager.current_alert is fault

  def test_standstill_clears_only_named_warning_and_allows_fresh_warning(self):
    warning = copy.copy(EVENTS[EventName.steerFaultWarning][ET.WARNING])
    other = copy.copy(EVENTS[EventName.steerTempUnavailableSilent][ET.WARNING])
    fault = copy.copy(EVENTS[EventName.steerUnavailable][ET.IMMEDIATE_DISABLE])
    warning.alert_type, warning.event_type = "steerFaultWarning/warning", ET.WARNING
    other.alert_type, other.event_type = "steerTempUnavailableSilent/warning", ET.WARNING
    fault.alert_type, fault.event_type = "steerUnavailable/immediateDisable", ET.IMMEDIATE_DISABLE
    manager = AlertManager()
    manager.add_many(0, [warning])
    manager.process_alerts(0, set())
    assert manager.current_alert is warning
    manager.process_alerts(1, set(), {warning.alert_type})
    assert manager.current_alert is not warning
    manager.add_many(2, [warning, other, fault])
    manager.process_alerts(2, set(), {warning.alert_type})
    assert not manager.alerts[warning.alert_type].active(2)
    assert manager.current_alert is fault
    manager.process_alerts(3, {ET.IMMEDIATE_DISABLE}, {warning.alert_type})
    assert manager.current_alert is other
    manager.process_alerts(4, {ET.WARNING}, {warning.alert_type})
    manager.add_many(5, [warning])
    manager.process_alerts(5, set())
    assert manager.current_alert is warning
