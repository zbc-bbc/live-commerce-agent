"""摄像头画面转发（pub_cam_frame → cam_frame / pub_cam_stop → cam_stop）的 WebSocket 单元测试。

不启动真实服务与数据层：直接实例化 LiveCommerceWebSocketManager 并注入
内存队列，验证角色分流、帧格式校验与停止通知。
"""

import json

import pytest

from service.live_commerce_ws import (
    _CAM_FRAME_MAX_CHARS,
    _CAM_FRAME_PREFIX,
    LiveCommerceWebSocketManager,
)


class _FakeWS:
    def __init__(self, name: str):
        self.name = name


class _ListQueue:
    """替代 asyncio.Queue：_send/_put 只用 put_nowait。"""

    def __init__(self):
        self.items: list[dict] = []

    def put_nowait(self, msg: dict) -> None:
        self.items.append(msg)


def _make_manager() -> tuple[LiveCommerceWebSocketManager, _FakeWS, _FakeWS, _ListQueue, _ListQueue]:
    host, viewer = _FakeWS("host"), _FakeWS("viewer")
    host_q, viewer_q = _ListQueue(), _ListQueue()
    manager = object.__new__(LiveCommerceWebSocketManager)
    manager._connections = [host, viewer]
    manager._roles = {host: "host", viewer: "viewer"}
    manager._send_queues = {host: host_q, viewer: viewer_q}
    manager._data_manager = None
    return manager, host, viewer, host_q, viewer_q


def _send_raw(msg: dict) -> str:
    return json.dumps(msg, ensure_ascii=False)


def _valid_frame() -> str:
    return _CAM_FRAME_PREFIX + "AAAA"


@pytest.mark.asyncio
async def test_host_frame_is_broadcast_only_to_viewer():
    manager, host, _viewer, host_q, viewer_q = _make_manager()

    await manager.handle_message(host, _send_raw({"type": "pub_cam_frame", "data": {"frame": _valid_frame()}}))

    assert host_q.items == []
    assert len(viewer_q.items) == 1
    assert viewer_q.items[0]["type"] == "cam_frame"
    assert viewer_q.items[0]["data"]["frame"] == _valid_frame()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "frame",
    [
        "",  # 空帧
        "not-a-data-url",
        "data:image/png;base64,AAAA",  # 非 JPEG
        _CAM_FRAME_PREFIX + "A" * (_CAM_FRAME_MAX_CHARS + 1),  # 超大帧
        123,  # 非字符串
    ],
    ids=["empty", "not-data-url", "not-jpeg", "oversized", "not-str"],
)
async def test_invalid_or_oversized_frame_is_dropped(frame):
    manager, host, _viewer, host_q, viewer_q = _make_manager()

    await manager.handle_message(host, _send_raw({"type": "pub_cam_frame", "data": {"frame": frame}}))

    assert viewer_q.items == []
    assert host_q.items == []


@pytest.mark.asyncio
async def test_viewer_cannot_publish_cam_frame():
    """观众连接不在白名单内不能推帧（角色闸门 fail-closed）。"""
    manager, _host, viewer, host_q, viewer_q = _make_manager()

    await manager.handle_message(viewer, _send_raw({"type": "pub_cam_frame", "data": {"frame": _valid_frame()}}))

    assert viewer_q.items[0]["type"] == "error"
    assert viewer_q.items[0]["data"]["code"] == "forbidden"
    assert host_q.items == []


@pytest.mark.asyncio
async def test_cam_stop_is_broadcast_only_to_viewer():
    manager, host, _viewer, host_q, viewer_q = _make_manager()

    await manager.handle_message(host, _send_raw({"type": "pub_cam_stop", "data": {}}))

    assert host_q.items == []
    assert len(viewer_q.items) == 1
    assert viewer_q.items[0]["type"] == "cam_stop"
