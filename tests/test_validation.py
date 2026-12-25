from apps.api.main import validate_aps

def sample():
    return {"schema_version":"1.0","project_id":"test","output":{"width":1080,"height":1920,"fps":30},"scenes":[{"id":"s1","duration":2,"renderer":"html","camera":{"shot":"close_up","movement":"static"},"elements":[]}]}

def test_valid_aps():
    assert validate_aps(sample())["valid"]

def test_missing_camera_movement_is_invalid():
    data=sample()
    data["scenes"][0]["camera"].pop("movement")
    assert not validate_aps(data)["valid"]
