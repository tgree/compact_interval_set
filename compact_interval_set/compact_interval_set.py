# compact_interval_set: sets of [start, end) intervals, kept as one sorted
# list of points.
# Copyright (C) 2022, 2026  Terry Greeniaus
#
# This library is free software; you can redistribute it and/or
# modify it under the terms of the GNU Lesser General Public
# License as published by the Free Software Foundation; either
# version 2.1 of the License, or (at your option) any later version.
#
# This library is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
# Lesser General Public License for more details.
#
# You should have received a copy of the GNU Lesser General Public
# License along with this library; if not, see
# <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: LGPL-2.1-or-later
import math
import bisect


def invalid_interval_error(p0, p1):
    return ValueError('Interval [%r, %r) needs start <= end' % (p0, p1))


# __or__ uses union_merge() when one operand has more than this many times as
# many intervals as the other; otherwise it sorts and coalesces both.
UNION_MERGE_RATIO = 5


def union_merge(a, b):
    '''
    Returns the points list of the union of the sorted, coalesced points lists
    a and b.  The cost is O(k log n) plus copying, where k is the number of
    times the merge switches between a and b, so it wins when one list is much
    shorter than the other.
    '''
    # bisect finds whole runs of intervals in one list that lie strictly
    # before the next interval of the other, and they are copied as a slice.
    # Each pass of the loop starts with out[-1] < a[i] and out[-1] < b[j].
    i = j = 0
    out = []
    while i < len(a) and j < len(b):
        if b[j] < a[i]:
            a, b, i, j = b, a, j, i

        # a[i] <= b[j].  Copy a's intervals that end before b[j].
        k = bisect.bisect_left(a, b[j], i)
        if k % 2 == 0 and k > i:
            out += a[i:k]
            i = k
            continue

        # b[j] is in or touches a's interval starting at a[c]; copy the
        # intervals before it and absorb whatever overlaps.
        c = k - 1 if k % 2 else k
        out += a[i:c]
        s, e = a[c], a[c + 1]
        i = c + 2
        while True:
            k = bisect.bisect_right(b, e, j)
            if k % 2 == 0:
                j = k
                break
            e = b[k]
            a, b, i, j = b, a, k + 1, i
        out += (s, e)

    out += a[i:] if i < len(a) else b[j:]
    return out


# & and - use intersect_clip() when one operand has more than this many times
# as many intervals as the other; otherwise they walk both points lists.
INTERSECT_CLIP_RATIO = 2


def intersect_clip(a, b, invert=False):
    '''
    Returns the points list of A & B, or of ~A & B if invert is True, where a
    and b are the sorted, coalesced points lists of A and B.  Each interval of
    B is clipped against A with bisect, so the cost is O(m log n) plus the
    size of the result, for m intervals in B and n in A: it wins when B is
    much smaller than A.
    '''
    # bisect gives an odd index into a for a point inside A, and an even
    # one for a point inside ~A.
    inside = 0 if invert else 1
    out = []
    i = 0
    for k in range(0, len(b), 2):
        lo, hi = b[k], b[k + 1]
        i = bisect.bisect_right(a, lo, i)
        if i % 2 == inside:
            out.append(lo)
        j = bisect.bisect_left(a, hi, i)
        out += a[i:j]
        if j % 2 == inside:
            out.append(hi)
        i = j
    return out


