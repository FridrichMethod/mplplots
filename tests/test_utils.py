"""Tests for mplplots.utils."""

from __future__ import annotations

import copy
import io
import pickle
import uuid
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any

import matplotlib
import matplotlib.font_manager as fm
import matplotlib.pyplot as plt
import numpy as np
import numpy.typing as npt
import pytest
from fontTools.ttLib import TTFont
from matplotlib import ticker
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
from matplotlib.text import Text

import mplplots
from mplplots.utils import (
    LegendCorner,
    _clear_font_caches,
    add_axes_inches,
    add_custom_fonts,
    auto_ticks,
    legend_inches,
    suptitle_inches,
)

if TYPE_CHECKING:
    from matplotlib.artist import Artist
    from matplotlib.figure import Figure
    from matplotlib.typing import RcKeyType  # Matplotlib 3.10+

STYLE_PATH = str(mplplots.STYLE_PATH)
MPL_TTF_DIR = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
MATH_FONT_KEYS: tuple[RcKeyType, ...] = (
    "mathtext.rm",
    "mathtext.it",
    "mathtext.bf",
    "mathtext.bfit",
    "mathtext.sf",
)

type FontFactory = Callable[[str, str, str], Path]


def _ends_on_ticks(ticks: npt.ArrayLike, limits: tuple[float, float]) -> bool:
    """Whether both ends of an axis (in either order) sit on its outermost visible ticks."""
    low, high = sorted(limits)
    tol = 1e-9 * (high - low)
    ticks = np.asarray(ticks)
    visible = ticks[(ticks >= low - tol) & (ticks <= high + tol)]
    return bool(abs(visible[0] - low) <= tol and abs(visible[-1] - high) <= tol)


def _is_round_step(step: float) -> bool:
    """Whether a tick spacing is 1, 2, 2.5 or 5 times a power of 10."""
    mantissa = step / 10 ** np.floor(np.log10(step))
    return any(np.isclose(mantissa, m) for m in (1, 2, 2.5, 5, 10))


