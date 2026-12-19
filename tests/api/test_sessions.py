from collections.abc import Callable

import pytest

from cqtf.clients.api.base import ApiError
from cqtf.clients.api.sessions import CQuenceApi, Session
from cqtf.images.registry import ImageInfo
from cqtf.targets.base import Target


@pytest.mark.smoke
@pytest.mark.spec("CQL-123-TC01")
def test_session_starts_with_selected_image(
    target: Target, image: ImageInfo, api: CQuenceApi, start_session: Callable[[str], Session]
) -> None:
    session = start_session(image.version)

    running = api.sessions.wait_until_running(session.id, timeout=300)

    assert running.image == image.version
    assert target.manifest().image_version == image.version


@pytest.mark.smoke
@pytest.mark.spec("CQL-123-TC02")
def test_session_with_unknown_image_is_rejected(
    target: Target, api: CQuenceApi, start_session: Callable[[str], Session]
) -> None:
    unknown_image = "0.0.0"

    with pytest.raises(ApiError) as error:
        start_session(unknown_image)

    assert 400 <= error.value.status_code < 500
    assert all(session.image != unknown_image for session in api.sessions.list_all())
