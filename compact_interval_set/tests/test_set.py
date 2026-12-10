# Copyright (C) 2022, 2026  Terry Greeniaus
# SPDX-License-Identifier: LGPL-2.1-or-later
# See LICENSE for the full terms.
import math
import random
import unittest

from .. import Set
from ..compact_interval_set import union_merge, intersect_clip


def random_points(rng, n, hi):
    '''
    Returns a flat list of n random intervals with integer endpoints in
    [0, hi], in no particular order.  Intervals may overlap, touch or be
    empty, but are never reversed.
    '''
    points = []
    for _ in range(n):
        p0 = rng.randint(0, hi)
        p1 = rng.randint(p0, hi)
        points += [p0, p1]
    return points


def covered(points):
    '''
    Returns the set of integers covered by the [p0, p1) intervals in a flat
    points list.  For integer endpoints this is a brute-force model of a Set.
    '''
    ints = set()
    for i in range(0, len(points), 2):
        ints.update(range(points[i], points[i + 1]))
    return ints


def canonical(ints):
    '''
    Returns the flat points list that a Set holding exactly the integers in
    ints should have: one [start, end) interval per run of consecutive
    integers.
    '''
    points = []
    for v in sorted(ints):
        if points and points[-1] == v:
            points[-1] = v + 1
        else:
            points += [v, v + 1]
    return points