@pytest.mark.filterwarnings("error::UserWarning")
class TestAutoTicks:
    def test_sets_ticks_on_simple_plot(self) -> None:
        _, ax = plt.subplots()
        ax.plot([1, 2, 3], [1, 4, 9])
        auto_ticks(ax)
        assert len(ax.get_xticks()) >= 3
        assert len(ax.get_yticks()) >= 3
        assert isinstance(ax.xaxis.get_major_locator(), ticker.MaxNLocator)
        assert isinstance(ax.xaxis.get_minor_locator(), ticker.AutoMinorLocator)

    def test_respects_explicit_limits(self) -> None:
        _, ax = plt.subplots()
        ax.plot([1, 2, 3], [1, 4, 9])
        auto_ticks(ax, left=0.5, right=3.5, bottom=0, top=10)
        assert ax.get_xlim() == (0.5, 3.5)
        assert ax.get_ylim() == (0, 10)

    def test_one_explicit_limit_other_end_on_tick(self) -> None:
        _, ax = plt.subplots()
        ax.bar([1, 2, 3], [23, 45, 12])
        auto_ticks(ax, bottom=0)
        assert ax.get_ylim()[0] == 0
        assert _ends_on_ticks(ax.get_yticks(), ax.get_ylim())

    @pytest.mark.parametrize(
        ("data", "limits", "visible_major", "divisions"),
        [
            # Six or more major ticks: halves.
            ((0, 10), {"left": 0, "right": 10}, [0, 2, 4, 6, 8, 10], 2),
            ((0.4, 5.6), {}, [0, 1, 2, 3, 4, 5, 6], 2),
            # 0.7 / 0.1 is not exactly 7 in floating point.
            ((0, 0.65), {"left": 0, "right": 0.7}, [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7], 2),
            # Five: quarters, or fifths when spaced 2.5 or 5 (every 1, not 1.25).
            ((0, 4), {"left": 0, "right": 4}, [0, 1, 2, 3, 4], 4),
            ((0, 20), {"left": 0, "right": 20}, [0, 5, 10, 15, 20], 5),
            # 12.4 is on no round spacing, so it stays between ticks.
            ((0, 12.4), {"left": 0, "right": 12.4}, [0, 2.5, 5, 7.5, 10], 5),
            # Four or fewer: fifths, or quarters when spaced 2 (every 0.5, not 0.4).
            ((22.92, 23.15), {}, [22.9, 23.0, 23.1, 23.2], 5),
            ((9.92, 10.04), {}, [9.9, 9.95, 10.0, 10.05], 5),
            ((-0.68, -0.26), {}, [-0.8, -0.6, -0.4, -0.2], 4),
        ],
    )
    def test_minor_divisions(
        self,
        data: tuple[float, float],
        limits: dict[str, float],
        visible_major: list[float],
        divisions: int,
    ) -> None:
        with plt.style.context("default"):
            _, ax = plt.subplots()
            ax.plot(data, [0, 1])
            auto_ticks(ax, **limits)
        low, high = ax.get_xlim()
        visible = [tick for tick in ax.get_xticks() if low - 1e-9 <= tick <= high + 1e-9]
        assert visible == pytest.approx(visible_major)
        minor = ax.xaxis.get_minor_locator()
        assert isinstance(minor, ticker.AutoMinorLocator)
        assert minor.ndivs == divisions

    @pytest.mark.parametrize("style", ["default", STYLE_PATH])
    def test_unset_limits_end_on_ticks(self, style: str) -> None:
        # Snapping a limit out to a tick can make the locator choose a larger step, so the
        # snap has to be repeated until the ends sit on ticks.
        rng = np.random.default_rng(0)
        with plt.style.context(style):
            for _ in range(200):
                low = rng.uniform(-100, 100)
                high = low + 10 ** rng.uniform(-2, 3)
                fig, ax = plt.subplots()
                ax.plot([low, high], [low, high])
                auto_ticks(ax)
                for ticks, limits in (
                    (ax.get_xticks(), ax.get_xlim()),
                    (ax.get_yticks(), ax.get_ylim()),
                ):
                    assert _ends_on_ticks(ticks, limits), (low, high, limits, ticks)
                    assert _is_round_step(ticks[1] - ticks[0]), ticks
                plt.close(fig)

    @pytest.mark.parametrize("data", [(-40.367, 10.776), (69.954, 70.886), (-4.063, -4.009)])
    def test_snap_settles_when_step_grows(self, data: tuple[float, float]) -> None:
        # Data ranges where a single snap left the axis ending between ticks.
        with plt.style.context("default"):
            _, ax = plt.subplots()
            ax.plot(data, data)
            auto_ticks(ax)
        assert _ends_on_ticks(ax.get_yticks(), ax.get_ylim())

    def test_repeated_call_changes_nothing(self) -> None:
        _, ax = plt.subplots()
        ax.plot([0.3, 47.1], [-2.2, 9.7])
        auto_ticks(ax, bottom=-3)
        first = (ax.get_xlim(), ax.get_ylim(), list(ax.get_xticks()), list(ax.get_yticks()))
        auto_ticks(ax, bottom=-3)
        second = (ax.get_xlim(), ax.get_ylim(), list(ax.get_xticks()), list(ax.get_yticks()))
        assert first == second

    def test_categorical_axis_keeps_one_tick_per_category(self) -> None:
        mplplots.use()  # The Personal style shows minor ticks.
        fig, ax = plt.subplots()
        ax.bar(["A", "B", "C"], [23, 45, 12])
        xlim = ax.get_xlim()
        auto_ticks(ax, bottom=0)
        fig.canvas.draw()
        assert list(ax.get_xticks()) == [0, 1, 2]
        assert [label.get_text() for label in ax.get_xticklabels()] == ["A", "B", "C"]
        assert ax.get_xlim() == xlim
        assert isinstance(ax.xaxis.get_minor_locator(), ticker.NullLocator)
        # The numeric y-axis is still handled.
        assert ax.get_ylim()[0] == 0
        assert _ends_on_ticks(ax.get_yticks(), ax.get_ylim())

    def test_categorical_y_axis(self) -> None:
        fig, ax = plt.subplots()
        ax.barh(["low", "high"], [3.2, 5.1])
        auto_ticks(ax, left=0)
        fig.canvas.draw()
        assert [label.get_text() for label in ax.get_yticklabels()] == ["low", "high"]
        assert ax.get_xlim()[0] == 0
        assert _ends_on_ticks(ax.get_xticks(), ax.get_xlim())

    def test_categorical_axis_takes_explicit_limits(self) -> None:
        _, ax = plt.subplots()
        ax.bar(["A", "B", "C"], [23, 45, 12])
        auto_ticks(ax, left=-1, right=3)
        assert ax.get_xlim() == (-1, 3)
        assert list(ax.get_xticks()) == [0, 1, 2]

    def test_box_plot_keeps_its_labels_at_the_boxes(self) -> None:
        # boxplot labels its ticks in order, so other ticks would put the labels at other boxes.
        fig, ax = plt.subplots()
        ax.boxplot([[1, 2, 3], [4, 5, 6], [7, 8, 9]])
        xlim = ax.get_xlim()
        auto_ticks(ax, bottom=0)
        fig.canvas.draw()
        assert list(ax.get_xticks()) == [1, 2, 3]
        assert [label.get_text() for label in ax.get_xticklabels()] == ["1", "2", "3"]
        assert ax.get_xlim() == xlim
        # The numeric y-axis is still handled.
        assert _ends_on_ticks(ax.get_yticks(), ax.get_ylim())

    def test_written_tick_labels_stay(self) -> None:
        mplplots.use()  # The Personal style shows minor ticks.
        fig, ax = plt.subplots()
        ax.barh(range(8), range(1, 9))
        ax.set_yticks(range(8), list("ABCDEFGH"))
        ylim = ax.get_ylim()
        auto_ticks(ax, left=0)
        fig.canvas.draw()
        assert list(ax.get_yticks()) == list(range(8))
        assert [label.get_text() for label in ax.get_yticklabels()] == list("ABCDEFGH")
        assert ax.get_ylim() == ylim
        assert isinstance(ax.yaxis.get_minor_locator(), ticker.NullLocator)

    def test_log_axis_with_written_labels_keeps_its_minor_ticks(self) -> None:
        _, ax = plt.subplots()
        ax.plot([2, 10, 100, 700], [1, 2, 3, 4])
        ax.set_xscale("log")
        ax.set_xticks([1, 10, 100, 1000], ["1", "10", "100", "1000"])
        minor = ax.xaxis.get_minor_locator()
        auto_ticks(ax)
        assert ax.xaxis.get_minor_locator() is minor
        assert ax.get_xlim() == pytest.approx((1, 1000))

    def test_twin_with_numbers_keeps_the_categories(self) -> None:
        # The twin shares the ticks and limits of the x-axis but was drawn at numbers.
        fig, ax = plt.subplots()
        ax.bar(list("ABCDEFGH"), range(1, 9))
        twin = ax.twinx()
        twin.plot(range(8), range(8))
        xlim = ax.get_xlim()
        auto_ticks(ax, bottom=0)
        auto_ticks(twin, bottom=0)
        fig.canvas.draw()
        assert list(ax.get_xticks()) == list(range(8))
        assert [label.get_text() for label in ax.get_xticklabels()] == list("ABCDEFGH")
        assert ax.get_xlim() == xlim
        assert isinstance(ax.xaxis.get_minor_locator(), ticker.NullLocator)

    @pytest.mark.parametrize("which", ["x", "y"])
    def test_inverted_axis_stays_inverted(self, which: str) -> None:
        _, ax = plt.subplots()
        ax.plot([0.3, 9.7], [0.3, 9.7])
        axis = ax.xaxis if which == "x" else ax.yaxis
        axis.set_inverted(True)
        auto_ticks(ax)
        assert axis.get_inverted()
        start, end = axis.get_view_interval()
        assert start > end
        assert _ends_on_ticks(axis.get_majorticklocs(), (start, end))

    def test_inverted_axis_takes_explicit_limit(self) -> None:
        _, ax = plt.subplots()
        ax.plot([0, 1], [1.2, 9.7])
        ax.invert_yaxis()
        # As in ax.set_ylim(top=1): the top edge of the inverted axis shows 1, which the default
        # spacing of 2 would leave between ticks.
        auto_ticks(ax, top=1)
        bottom, top = ax.get_ylim()
        assert top == 1
        assert bottom > top
        assert _ends_on_ticks(ax.get_yticks(), (bottom, top))

    @pytest.mark.parametrize("inverted", [False, True])
    def test_log_axis_keeps_its_ticks_and_ends_on_decades(self, inverted: bool) -> None:
        _, ax = plt.subplots()
        ax.plot([2, 10, 100, 700], [1, 2, 3, 4])
        ax.set_xscale("log")
        ax.xaxis.set_inverted(inverted)
        major, minor = ax.xaxis.get_major_locator(), ax.xaxis.get_minor_locator()
        auto_ticks(ax)
        expected = (1, 1000)
        assert ax.get_xlim() == pytest.approx(expected[::-1] if inverted else expected)
        assert ax.xaxis.get_major_locator() is major
        assert ax.xaxis.get_minor_locator() is minor
        # The linear y-axis is still handled.
        assert isinstance(ax.yaxis.get_major_locator(), ticker.MaxNLocator)

    def test_log_axis_fixed_limit_off_decade_stays(self) -> None:
        _, ax = plt.subplots()
        ax.plot([2, 10, 100, 700], [1, 2, 3, 4])
        ax.set_xscale("log")
        auto_ticks(ax, left=2)
        assert ax.get_xlim() == pytest.approx((2, 1000))

    @pytest.mark.parametrize("inverted", [False, True])
    @pytest.mark.parametrize(
        ("size", "base", "fixed"),
        [
            ((2, 1.5), 10, None),
            ((1.5, 1), 10, None),
            ((1.5, 1), 10, "low"),
            ((1.5, 1), 10, "high"),
            ((2, 1.5), 2, None),
        ],
    )
    def test_wide_log_axis_stays_near_the_data(
        self, size: tuple[float, float], base: int, fixed: str | None, inverted: bool
    ) -> None:
        # LogLocator can choose another spacing for every wider view, so an end that has moved
        # to a tick can be off the ticks again. The ends must not follow them without bound.
        mplplots.use()
        ax = add_axes_inches(plt.figure(figsize=(3, 2.5)), 0.5, 0.5, *size)
        ax.set_yscale("log", base=base)
        for decades in range(5, 15):
            for first in range(-12, 3):
                low, high = 1.5 * float(base) ** first, 0.75 * float(base) ** (first + decades)
                ax.set_ylim((high, low) if inverted else (low, high))
                limits = {}
                if fixed is not None:
                    edge = "bottom" if (fixed == "low") != inverted else "top"
                    limits = {edge: low if fixed == "low" else high}
                auto_ticks(ax, **limits)
                view = ax.get_ylim()
                assert (view[0] > view[1]) == inverted
                new_low, new_high = sorted(view)
                assert new_low == low if fixed == "low" else new_low <= low
                assert new_high == high if fixed == "high" else new_high >= high
                ends = np.log([new_low, new_high]) / np.log(base)
                ticks = np.log(ax.get_yticks()) / np.log(base)
                on_ticks = [bool(np.min(np.abs(ticks - end)) < 1e-6) for end in ends]
                assert on_ticks == [fixed != "low", fixed != "high"], (low, high, view)
                assert ends[1] - ends[0] <= decades + 5, (low, high, view)
                if fixed is None:  # The added decades are split between the two ends.
                    below, above = first - ends[0], ends[1] - (first + decades)
                    assert abs(below - above) < 3.5, (low, high, view)
                auto_ticks(ax, **limits)
                assert ax.get_ylim() == view

    def test_log_axis_ends_on_ticks_between_decades(self) -> None:
        _, ax = plt.subplots()
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(ticker.LogLocator(subs=(1, 2, 5)))
        ax.set_ylim(3.2, 18)
        auto_ticks(ax)
        assert ax.get_ylim() == pytest.approx((2, 20))
        # Limits that are ticks but not decades stay.
        auto_ticks(ax)
        assert ax.get_ylim() == pytest.approx((2, 20))

    def test_log_axis_with_evenly_spaced_ticks_is_not_probed_far_beyond_the_data(self) -> None:
        class Locator(ticker.MultipleLocator):
            def tick_values(self, vmin: float, vmax: float) -> Any:
                assert vmax < 1e5  # It would fill the memory with ticks some decades further.
                return super().tick_values(vmin, vmax)

        _, ax = plt.subplots(figsize=(2, 1.5))
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(Locator(20))
        ax.set_ylim(10, 100)  # The tick below 10 is 0, which a log axis cannot reach.
        with pytest.warns(UserWarning, match="non-positive"):
            auto_ticks(ax)
        assert ax.get_ylim() == (10, 100)

    def test_log_axis_takes_explicit_limits(self) -> None:
        _, ax = plt.subplots()
        ax.plot([1, 10, 100, 1000], [1, 2, 3, 4])
        ax.set_xscale("log")
        auto_ticks(ax, left=1, right=1e4)
        assert ax.get_xlim() == (1, 1e4)
        assert isinstance(ax.xaxis.get_major_locator(), ticker.LogLocator)

    @pytest.mark.parametrize(
        "dates",
        [
            ["2024-01-03", "2024-02-15", "2024-03-01"],
            ["2024-01-03", "2024-01-10", "2024-01-20"],
            ["2020-05-01", "2022-02-15", "2024-02-01"],
        ],
    )
    def test_date_axis_keeps_its_ticks_and_ends_on_them(self, dates: list[str]) -> None:
        _, ax = plt.subplots()
        values = np.array(dates, dtype="datetime64[D]")
        ax.plot(values, [1, 3, 2])
        data_low, data_high = ax.xaxis.get_data_interval()
        major, minor = ax.xaxis.get_major_locator(), ax.xaxis.get_minor_locator()
        auto_ticks(ax)
        low, high = ax.get_xlim()
        assert _ends_on_ticks(ax.get_xticks(), (low, high))
        assert low <= data_low
        assert high >= data_high
        assert ax.xaxis.get_major_locator() is major
        assert ax.xaxis.get_minor_locator() is minor

    @pytest.mark.parametrize("panel", [0, 1])
    def test_shared_date_axis_ends_on_ticks_from_any_panel(self, panel: int) -> None:
        # The panels share one locator, which reads the view of only one of them.
        _, axes = plt.subplots(2, 1, sharex=True)
        days = np.arange("2024-01-03", "2024-03-05", dtype="datetime64[D]")
        for ax in axes:
            ax.plot(days, np.arange(days.size))
        auto_ticks(axes[panel])
        low, high = axes[0].get_xlim()
        data_low, data_high = axes[0].xaxis.get_data_interval()
        assert _ends_on_ticks(axes[0].get_xticks(), (low, high))
        assert low <= data_low
        assert high >= data_high

    def test_twin_without_dates_keeps_the_date_ticks(self) -> None:
        _, ax = plt.subplots()
        days = np.arange("2024-01-03", "2024-03-05", dtype="datetime64[D]")
        ax.plot(days, np.arange(days.size))
        twin = ax.twinx()
        twin.axhline(1)
        major, minor = ax.xaxis.get_major_locator(), ax.xaxis.get_minor_locator()
        auto_ticks(twin)
        assert ax.xaxis.get_major_locator() is major
        assert ax.xaxis.get_minor_locator() is minor
        assert _ends_on_ticks(ax.get_xticks(), ax.get_xlim())

    @pytest.mark.parametrize("limits", [{}, {"bottom": 0}])
    def test_polar_plot_keeps_the_full_circle(self, limits: dict[str, float]) -> None:
        _, ax = plt.subplots(subplot_kw={"projection": "polar"})
        theta = np.linspace(0, 2 * np.pi, 361)
        ax.plot(theta, 1 + np.cos(theta))
        angles = ax.get_xticks()
        auto_ticks(ax, **limits)
        assert ax.get_xlim() == pytest.approx((0, 2 * np.pi))
        assert list(ax.get_xticks()) == list(angles)
        # The radius is still handled, though Matplotlib leaves out its tick at the center.
        assert ax.get_ylim() == (0, 2.5)
        assert np.any(np.isclose(ax.get_yticks(), 2.5))

    def test_polar_log_radius_ends_on_ticks(self) -> None:
        _, ax = plt.subplots(subplot_kw={"projection": "polar"})
        theta = np.linspace(0, 2 * np.pi, 361)
        ax.plot(theta, 10 ** (3 + 2.5 * np.cos(theta)))
        ax.set_yscale("log")
        auto_ticks(ax)
        assert ax.get_ylim() == pytest.approx((1, 1e6))

    def test_fixed_limit_gets_a_spacing_that_puts_it_on_a_tick(self) -> None:
        # The default spacing for 0 to 7 is 2, which would leave 7 between ticks.
        _, ax = plt.subplots()
        ax.plot([0.2, 6.6], [0, 1])
        auto_ticks(ax, left=0, right=7)
        assert ax.get_xlim() == (0, 7)
        visible = [tick for tick in ax.get_xticks() if 0 <= tick <= 7]
        assert visible == pytest.approx(list(range(8)))

    def test_one_fixed_limit_other_snaps_to_the_new_spacing(self) -> None:
        _, ax = plt.subplots()
        ax.plot([0, 1], [3.1, 33.4])
        auto_ticks(ax, top=35)
        bottom, top = ax.get_ylim()
        assert top == 35
        assert _ends_on_ticks(ax.get_yticks(), (bottom, top))
        assert ax.get_yticks()[1] - ax.get_yticks()[0] == pytest.approx(5)

    @pytest.mark.parametrize("style", ["default", STYLE_PATH])
    def test_unset_end_snaps_to_the_smallest_spacing_on_a_tie(self, style: str) -> None:
        # Once the right end reaches 8, spacings 2 (0 to 8) and 2.5 (0 to 10) both give four
        # intervals. The smaller spacing wins, so the axis is not widened to 10.
        with plt.style.context(style):
            _, ax = plt.subplots()
            x = np.linspace(0, 2 * np.pi, 100)
            ax.plot(x, np.sin(x))
            auto_ticks(ax, left=0)
        assert ax.get_xlim() == (0, 8)
        visible = [tick for tick in ax.get_xticks() if 0 <= tick <= 8]
        assert visible == pytest.approx([0, 2, 4, 6, 8])

    def test_fixed_limit_without_round_spacing_stays_between_ticks(self) -> None:
        _, ax = plt.subplots()
        x = np.linspace(0, 10, 50)
        ax.plot(x, np.sin(x))
        auto_ticks(ax, bottom=-1.2, top=1.2)
        assert ax.get_ylim() == (-1.2, 1.2)
        visible = [tick for tick in ax.get_yticks() if -1.2 <= tick <= 1.2]
        assert visible == pytest.approx([-1, -0.5, 0, 0.5, 1])

    def test_fixed_whole_number_limit_always_on_a_tick(self) -> None:
        # Spacing 1 puts any whole number on a tick, so with at most 10 units of range
        # a whole-number limit must end up on one.
        rng = np.random.default_rng(1)
        for _ in range(200):
            low = rng.uniform(-50, 50)
            high = low + rng.uniform(0.5, 8)
            fixed = float(np.floor(low))
            fig, ax = plt.subplots()
            ax.plot([0, 1], [low, high])
            auto_ticks(ax, bottom=fixed)
            limits = ax.get_ylim()
            assert limits[0] == fixed
            assert _ends_on_ticks(ax.get_yticks(), limits), (low, high, limits)
            plt.close(fig)