class Set:
    '''
    Class containing points defined by [start, end) intervals.  Like any set, a
    point in the Set is present only once; this implies that intervals are
    coalesced as they are added to the Set.  Standard set operations are
    supported; it is assumed that points are all from the range [-inf, inf] and
    that infinities are valid interval endpoints.

    The following operators are defined for Set objects:

        A | B   - the union of A and B; all elements in at least one of A or B
        A & B   - the intersection of A and B; all elements in both A and B
        A - B   - the difference of A and B; all elements in A but not B
        ~A      - the complement of A; all elements not in A

    A Set keeps its intervals in points, a flat sorted list of their start
    and end points, in which each interval is non-empty and apart from the
    next.  Set(points) takes over such a list as it is, without checking or
    copying it; the from_*() builders make Sets from other input, and
    copy() copies one.
    '''
    def __init__(self, points=None):
        self.points = [] if points is None else points

    @staticmethod
    def from_interval(p0, p1):
        '''
        Returns a Set holding the interval [p0, p1), which is empty if
        p0 == p1.  Raises ValueError if p0 > p1 or either is NaN.
        '''
        if not p0 < p1:
            if p0 == p1:
                return Set()
            raise invalid_interval_error(p0, p1)
        return Set([p0, p1])

    @staticmethod
    def from_intervals(points):
        '''
        Returns a Set holding the intervals in points, a flat sequence of
        [start, end) pairs in any order, which may overlap, touch or be
        empty.  Raises ValueError for an odd number of points, or a reversed
        or NaN interval.  Takes O(n log n) time.
        '''
        if len(points) % 2:
            raise ValueError('Set needs an even number of points, got %d' %
                             len(points))
        out = []
        it = iter(points)
        for p0, p1 in sorted(zip(it, it)):
            if not p0 < p1:
                if p0 == p1:
                    continue
                raise invalid_interval_error(p0, p1)
            if out and p0 <= out[-1]:
                if p1 > out[-1]:
                    out[-1] = p1
            else:
                out += (p0, p1)
        return Set(out)

    @staticmethod
    def from_sorted_intervals(points):
        '''
        Returns a Set holding points, a flat list of [start, end) pairs
        already in a Set's form: sorted, each interval non-empty and apart
        from the next.  The Set takes over the list, as Set(points) does.
        '''
        return Set(points)

    def copy(self):
        '''
        Returns a copy of the Set, as a plain Set.  A subclass that holds
        more than the points should override this.
        '''
        return Set(self.points.copy())

    def __repr__(self):
        return 'Set(%s)' % self.points

    def __len__(self):
        return len(self.points) // 2

    def __getitem__(self, key):
        return (self.points[2 * key], self.points[2 * key + 1])

    def __iter__(self):
        it = iter(self.points)
        return zip(it, it)

    def __contains__(self, v):
        if not self.points:
            return False
        if v == math.inf:
            return self.points[-1] == math.inf
        return bisect.bisect_right(self.points, v) % 2 == 1

    def __eq__(self, B):
        return isinstance(B, Set) and self.points == B.points

    def __or__(self, B):
        if not isinstance(B, Set):
            return NotImplemented

        a, b = self.points, B.points
        n, m = len(a), len(b)
        if n <= UNION_MERGE_RATIO * m and m <= UNION_MERGE_RATIO * n:
            return Set.from_intervals(a + b)

        r = Set()
        r.points = union_merge(a, b)
        return r

    def __and__(self, B):
        if not isinstance(B, Set):
            return NotImplemented

        s = Set()
        a, b = self.points, B.points
        if len(a) > INTERSECT_CLIP_RATIO * len(b):
            s.points = intersect_clip(a, b)
            return s
        if len(b) > INTERSECT_CLIP_RATIO * len(a):
            s.points = intersect_clip(b, a)
            return s

        # Walk both lists, keeping the overlap of the current two intervals
        # and moving past whichever ends first.
        out = []
        i = j = 0
        na, nb = len(a), len(b)
        while i < na and j < nb:
            s0, e0 = a[i], a[i + 1]
            s1, e1 = b[j], b[j + 1]
            start  = s0 if s0 > s1 else s1
            if e0 <= e1:
                if start < e0:
                    out += (start, e0)
                i += 2
                if e0 == e1:
                    j += 2
            else:
                if start < e1:
                    out += (start, e1)
                j += 2

        s.points = out
        return s

    def __invert__(self):
        p = self.points
        if not p:
            return Set([-math.inf, math.inf])

        # The complement has the same points, with -inf and inf added at the
        # ends, or removed where they are already there.
        s = Set()
        s.points = out = p[1:] if p[0] == -math.inf else [-math.inf] + p
        if out[-1] == math.inf:
            out.pop()
        else:
            out.append(math.inf)
        return s

    def __sub__(self, B):
        if not isinstance(B, Set):
            return NotImplemented

        # When B is the large one, clip against ~B without building it.
        if len(B.points) > INTERSECT_CLIP_RATIO * len(self.points):
            s = Set()
            s.points = intersect_clip(B.points, self.points, invert=True)
            return s

        return self & ~B

    def covers(self, p0, p1):
        '''
        Returns True if every point of the interval [p0, p1) is in the Set,
        which an empty interval always is.  Takes O(log N) time.
        '''
        if not p0 < p1:
            if p0 == p1:
                return True
            raise invalid_interval_error(p0, p1)

        # p0 must be inside an interval (an odd index), which must reach p1.
        P = self.points
        i = bisect.bisect_right(P, p0)
        return i % 2 == 1 and P[i] >= p1

    def insert(self, p0, p1):
        if not p0 < p1:
            if p0 == p1:
                return
            raise invalid_interval_error(p0, p1)

        i0 = bisect.bisect_left(self.points, p0)
        i1 = bisect.bisect_right(self.points, p1)
        self.points[i0:i1] = (p0, p1)[i0 % 2:2 - (i1 % 2)]
