"""Local storage backend tests."""

import pytest

from app.storage.local import LocalStorage


@pytest.fixture
def storage(tmp_path) -> LocalStorage:
    import app.core.config as cfg

    cfg.settings.storage_local_path = str(tmp_path)
    return LocalStorage()


@pytest.mark.asyncio
async def test_put_get_round_trip(storage: LocalStorage) -> None:
    key = "test/hello.txt"
    data = b"Hello, world!"
    await storage.put(key, data)
    assert await storage.exists(key)
    result = await storage.get(key)
    assert result.read() == data


@pytest.mark.asyncio
async def test_delete_removes_file(storage: LocalStorage) -> None:
    key = "test/to-delete.txt"
    await storage.put(key, b"delete me")
    assert await storage.exists(key)
    await storage.delete(key)
    assert not await storage.exists(key)


@pytest.mark.asyncio
async def test_path_traversal_rejected(storage: LocalStorage) -> None:
    with pytest.raises(ValueError, match="path traversal"):
        await storage.put("../../etc/passwd", b"bad")


@pytest.mark.asyncio
async def test_list_returns_keys(storage: LocalStorage) -> None:
    await storage.put("requests/r1/orders/file.csv", b"data")
    await storage.put("requests/r1/pdfs/doc.pdf", b"data")
    keys = await storage.list("requests/r1/")
    assert len(keys) == 2
    assert any("orders/file.csv" in k for k in keys)
    assert any("pdfs/doc.pdf" in k for k in keys)