def _inches(fig: Figure, artist: Artist) -> tuple[float, float, float, float]:
    """Return an artist's drawn (x0, y0, x1, y1) in inches from the figure's lower-left corner."""
    fig.canvas.draw()
    x0, y0, x1, y1 = np.asarray(artist.get_window_extent().extents) / fig.dpi
    return float(x0), float(y0), float(x1), float(y1)


# One pixel at the default 100 dpi; text extents are rounded to whole pixels.
PIXEL = 0.01


class TestInchLayout:
    @pytest.mark.parametrize("style", ["default", STYLE_PATH])
    def test_add_axes_inches_sets_position_and_axis_lengths(self, style: str) -> None:
        with plt.style.context(style):
            fig = plt.figure(figsize=(3, 2.25))
            ax = add_axes_inches(fig, 0.5, 0.4, 2.25, 1.5)
            assert _inches(fig, ax) == pytest.approx((0.5, 0.4, 2.75, 1.9))

    def test_axis_lengths_stay_when_the_figure_is_resized(self) -> None:
        fig = plt.figure(figsize=(3, 2.25))
        ax = add_axes_inches(fig, 0.5, 0.4, 2.25, 1.5)
        fig.set_size_inches(5, 4)
        assert _inches(fig, ax) == pytest.approx((0.5, 0.4, 2.75, 1.9))

    @pytest.mark.parametrize("pickled", [False, True])
    def test_axis_lengths_stay_when_a_copy_of_the_figure_is_resized(self, pickled: bool) -> None:
        fig = plt.figure(figsize=(3, 2.25))
        add_axes_inches(fig, 0.5, 0.4, 2.25, 1.5)
        clone = pickle.loads(pickle.dumps(fig)) if pickled else copy.deepcopy(fig)
        clone.set_size_inches(5, 4)
        assert _inches(clone, clone.axes[0]) == pytest.approx((0.5, 0.4, 2.75, 1.9))

    def test_saved_file_keeps_axis_lengths(self) -> None:
        with plt.style.context(STYLE_PATH):
            fig = plt.figure(figsize=(2, 1.5))
            ax = add_axes_inches(fig, 0.5, 0.25, 1.25, 1)
            ax.set_axis_off()
            # Fill exactly the axes box, so its pixels show where the axes ended up.
            ax.add_patch(Rectangle((0, 0), 1, 1, transform=ax.transAxes, color="black", lw=0))
            buffer = io.BytesIO()
            fig.savefig(buffer, format="png", dpi=100)
        buffer.seek(0)
        image = plt.imread(buffer)
        assert image.shape[:2] == (150, 200)
        black = np.argwhere((image[..., 3] > 0.5) & (image[..., :3].sum(axis=-1) < 0.5))
        (top, left), (bottom, right) = black.min(axis=0), black.max(axis=0)
        # Rows count from the top of the 150 px image; the axes span 50-175 px x 25-125 px.
        assert (left, right + 1, 150 - (bottom + 1), 150 - top) == (50, 175, 25, 125)

    @pytest.mark.parametrize(("width", "height"), [(0, 1), (1, -0.5)])
    def test_add_axes_inches_rejects_empty_axes(self, width: float, height: float) -> None:
        fig = plt.figure(figsize=(3, 2))
        with pytest.raises(ValueError, match="positive"):
            add_axes_inches(fig, 0.5, 0.5, width, height)

    @pytest.mark.parametrize(
        ("loc", "corner"),
        [("upper left", (0, 3)), ("lower right", (2, 1)), ("upper right", (2, 3))],
    )
    def test_legend_inches_puts_its_corner_on_the_point(
        self, loc: LegendCorner, corner: tuple[int, int]
    ) -> None:
        fig = plt.figure(figsize=(4, 2.25))
        ax = add_axes_inches(fig, 0.5, 0.4, 2.5, 1.5)
        ax.plot([0, 1], [0, 1], label="data")
        legend = legend_inches(ax, 3.1, 1.9, loc=loc)
        for size in ((4, 2.25), (6, 3)):
            fig.set_size_inches(*size)
            extents = _inches(fig, legend)
            assert (extents[corner[0]], extents[corner[1]]) == pytest.approx((3.1, 1.9))

    def test_legend_inches_keeps_its_distance_to_the_axes_in_a_cropped_file(self) -> None:
        fig = plt.figure(figsize=(4.5, 3))
        ax = add_axes_inches(fig, 1, 1, 2, 1.5)
        ax.set_facecolor("blue")
        legend_inches(ax, 3.1, 2.5, handles=[Rectangle((0, 0), 1, 1, color="red")], labels=["data"])
        offsets = []
        for bbox_inches in (None, "tight"):
            buffer = io.BytesIO()
            fig.savefig(buffer, format="png", dpi=100, bbox_inches=bbox_inches)
            buffer.seek(0)
            image = plt.imread(buffer)[..., :3]
            handle, face = (np.argwhere((image == rgb).all(-1)) for rgb in ((1, 0, 0), (0, 0, 1)))
            assert handle.size, bbox_inches
            offsets.append(handle.min(axis=0) - face.min(axis=0))
        assert offsets[1] == pytest.approx(offsets[0], abs=1)

    def test_legend_inches_passes_options_on(self) -> None:
        fig = plt.figure(figsize=(4, 2))
        ax = add_axes_inches(fig, 0.5, 0.4, 2.5, 1.25)
        ax.plot([0, 1], [0, 1], label="a")
        ax.plot([0, 1], [1, 0], label="b")
        legend = legend_inches(ax, 2.75, 1.9, loc="upper right", ncols=2, title="Series")
        assert legend.get_title().get_text() == "Series"
        # Two columns: both entries share one row.
        first, second = (_inches(fig, text) for text in legend.get_texts())
        assert first[1] == pytest.approx(second[1])
        assert first[2] < second[0]

    def test_suptitle_inches_sets_the_top_edge(self) -> None:
        fig = plt.figure(figsize=(4, 2))
        title = suptitle_inches(fig, "Figure title", top=0.1)
        for width, height in ((4, 2), (5, 3)):
            fig.set_size_inches(width, height)
            x0, _, x1, y1 = _inches(fig, title)
            assert y1 == pytest.approx(height - 0.1, abs=PIXEL)
            assert (x0 + x1) / 2 == pytest.approx(width / 2, abs=PIXEL)


