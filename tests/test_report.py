from sweepsar.mission import plan_survey
from sweepsar.report import summary_dict
from sweepsar.sorties import sorties_for

FIELD = [(13.0, 80.0), (13.0, 80.01), (13.01, 80.01), (13.01, 80.0)]


def test_summary_dict_contains_metrics_in_si_units():
    hole = [(13.004, 80.004), (13.004, 80.005), (13.005, 80.005), (13.005, 80.004)]
    plan = plan_survey(FIELD, 60, 10, holes=[hole], keepout_buffer_m=0)

    summary = summary_dict(plan)

    assert summary == {
        "area_m2": plan.area_m2,
        "line_count": plan.line_count,
        "spacing_m": plan.spacing_m,
        "swath_m": plan.swath_m,
        "distance_m": plan.distance_m,
        "flight_time_s": plan.flight_time_s,
        "fits_battery": None,
        "keepout_zone_count": 1,
        "sorties": [],
    }
    for key in ("area_m2", "spacing_m", "swath_m", "distance_m", "flight_time_s"):
        assert type(summary[key]) is float


def test_summary_dict_includes_battery_verdict_and_sorties():
    plan = plan_survey(FIELD, 60, 10, endurance_min=10)
    sorties = sorties_for(plan)

    summary = summary_dict(plan, sorties)

    assert summary["fits_battery"] is False
    assert summary["sorties"] == [
        {"flight_time_s": so.flight_time_s, "distance_m": so.distance_m}
        for so in sorties
    ]
