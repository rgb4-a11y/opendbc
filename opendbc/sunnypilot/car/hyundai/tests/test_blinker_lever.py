"""rbpilot: tap vs locked turn signal, from lever sequences recorded on a 2024 Sonata N Line."""
import unittest

from opendbc.sunnypilot.car.hyundai.blinker_lever import BlinkerLeverTracker, BlinkerLever


def run(tr, steps):
  """steps: list of (frames, left_lever, left_soft, right_lever, right_soft, left_lamp, right_lamp)"""
  out = None
  for n, *sig in steps:
    for _ in range(n):
      out = tr.update(*sig)
  return out


class TestBlinkerLever(unittest.TestCase):
  def test_idle(self):
    tr = BlinkerLeverTracker()
    self.assertEqual(run(tr, [(100, 0, 0, 0, 0, 0, 0)]), (BlinkerLever.none, BlinkerLever.none))

  def test_tap_right(self):
    tr = BlinkerLeverTracker()
    # light touch 0.16 s: pending until released
    self.assertEqual(run(tr, [(16, 0, 0, 1, 1, 0, 1)])[1], BlinkerLever.pending)
    # released: tap while the 3 flashes run
    self.assertEqual(run(tr, [(200, 0, 0, 0, 0, 0, 1)])[1], BlinkerLever.tap)
    # lamps done: back to none
    self.assertEqual(run(tr, [(1, 0, 0, 0, 0, 0, 0)])[1], BlinkerLever.none)

  def test_hold_through_soft(self):
    tr = BlinkerLeverTracker()
    run(tr, [(7, 1, 1, 0, 0, 1, 0)])
    self.assertEqual(run(tr, [(5, 1, 0, 0, 0, 1, 0)])[0], BlinkerLever.hold)
    self.assertEqual(run(tr, [(1000, 1, 0, 0, 0, 1, 0)])[0], BlinkerLever.hold)
    # self-cancel after the turn
    self.assertEqual(run(tr, [(1, 0, 0, 0, 0, 1, 0)])[0], BlinkerLever.none)

  def test_hold_direct(self):
    tr = BlinkerLeverTracker()
    self.assertEqual(run(tr, [(4, 0, 0, 1, 0, 0, 1)])[1], BlinkerLever.pending)
    self.assertEqual(run(tr, [(1, 0, 0, 1, 0, 0, 1)])[1], BlinkerLever.hold)

  def test_soft_held_long_is_hold(self):
    tr = BlinkerLeverTracker()
    self.assertEqual(run(tr, [(100, 1, 1, 0, 0, 1, 0)])[0], BlinkerLever.pending)
    self.assertEqual(run(tr, [(1, 1, 1, 0, 0, 1, 0)])[0], BlinkerLever.hold)

  def test_second_tap_restarts(self):
    tr = BlinkerLeverTracker()
    run(tr, [(15, 1, 1, 0, 0, 1, 0), (50, 0, 0, 0, 0, 1, 0)])
    self.assertEqual(run(tr, [(1, 1, 1, 0, 0, 1, 0)])[0], BlinkerLever.pending)
    self.assertEqual(run(tr, [(15, 1, 1, 0, 0, 1, 0), (1, 0, 0, 0, 0, 1, 0)])[0], BlinkerLever.tap)

  def test_opposite_direction_cancels(self):
    tr = BlinkerLeverTracker()
    run(tr, [(15, 1, 1, 0, 0, 1, 0), (20, 0, 0, 0, 0, 1, 0)])
    left, right = run(tr, [(1, 0, 0, 1, 1, 0, 1)])
    self.assertEqual((left, right), (BlinkerLever.none, BlinkerLever.pending))

  def test_tap_times_out(self):
    tr = BlinkerLeverTracker()
    run(tr, [(15, 1, 1, 0, 0, 1, 0)])
    self.assertEqual(run(tr, [(601, 0, 0, 0, 0, 1, 0)])[0], BlinkerLever.tap)
    self.assertEqual(run(tr, [(1, 0, 0, 0, 0, 1, 0)])[0], BlinkerLever.none)


if __name__ == "__main__":
  unittest.main()