@pytest.fixture
def make_font(tmp_path: Path) -> Iterator[FontFactory]:
    """Copy a font bundled with Matplotlib under a new family name.

    The family name is read from the font file, so a renamed copy is a font that
    Matplotlib could not find before it is registered. Registered copies are
    removed from the font manager again after the test.
    """
    created: list[Path] = []

    def factory(source: str, family: str, subfamily: str) -> Path:
        font = TTFont(MPL_TTF_DIR / source)
        names = font["name"]
        # Drop typographic/WWS names so that only the new family name is advertised.
        for name_id in (16, 17, 21, 22):
            names.removeNames(nameID=name_id)
        postscript = f"{family}-{subfamily}".replace(" ", "")
        full = f"{family} {subfamily}"
        for name_id, value in ((1, family), (2, subfamily), (4, full), (6, postscript)):
            names.setName(value, name_id, 3, 1, 0x409)  # Windows, Unicode BMP, en-US
            names.setName(value, name_id, 1, 0, 0)  # Macintosh, Roman, English
        path = tmp_path / f"{postscript}.ttf"
        font.save(path)
        created.append(path.resolve())
        return path

    yield factory

    fm.fontManager.ttflist = [
        entry for entry in fm.fontManager.ttflist if Path(entry.fname).resolve() not in created
    ]
    _clear_font_caches()