class TestSet(unittest.TestCase):
    def test_insert(self):
        s = Set()
        self.assertEqual(s.points, [])

        s = Set([10, 20])
        self.assertEqual(s.points, [10, 20])

        s = Set.from_intervals([10, 20,
                                0,  1])
        self.assertEqual(s.points, [0, 1, 10, 20])

        s = Set.from_intervals([10, 20,
                                0,  10])
        self.assertEqual(s.points, [0, 20])

        s = Set.from_intervals([10, 20,
                                0,  15])
        self.assertEqual(s.points, [0, 20])

        s = Set.from_intervals([10, 20,
                                10, 15])
        self.assertEqual(s.points, [10, 20])

        s = Set.from_intervals([10, 20,
                                10, 20])
        self.assertEqual(s.points, [10, 20])

        s = Set.from_intervals([10, 20,
                                10, 25])
        self.assertEqual(s.points, [10, 25])

        s = Set.from_intervals([10, 20,
                                15, 25])
        self.assertEqual(s.points, [10, 25])

        s = Set.from_intervals([10, 20,
                                20, 25])
        self.assertEqual(s.points, [10, 25])

        s = Set([10, 20,
                 21, 25])
        self.assertEqual(s.points, [10, 20, 21, 25])

        s = Set.from_intervals([10, 20,
                                5,  25])
        self.assertEqual(s.points, [5, 25])

        s = Set.from_intervals([10,        20,
                                -math.inf, 30])
        self.assertEqual(s.points, [-math.inf, 30])

        s = Set.from_intervals([10, 20,
                                0,  math.inf])
        self.assertEqual(s.points, [0, math.inf])

        s = Set.from_intervals([10, 20,
                                -math.inf,  math.inf])
        self.assertEqual(s.points, [-math.inf, math.inf])

        s = Set.from_intervals([0,   math.inf,
                                -10, -5,
                                25,  math.inf])
        self.assertEqual(s.points, [-10, -5, 0, math.inf])

        s = Set.from_intervals([-math.inf, 0,
                                5,         10,
                                -math.inf, -15])
        self.assertEqual(s.points, [-math.inf, 0, 5, 10])

        s = Set.from_intervals([-math.inf, math.inf,
                                5,         10])
        self.assertEqual(s.points, [-math.inf, math.inf])

    def test_insert_empty(self):
        s = Set()
        s.insert(5, 5)
        self.assertEqual(s.points, [])
        self.assertEqual(len(s), 0)
        self.assertEqual(s, Set())

        s.insert(-math.inf, -math.inf)
        s.insert(math.inf, math.inf)
        self.assertEqual(s.points, [])

        for p in (-5, 0, 5, 10, 15, 20, 30, 35):
            s = Set([0,  10,
                     20, 30])
            s.insert(p, p)
            self.assertEqual(s.points, [0, 10, 20, 30])

    def test_from_intervals_empty(self):
        self.assertEqual(Set.from_intervals([5, 5]).points, [])
        self.assertEqual(Set.from_intervals([5, 5]), Set())

        s = Set.from_intervals([0,  10,
                                20, 20])
        self.assertEqual(s.points, [0, 10])

        s = Set.from_intervals([5, 5,
                                1, 2])
        self.assertEqual(s.points, [1, 2])

    def test_union_empty(self):
        s = Set.from_intervals([5, 5]) | Set.from_intervals([1, 2])
        self.assertEqual(s.points, [1, 2])

        s = Set.from_intervals([1, 2]) | Set.from_intervals([5, 5])
        self.assertEqual(s.points, [1, 2])

        s = Set.from_intervals([5, 5]) | Set.from_intervals([5, 5])
        self.assertEqual(s.points, [])

    def test_insert_reversed(self):
        s = Set()
        with self.assertRaises(ValueError):
            s.insert(10, 5)
        self.assertEqual(s.points, [])

        s = Set([0, 20])
        with self.assertRaises(ValueError):
            s.insert(10, 5)
        self.assertEqual(s.points, [0, 20])

        s = Set([0, 20])
        with self.assertRaises(ValueError):
            s.insert(math.inf, -math.inf)
        self.assertEqual(s.points, [0, 20])

        with self.assertRaises(ValueError):
            Set.from_intervals([10, 5])

        with self.assertRaises(ValueError):
            Set.from_intervals([0,  10,
                                30, 20])

    def test_insert_nan(self):
        nan = math.nan
        for p0, p1 in ((nan, 1), (0, nan), (nan, nan),
                       (-math.inf, nan), (nan, math.inf)):
            for points in ([], [0, 10]):
                s = Set(points)
                with self.assertRaises(ValueError):
                    s.insert(p0, p1)
                self.assertEqual(s.points, points)

                with self.assertRaises(ValueError):
                    Set.from_intervals(points + [p0, p1])

    def test_from_intervals_odd(self):
        for points in ([1], [1, 2, 3], (0, 1, 2, 3, 4)):
            with self.assertRaises(ValueError):
                Set.from_intervals(points)

    def test_constructor(self):
        # Set(points) takes the list over as it is.
        points = [0, 10, 20, 30]
        s = Set(points)
        self.assertIs(s.points, points)
        self.assertEqual(Set().points, [])
        self.assertIsNot(Set().points, Set().points)

    def test_from_interval(self):
        inf = math.inf
        for p0, p1 in ((0, 10), (-inf, 0), (5, inf), (-inf, inf), (0.5, 0.75)):
            s = Set.from_interval(p0, p1)
            self.assertIsInstance(s, Set)
            self.assertEqual(s.points, [p0, p1])
        self.assertEqual(Set.from_interval(5, 5).points, [])
        for p0, p1 in ((10, 0), (math.nan, 1), (0, math.nan)):
            with self.assertRaises(ValueError):
                Set.from_interval(p0, p1)

    def test_from_intervals(self):
        s = Set.from_intervals([20, 30,
                                0,  10,
                                10, 15,
                                5,  5,
                                25, 40])
        self.assertEqual(s.points, [0, 15, 20, 40])
        self.assertEqual(Set.from_intervals([]).points, [])
        self.assertEqual(Set.from_intervals((1, 2)).points, [1, 2])
        for points in ([1], [10, 5], [math.nan, 1]):
            with self.assertRaises(ValueError):
                Set.from_intervals(points)

    def test_from_sorted_intervals(self):
        points = [0, 10, 20, 30]
        s = Set.from_sorted_intervals(points)
        self.assertEqual(s.points, [0, 10, 20, 30])
        self.assertEqual(Set.from_sorted_intervals([]).points, [])

    def test_copy(self):
        A = Set([0,  10,
                 20, 30])
        for B in (A.copy(), Set.copy(A)):
            self.assertEqual(B, A)
            self.assertIsNot(B.points, A.points)
            B.insert(40, 50)
            self.assertEqual(A.points, [0, 10, 20, 30])
        self.assertEqual(Set().copy().points, [])

    def test_from_intervals_random(self):
        rng = random.Random(1)
        for _ in range(1000):
            points = random_points(rng, rng.randint(0, 8),
                                   rng.choice((10, 30, 100)))
            self.assertEqual(Set.from_intervals(points).points,
                             canonical(covered(points)), msg=points)

    def assertUnion(self, a, b, expected):
        '''
        Checks that the union of the points lists a and b is expected, both
        through | and through union_merge(), in both orders.
        '''
        A, B = Set.from_intervals(a), Set.from_intervals(b)
        self.assertEqual((A | B).points, expected, msg=(a, b))
        self.assertEqual((B | A).points, expected, msg=(a, b))
        self.assertEqual(union_merge(A.points, B.points), expected,
                         msg=(a, b))
        self.assertEqual(union_merge(B.points, A.points), expected,
                         msg=(a, b))

    def test_union(self):
        self.assertUnion([0, 2,
                          4, 6,
                          8, 10], [1, 5,
                                   6, 9], [0, 10])
        self.assertUnion([0, 1,
                          4, 5], [2, 3,
                                  6, 7], [0, 1, 2, 3, 4, 5, 6, 7])
        self.assertUnion([0, 1], [1, 2], [0, 2])
        self.assertUnion([0, 10], [0, 5], [0, 10])
        self.assertUnion([0, 10], [], [0, 10])
        self.assertUnion([], [], [])
        self.assertUnion([-math.inf, 0], [0, math.inf],
                         [-math.inf, math.inf])
        self.assertUnion([-math.inf, 0,
                          10,        math.inf], [5, 6],
                         [-math.inf, 0, 5, 6, 10, math.inf])
        self.assertUnion([0,  10,
                          20, 30,
                          40, 50,
                          60, 70,
                          80, 90], [95, 99],
                         [0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 99])
        self.assertUnion([0,  10,
                          20, 30,
                          40, 50,
                          60, 70,
                          80, 90], [45, 65],
                         [0, 10, 20, 30, 40, 70, 80, 90])

        A = Set([0,  10,
                 20, 30])
        B = Set([5,  25])
        s = A | B
        self.assertEqual(s.points, [0, 30])
        self.assertEqual(A.points, [0, 10, 20, 30])
        self.assertEqual(B.points, [5, 25])
        self.assertEqual(A | A, A)

    def test_union_random(self):
        rng = random.Random(2)
        for _ in range(1000):
            hi = rng.choice((10, 30, 100))
            a  = random_points(rng, rng.randint(0, 8), hi)
            b  = random_points(rng, rng.randint(0, 8), hi)
            self.assertUnion(a, b, canonical(covered(a) | covered(b)))

    def assertIntersection(self, a, b, expected):
        '''
        Checks that the intersection of the points lists a and b is expected,
        both through & and through intersect_clip(), in both orders.
        '''
        A, B = Set.from_intervals(a), Set.from_intervals(b)
        self.assertEqual((A & B).points, expected, msg=(a, b))
        self.assertEqual((B & A).points, expected, msg=(a, b))
        self.assertEqual(intersect_clip(A.points, B.points), expected,
                         msg=(a, b))
        self.assertEqual(intersect_clip(B.points, A.points), expected,
                         msg=(a, b))

    def assertDifference(self, a, b, expected):
        '''
        Checks that the points list a minus the points list b is expected,
        both through - and through intersect_clip().
        '''
        A, B = Set.from_intervals(a), Set.from_intervals(b)
        self.assertEqual((A - B).points, expected, msg=(a, b))
        self.assertEqual(intersect_clip(B.points, A.points, invert=True),
                         expected, msg=(a, b))

    def test_intersection_edges(self):
        inf = math.inf
        self.assertIntersection([0, 10], [10, 20], [])
        self.assertIntersection([0, 10], [5, 20], [5, 10])
        self.assertIntersection([0, 10], [], [])
        self.assertIntersection([-inf, 0], [-inf, inf], [-inf, 0])
        self.assertIntersection([-inf, inf], [5, 6], [5, 6])
        self.assertIntersection([-inf, 0, 10, inf], [-inf, 5, 7, inf],
                                [-inf, 0, 10, inf])
        self.assertIntersection([0,  10,
                                 20, 30,
                                 40, 50,
                                 60, 70,
                                 80, 90], [25, 65],
                                [25, 30, 40, 50, 60, 65])
        self.assertIntersection([0,  10,
                                 20, 30,
                                 40, 50,
                                 60, 70,
                                 80, 90], [10, 20,
                                           30, 40,
                                           90, 95],
                                [])

    def test_difference_edges(self):
        inf = math.inf
        self.assertDifference([0, 10], [10, 20], [0, 10])
        self.assertDifference([0, 10], [5, 20], [0, 5])
        self.assertDifference([0, 10], [2, 4], [0, 2, 4, 10])
        self.assertDifference([0, 10], [0, 10], [])
        self.assertDifference([0, 10], [], [0, 10])
        self.assertDifference([], [0, 10], [])
        self.assertDifference([-inf, inf], [5, 6], [-inf, 5, 6, inf])
        self.assertDifference([-inf, inf], [-inf, 5], [5, inf])
        self.assertDifference([-inf, 0], [-inf, inf], [])
        self.assertDifference([0, 10], [-inf, 2, 8, inf], [2, 8])
        self.assertDifference([0,  10,
                               20, 30,
                               40, 50,
                               60, 70,
                               80, 90], [25, 65],
                              [0, 10, 20, 25, 65, 70, 80, 90])
        self.assertDifference([25, 65], [0,  10,
                                         20, 30,
                                         40, 50,
                                         60, 70,
                                         80, 90],
                              [30, 40, 50, 60])

    def test_intersection_difference_random(self):
        rng = random.Random(3)
        for _ in range(1000):
            hi = rng.choice((10, 30, 100))
            a  = random_points(rng, rng.randint(0, 8), hi)
            b  = random_points(rng, rng.randint(0, 8), hi)
            self.assertIntersection(a, b,
                                    canonical(covered(a) & covered(b)))
            self.assertDifference(a, b, canonical(covered(a) - covered(b)))
            self.assertDifference(b, a, canonical(covered(b) - covered(a)))

    def test_complement(self):
        s0 = Set()
        s1 = Set([-math.inf, math.inf])
        self.assertEqual(~s0, s1)
        self.assertEqual(s0, ~s1)
        self.assertEqual( s0 | ~s0, s1)
        self.assertEqual(~s0 |  s0, s1)
        self.assertEqual( s1 | ~s1, s1)
        self.assertEqual(~s1 |  s1, s1)
        self.assertEqual( s0 |  s1, s1)

        s2 = Set([0,  10,
                  20, 30,
                  40, 50,
                  ])
        s3 = Set([-math.inf, 0,
                  10,        20,
                  30,        40,
                  50,        math.inf,
                  ])
        self.assertEqual(~s2, s3)
        self.assertEqual(s2, ~s3)
        self.assertEqual( s2 | ~s2, s1)
        self.assertEqual(~s2 |  s2, s1)
        self.assertEqual( s3 | ~s3, s1)
        self.assertEqual(~s3 |  s3, s1)
        self.assertEqual( s2 |  s3, s1)

        s4 = Set([20, 30])
        s5 = Set([-math.inf, 20,
                  30,        math.inf,
                  ])
        self.assertEqual(~s4, s5)
        self.assertEqual(s4, ~s5)

        s6 = Set([-math.inf, 20])
        s7 = Set([20,        math.inf])
        self.assertEqual(~s6, s7)
        self.assertEqual(s6, ~s7)

        s8 = ~s2
        s8.insert(0, 50)
        self.assertEqual(s2.points, [0, 10, 20, 30, 40, 50])

    def test_complement_random(self):
        rng    = random.Random(4)
        full   = Set([-math.inf, math.inf])
        for _ in range(1000):
            points = random_points(rng, rng.randint(0, 8), 30)
            if points and rng.random() < 0.5:
                points[0] = -math.inf
            if points and rng.random() < 0.5:
                points[-1] = math.inf
            A = Set.from_intervals(points)
            self.assertEqual(~~A, A, msg=points)
            self.assertEqual((A & ~A).points, [], msg=points)
            self.assertEqual(A | ~A, full, msg=points)
            for p in (-math.inf, -1, 0, 5, 15, 30, 31, math.inf):
                self.assertNotEqual(p in A, p in ~A, msg=(points, p))

    def test_difference(self):
        s0 = Set()
        s1 = Set([0,   10,
                  20,  30,
                  40,  50,
                  60,  70,
                  80,  90,
                  100, 110,
                  200, 210,
                  ])
        s2 = Set([10, 15,     # No overlap.
                  19, 31,     # Full overlap.
                  45, 48,     # Split.
                  65, 70,     # Back overlap.
                  75, 85,     # Front overlap.
                  ])
        s3 = Set([0,   10,
                  40,  45,
                  48,  50,
                  60,  65,
                  85,  90,
                  100, 110,
                  200, 210,
                  ])
        self.assertEqual(s1 - s1, s0)
        self.assertEqual(s1 - s2, s3)

    def test_intersection(self):
        s1 = Set([0,   10,
                  20,  30,
                  40,  50,
                  60,  70,
                  80,  90,
                  100, 110,
                  200, 210,
                  ])
        s2 = Set.from_intervals([10, 15,     # No overlap.
                                 19, 31,     # Full overlap.
                                 45, 48,     # Split.
                                 65, 75,     # Back overlap.
                                 75, 85,     # Front overlap.
                                 ])
        s3 = Set([20, 30,
                  45, 48,
                  65, 70,
                  80, 85,
                  ])
        self.assertEqual(s1 & s2, s3)

    def test_gaps(self):
        s1 = Set([0,   10,
                  20,  30,
                  40,  50,
                  60,  70,
                  80,  90,
                  100, 110,
                  200, 210,
                  ])
        s2 = Set([-1000, 1000])
        s3 = Set([-1000, 0,
                  10,    20,
                  30,    40,
                  50,    60,
                  70,    80,
                  90,    100,
                  110,   200,
                  210,   1000,
                  ])
        self.assertEqual(s2 - s1, s3)

    def test_contains(self):
        s1 = Set([-math.inf, -10,
                  0,         10,
                  20,        30,
                  40,        50,
                  60,        math.inf,
                  ])
        self.assertIn(-math.inf, s1)
        self.assertIn(-1000000, s1)
        self.assertIn(-11, s1)
        self.assertNotIn(-10, s1)
        self.assertNotIn(-5, s1)
        self.assertNotIn(-1, s1)
        self.assertIn(0, s1)
        self.assertIn(5.5, s1)
        self.assertIn(9, s1)
        self.assertNotIn(10, s1)
        self.assertNotIn(15, s1)
        self.assertNotIn(19, s1)
        self.assertIn(20, s1)
        self.assertIn(25, s1)
        self.assertIn(29, s1)
        self.assertNotIn(30, s1)
        self.assertNotIn(35, s1)
        self.assertNotIn(39, s1)
        self.assertIn(40, s1)
        self.assertIn(45, s1)
        self.assertIn(49, s1)
        self.assertNotIn(50, s1)
        self.assertNotIn(55, s1)
        self.assertNotIn(59, s1)
        self.assertIn(60, s1)
        self.assertIn(1000000, s1)
        self.assertIn(math.inf, s1)

        s2 = Set()
        self.assertNotIn(-math.inf, s2)
        self.assertNotIn(      -10, s2)
        self.assertNotIn(        0, s2)
        self.assertNotIn(       10, s2)
        self.assertNotIn( math.inf, s2)

        s3 = Set([0,  10,
                  20, 30,
                  40, 50,
                  ])
        self.assertNotIn(-1, s3)
        self.assertIn(0, s3)
        self.assertIn(5.5, s3)
        self.assertIn(9, s3)
        self.assertNotIn(10, s3)
        self.assertNotIn(15, s3)
        self.assertNotIn(19, s3)
        self.assertIn(20, s3)
        self.assertIn(25, s3)
        self.assertIn(29, s3)
        self.assertNotIn(30, s3)
        self.assertNotIn(35, s3)
        self.assertNotIn(39, s3)
        self.assertIn(40, s3)
        self.assertIn(45, s3)
        self.assertIn(49, s3)
        self.assertNotIn(50, s3)

    def test_contains_nan(self):
        # bisect never finds NaN less than anything, so it always returns
        # the end of the points list, which is outside every interval.
        for points in ([],
                       [0, 10],
                       [-math.inf, math.inf],
                       [-math.inf, 0, 10, 20, 30, math.inf]):
            self.assertNotIn(math.nan, Set(points), msg=points)

    def test_covers(self):
        inf = math.inf
        s = Set([-inf, 0,
                 10,   20,
                 30,   inf])
        for p0, p1 in ((-inf, 0), (-inf, -inf), (-5, 0), (10, 20), (12, 15),
                       (10, 11), (30, inf), (40, inf), (inf, inf), (5, 5),
                       (15, 15), (35, 36)):
            self.assertTrue(s.covers(p0, p1), msg=(p0, p1))
        for p0, p1 in ((-inf, 1), (-1, 10), (0, 1), (5, 15), (9, 11),
                       (15, 21), (20, 30), (25, 35), (-inf, inf)):
            self.assertFalse(s.covers(p0, p1), msg=(p0, p1))
        self.assertTrue(Set().covers(5, 5))
        self.assertFalse(Set().covers(0, 1))
        self.assertTrue(Set([-inf, inf]).covers(-inf, inf))
        with self.assertRaises(ValueError):
            s.covers(20, 10)
        with self.assertRaises(ValueError):
            s.covers(math.nan, 1)

    def test_covers_random(self):
        rng = random.Random(5)
        for _ in range(1000):
            points = random_points(rng, rng.randint(0, 6), 30)
            s      = Set.from_intervals(points)
            ints   = covered(points)
            p0     = rng.randint(0, 31)
            p1     = rng.randint(p0, 31)
            self.assertEqual(s.covers(p0, p1),
                             set(range(p0, p1)) <= ints, msg=(points, p0, p1))

    def test_iter(self):
        s1 = Set([-math.inf, -10,
                  0,         10,
                  20,        30,
                  40,        50,
                  60,        math.inf,
                  ])
        i1 = [(-math.inf, -10),
              (0,         10),
              (20,        30),
              (40,        50),
              (60,        math.inf),
              ]
        for e1, e2 in zip(s1, i1):
            self.assertEqual(e1, e2)
        self.assertEqual(list(s1), i1)
        self.assertEqual(list(Set()), [])

    def test_subscript(self):
        s1 = Set([-math.inf, -10,
                  0,         10,
                  20,        30,
                  40,        50,
                  60,        math.inf,
                  ])
        i1 = [(-math.inf, -10),
              (0,         10),
              (20,        30),
              (40,        50),
              (60,        math.inf),
              ]
        self.assertEqual(s1[0], i1[0])
        self.assertEqual(s1[1], i1[1])
        self.assertEqual(s1[2], i1[2])
        self.assertEqual(s1[3], i1[3])
        self.assertEqual(s1[4], i1[4])

    def test_len(self):
        s1 = Set([-math.inf, -10,
                  0,         10,
                  20,        30,
                  40,        50,
                  60,        math.inf,
                  ])
        self.assertEqual(len(s1), 5)

        self.assertEqual(len(Set()), 0)
