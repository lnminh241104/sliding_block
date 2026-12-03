"""Physics formula tests. Run: python -m unittest -v"""
import unittest
import math
import numpy as np
from main import calculate, simulate


class PhysicsTests(unittest.TestCase):
    def test_reference(self):
        # Input: m=0.5 kg, v0=4 m/s, mu=0.2, g=9.8 m/s^2, L=5 m.
        # Expected: F=0.98 N, a=-1.96 m/s^2, t=2.040816 s,
        # both distances=4.081633 m, KE=4 J, maximum speed=4.427189 m/s.
        r = calculate(0.5, 4, 0.2, 9.8, 5)
        self.assertAlmostEqual(r['force'], 0.98)
        self.assertAlmostEqual(r['acceleration'], -1.96)
        self.assertAlmostEqual(r['t_stop'], 2.0408163265)
        self.assertAlmostEqual(r['d_stop'], 4.0816326531)
        self.assertAlmostEqual(r['d_energy'], 4.0816326531)
        self.assertAlmostEqual(r['ke0'], 4.0)
        self.assertAlmostEqual(r['v_max'], 4.4271887242)
        self.assertTrue(r['passed'])

    def test_double_speed(self):
        # Input: m=0.5, v0=8, mu=0.2, g=9.8, L=5.
        # Expected: F=0.98 N, t=4.081633 s, d=16.326531 m, KE=16 J.
        r = calculate(0.5, 8, 0.2, 9.8, 5)
        self.assertAlmostEqual(r['force'], 0.98)
        self.assertAlmostEqual(r['t_stop'], 4.0816326531)
        self.assertAlmostEqual(r['d_stop'], 16.3265306122)
        self.assertAlmostEqual(r['d_energy'], 16.3265306122)
        self.assertAlmostEqual(r['ke0'], 16)
        self.assertFalse(r['passed'])

    def test_double_mass(self):
        # Input: m=1, v0=4, mu=0.2, g=9.8, L=5.
        # Expected: F=1.96 N, a=-1.96, t=2.040816 s, d=4.081633 m, KE=8 J.
        r = calculate(1, 4, 0.2, 9.8, 5)
        self.assertAlmostEqual(r['force'], 1.96)
        self.assertAlmostEqual(r['acceleration'], -1.96)
        self.assertAlmostEqual(r['t_stop'], 2.0408163265)
        self.assertAlmostEqual(r['d_stop'], 4.0816326531)
        self.assertAlmostEqual(r['d_energy'], 4.0816326531)
        self.assertAlmostEqual(r['ke0'], 8)

    def test_double_friction(self):
        # Input: m=0.5, v0=4, mu=0.4, g=9.8, L=5.
        # Expected: F=1.96 N, a=-3.92, t=1.020408 s, d=2.040816 m, KE=4 J.
        r = calculate(0.5, 4, 0.4, 9.8, 5)
        self.assertAlmostEqual(r['force'], 1.96)
        self.assertAlmostEqual(r['acceleration'], -3.92)
        self.assertAlmostEqual(r['t_stop'], 1.0204081633)
        self.assertAlmostEqual(r['d_stop'], 2.0408163265)
        self.assertAlmostEqual(r['d_energy'], 2.0408163265)
        self.assertAlmostEqual(r['ke0'], 4)

    def test_zero_speed(self):
        # Input: m=0.5, v0=0, mu=0.2, g=9.8, L=5.
        # Expected: no motion, zero force, stopping time, distance and energy.
        r = calculate(0.5, 0, 0.2, 9.8, 5)
        for key in ('force', 't_stop', 'd_stop', 'd_energy', 'ke0'):
            self.assertEqual(r[key], 0)

    def test_zero_friction(self):
        # Input: m=0.5, v0=4, mu=0, g=9.8, L=5; observe 6 s.
        # Expected: no finite stop, F=0, x(6)=24 m, speed=4 m/s, KE=4 J, loss=0.
        r = calculate(0.5, 4, 0, 9.8, 5)
        self.assertEqual(r['force'], 0)
        for key in ('t_stop', 'd_stop', 'd_energy'):
            self.assertEqual(r[key], math.inf)
        t, x, v, ke, loss, residual = simulate(0.5, 4, 0, 9.8, 5, 6, 1)
        self.assertAlmostEqual(x[-1], 24)
        np.testing.assert_allclose(v, 4)
        np.testing.assert_allclose(ke, 4)
        np.testing.assert_allclose(loss, 0)
        np.testing.assert_allclose(residual, 0)

    def test_zero_speed_and_friction(self):
        # Input: m=0.5, v0=0, mu=0, g=9.8, L=5.
        # Expected: immediate rest, no division by zero, zero distance and energy.
        r = calculate(0.5, 0, 0, 9.8, 5)
        for key in ('force', 't_stop', 'd_stop', 'd_energy', 'ke0'):
            self.assertEqual(r[key], 0)

    def test_invalid_friction(self):
        # Input: m=0.5, v0=4, mu=-0.2, g=9.8, L=5.
        # Expected: ValueError, because a negative friction coefficient is invalid.
        with self.assertRaises(ValueError):
            calculate(0.5, 4, -0.2, 9.8, 5)

    def test_motion_and_energy(self):
        # Input: reference case, end_time=3 s, dt=1 s.
        # Expected at t=1 s: x=3.02 m, v=2.04 m/s, KE=1.0404 J, loss=2.9596 J.
        # Expected at t=3 s: x=4.081633 m, v=0, KE=0, loss=4 J.
        # Expected throughout: KE + dissipated energy = 4 J, no reverse motion.
        t, x, v, ke, loss, residual = simulate(0.5, 4, 0.2, 9.8, 5, 3, 1)
        i = np.where(t == 1)[0][0]
        self.assertAlmostEqual(x[i], 3.02)
        self.assertAlmostEqual(v[i], 2.04)
        self.assertAlmostEqual(ke[i], 1.0404)
        self.assertAlmostEqual(loss[i], 2.9596)
        self.assertAlmostEqual(x[-1], 4.0816326531)
        self.assertEqual(v[-1], 0)
        self.assertEqual(ke[-1], 0)
        self.assertAlmostEqual(loss[-1], 4)
        np.testing.assert_allclose(loss, 0.98*x, atol=1e-8)
        np.testing.assert_allclose(residual, 0, atol=1e-8)
        self.assertTrue(np.all(v >= 0))
        self.assertTrue(np.all(np.diff(x) >= -1e-10))
        stopped = t >= 2.040816326530612
        np.testing.assert_allclose(x[stopped], 4.0816326531)
        np.testing.assert_allclose(v[stopped], 0)

    def test_track_length(self):
        # Input: reference case with L=3 m and L=5 m.
        # Expected: 3 m fails, 5 m passes (required distance=4.081633 m).
        self.assertFalse(calculate(0.5, 4, 0.2, 9.8, 3)['passed'])
        self.assertTrue(calculate(0.5, 4, 0.2, 9.8, 5)['passed'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