def _width(text: Text) -> float:
    return float(text.get_window_extent().width)


class TestAddCustomFonts:
    def test_font_is_found_after_failed_lookup(self, make_font: FontFactory) -> None:
        family = f"Mplplots Probe {uuid.uuid4().hex[:8]}"
        path = make_font("DejaVuSans.ttf", family, "Regular")
        prop = FontProperties(family=family)

        # The failed lookup is cached by Matplotlib.
        with pytest.raises(ValueError, match="Failed to find font"):
            fm.findfont(prop, fallback_to_default=False)

        add_custom_fonts(path)

        found = fm.findfont(prop, fallback_to_default=False)
        assert Path(found).resolve() == path.resolve()

    def test_already_drawn_figure_uses_new_font(self, make_font: FontFactory) -> None:
        # A monospace font has clearly different text extents from DejaVu Sans,
        # the fallback used before the new font is registered.
        family = f"Mplplots Probe {uuid.uuid4().hex[:8]}"
        path = make_font("DejaVuSansMono.ttf", family, "Regular")
        rc: dict[RcKeyType, object] = {
            "font.family": ["sans-serif"],
            "font.sans-serif": [family, "DejaVu Sans"],
            "mathtext.fontset": "custom",
            "mathtext.rm": "sans",
        }
        with plt.rc_context(rc):
            fig, ax = plt.subplots()
            text = ax.text(0, 0, "Wide text")
            math = ax.text(0, 0.5, r"$\mathrm{Wide\ math}$")
            fig.canvas.draw()
            before = (_width(text), _width(math))

            add_custom_fonts(path)

            # Drawing the same figure again reuses its renderer and the caches
            # Matplotlib attached to it.
            fig.canvas.draw()
            after = (_width(text), _width(math))

            fresh_fig, fresh_ax = plt.subplots()
            fresh_text = fresh_ax.text(0, 0, "Wide text")
            fresh_math = fresh_ax.text(0, 0.5, r"$\mathrm{Wide\ math}$")
            fresh_fig.canvas.draw()
            expected = (_width(fresh_text), _width(fresh_math))
            plt.close(fig)
            plt.close(fresh_fig)

        assert expected[0] != pytest.approx(before[0])
        assert expected[1] != pytest.approx(before[1])
        assert after == pytest.approx(expected)

    def test_registered_arial_is_used_by_style(self, make_font: FontFactory) -> None:
        # Stand-in for a real Arial: on machines that already have Arial, either
        # copy may win, and both are named "Arial".
        sources = {
            "Regular": "DejaVuSans.ttf",
            "Bold": "DejaVuSans-Bold.ttf",
            "Italic": "DejaVuSans-Oblique.ttf",
            "Bold Italic": "DejaVuSans-BoldOblique.ttf",
        }
        paths = [make_font(source, "Arial", sub) for sub, source in sources.items()]

        with plt.style.context(STYLE_PATH):
            # Look up (and cache) the style's fonts before Arial is registered.
            fm.findfont(FontProperties(family=["sans-serif"]))
            add_custom_fonts(*paths)

            text_font = fm.findfont(FontProperties(family=["sans-serif"]))
            assert fm.get_font(text_font).family_name == "Arial"
            for key in MATH_FONT_KEYS:
                math_font = fm.findfont(matplotlib.rcParams[key])
                assert fm.get_font(math_font).family_name == "Arial", key
