"""
rbpilot: tell a one-touch turn signal tap from a full (locked) turn signal.

ccNC Hyundai/Kia CAN-FD cars report the lever itself in BLINKER_STALKS (0x3c1):
  LEFT_BLINKER / RIGHT_BLINKER            lever pushed that way (light touch or locked)
  LEFT_BLINKER_SOFT / RIGHT_BLINKER_SOFT  lever in the light-touch position only

Measured on a 2024 Sonata N Line (15 events, Dec 2026):
  tap:  lever + soft on for 0.14-0.20 s, then both off. The car then flashes 3 times.
  hold: soft drops within 0.17 s and the lever bit stays on until the signal cancels.
"""
from opendbc.car import structs

BlinkerLever = structs.CarStateSP.BlinkerLever

HOLD_LOCKED_FRAMES = 5     # lever locked without soft for 0.05 s at 100 Hz -> hold
HOLD_SOFT_FRAMES = 100     # light-touch held for 1 s also means a continuous signal -> hold
TAP_MAX_FRAMES = 600       # a tap's 3 flashes take ~2.4 s; never keep "tap" longer than 6 s
TAP_LAMP_GRACE_FRAMES = 100  # lamps may not have started yet right after release


class _Side:
  def __init__(self):
    self.state = BlinkerLever.none
    self.frames = 0
    self.locked_frames = 0

  def reset(self):
    self.state = BlinkerLever.none
    self.frames = 0
    self.locked_frames = 0

  def update(self, lever: bool, soft: bool, lamp: bool) -> None:
    deflected = lever or soft
    locked = lever and not soft
    self.locked_frames = self.locked_frames + 1 if locked else 0
    self.frames += 1

    if self.state in (BlinkerLever.none, BlinkerLever.tap):
      if deflected:
        # a new movement of the lever starts a new classification (a second tap means a second lane change)
        self.state = BlinkerLever.pending
        self.frames = 0
      elif self.state == BlinkerLever.tap:
        lamp_done = not lamp and self.frames > TAP_LAMP_GRACE_FRAMES
        if lamp_done or self.frames > TAP_MAX_FRAMES:
          self.reset()

    if self.state == BlinkerLever.pending:
      if self.locked_frames >= HOLD_LOCKED_FRAMES or (soft and self.frames >= HOLD_SOFT_FRAMES):
        self.state = BlinkerLever.hold
      elif not deflected:
        self.state = BlinkerLever.tap
        self.frames = 0

    elif self.state == BlinkerLever.hold:
      if not deflected:
        self.reset()


class BlinkerLeverTracker:
  def __init__(self):
    self.left = _Side()
    self.right = _Side()

  def update(self, left_lever: bool, left_soft: bool, right_lever: bool, right_soft: bool,
             left_lamp: bool, right_lamp: bool) -> tuple[BlinkerLever, BlinkerLever]:
    # moving the lever the other way cancels the first side
    if left_lever or left_soft:
      self.right.reset()
    elif right_lever or right_soft:
      self.left.reset()

    self.left.update(left_lever, left_soft, left_lamp)
    self.right.update(right_lever, right_soft, right_lamp)
    return self.left.state, self.right.state
