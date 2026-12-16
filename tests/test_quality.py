"""Testes unitários do Data Quality Gate (completude, domínio, consistência e geografia)."""

from datetime import datetime

from weather_analytics.quality import DataQualityValidator


def _valid_record():
    return {
        "city_name": "Vitória",
        "country": "BR",
        "region": "Sudeste",
        "state": "ES",
        "latitude": -20.3155,
        "longitude": -40.3128,
        "temperature": 27.4,
        "feels_like": 28.9,
        "temp_min": 25.0,
        "temp_max": 29.0,
        "pressure": 1013.0,
        "humidity": 72,
        "wind_speed": 4.2,
        "weather_main": "Clouds",
        "weather_description": "nuvens dispersas",
        "api_timestamp": datetime(2026, 5, 10, 14, 0, 0),
    }


def test_valid_record_scores_100():
    validator = DataQualityValidator()
    res = validator.validate_record(_valid_record())
    assert res.is_valid is True
    assert res.quality_score == 100.0
    assert res.failed_rules == []


def test_missing_required_fields_fails_completeness():
    validator = DataQualityValidator()
    rec = _valid_record()
    rec["temperature"] = None
    rec["pressure"] = None
    res = validator.validate_record(rec)
    assert res.is_valid is False
    assert any(r.startswith("completeness:missing_required") for r in res.failed_rules)
    assert res.quality_score < 100.0


def test_out_of_range_temperature_and_humidity_fail_validity():
    validator = DataQualityValidator()
    rec = _valid_record()
    rec["temperature"] = 99.0
    rec["humidity"] = 140
    res = validator.validate_record(rec)
    assert res.is_valid is False
    assert any("temperature_out_of_range" in r for r in res.failed_rules)
    assert any("humidity_out_of_range" in r for r in res.failed_rules)


def test_temp_min_greater_than_temp_max_fails_consistency():
    validator = DataQualityValidator()
    rec = _valid_record()
    rec["temp_min"] = 32.0
    rec["temp_max"] = 24.0
    res = validator.validate_record(rec)
    assert res.is_valid is False
    assert any("temp_min_gt_temp_max" in r for r in res.failed_rules)


def test_invalid_region_and_coordinates_outside_brazil_fail():
    validator = DataQualityValidator()
    rec = _valid_record()
    rec["region"] = "Unknown"
    rec["latitude"] = 51.5074
    rec["longitude"] = -0.1278
    res = validator.validate_record(rec)
    assert res.is_valid is False
    assert any("invalid_region" in r for r in res.failed_rules)
    assert any("coordinates_outside_brazil" in r for r in res.failed_rules)
