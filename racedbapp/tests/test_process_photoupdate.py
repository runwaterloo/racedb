from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from racedbapp import process_photoupdate


@pytest.mark.django_db
def test_get_event_photos_searches_main_event_tag(
    create_event, create_race, create_distance, monkeypatch
):
    race = create_race()
    race.slug = "sport"
    race.save()
    distance = create_distance()
    distance.slug = "10-km"
    distance.save()
    event = create_event(date="2026-01-01", race=race, distance=distance)
    search = Mock(return_value={"photos": {"pages": 1, "photo": []}})
    monkeypatch.setattr(
        process_photoupdate,
        "flickr",
        SimpleNamespace(photos=SimpleNamespace(search=search)),
    )

    assert process_photoupdate.get_event_photos(event) == []

    search.assert_called_once()
    assert search.call_args.kwargs["tags"] == "2026sport10-km"
    assert search.call_args.kwargs["tag_mode"] == "all"


@pytest.mark.django_db
def test_get_event_photos_searches_sequel_event_tag(
    create_event, create_race, create_distance, create_sequel, monkeypatch
):
    race = create_race()
    race.slug = "sport"
    race.save()
    distance = create_distance()
    distance.slug = "10-km"
    distance.save()
    sequel = create_sequel(slug="stage-4-doubleheader")
    event = create_event(
        date="2026-01-01", race=race, distance=distance, sequel=sequel
    )
    search = Mock(return_value={"photos": {"pages": 1, "photo": []}})
    monkeypatch.setattr(
        process_photoupdate,
        "flickr",
        SimpleNamespace(photos=SimpleNamespace(search=search)),
    )

    assert process_photoupdate.get_event_photos(event) == []

    search.assert_called_once()
    assert search.call_args.kwargs["tags"] == "2026sport10-kmstage-4-doubleheader"
    assert search.call_args.kwargs["tag_mode"] == "all"


@pytest.mark.django_db
def test_get_event_photos_uses_photoset_when_set(
    create_event, create_race, create_distance, monkeypatch
):
    race = create_race()
    distance = create_distance()
    event = create_event(date="2026-01-01", race=race, distance=distance)
    event.flickrsetid = 721577123456789
    event.save()
    get_photos = Mock(
        return_value={"photoset": {"pages": 1, "photo": [{"id": "1", "tags": "123"}]}}
    )
    search = Mock()
    monkeypatch.setattr(
        process_photoupdate,
        "flickr",
        SimpleNamespace(
            photosets=SimpleNamespace(getPhotos=get_photos),
            photos=SimpleNamespace(search=search),
        ),
    )

    photos = process_photoupdate.get_event_photos(event)

    assert photos == [{"id": "1", "tags": "123"}]
    search.assert_not_called()
    assert get_photos.call_args.kwargs["photoset_id"] == 721577123456789
    assert get_photos.call_args.kwargs["extras"] == "tags"


@pytest.mark.django_db
def test_get_event_photos_falls_back_to_search_without_photoset(
    create_event, create_race, create_distance, monkeypatch
):
    race = create_race()
    distance = create_distance()
    event = create_event(date="2026-01-01", race=race, distance=distance)
    assert event.flickrsetid is None
    get_photos = Mock()
    search = Mock(return_value={"photos": {"pages": 1, "photo": []}})
    monkeypatch.setattr(
        process_photoupdate,
        "flickr",
        SimpleNamespace(
            photosets=SimpleNamespace(getPhotos=get_photos),
            photos=SimpleNamespace(search=search),
        ),
    )

    assert process_photoupdate.get_event_photos(event) == []

    get_photos.assert_not_called()
    search.assert_called_once()


@pytest.mark.django_db
def test_get_event_photos_falls_back_to_search_on_photoset_error(
    create_event, create_race, create_distance, monkeypatch
):
    race = create_race()
    distance = create_distance()
    event = create_event(date="2026-01-01", race=race, distance=distance)
    event.flickrsetid = 721577123456789
    event.save()
    get_photos = Mock(side_effect=RuntimeError("flickr down"))
    search = Mock(return_value={"photos": {"pages": 1, "photo": []}})
    monkeypatch.setattr(
        process_photoupdate,
        "flickr",
        SimpleNamespace(
            photosets=SimpleNamespace(getPhotos=get_photos),
            photos=SimpleNamespace(search=search),
        ),
    )

    assert process_photoupdate.get_event_photos(event) == []

    search.assert_called_once()
