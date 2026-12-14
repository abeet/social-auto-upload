# Language: 中文
import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from uploader.douyin_uploader import main as douyin_main
from uploader.douyin_uploader.main import (
    DOUYIN_DEFAULT_DECLARATION,
    DOUYIN_VIDEO_UPLOAD_RETRY_LIMIT,
    DouYinVideo,
)


def _video(**kwargs):
    return DouYinVideo("标题", "/tmp/demo.mp4", [], 0, "/tmp/cookie.json", **kwargs)


class _StopUpload(Exception):
    """在自主声明步骤截停 upload()，避免继续走发布流程。"""


class DouyinCoverUploadTests(unittest.TestCase):
    def _cover_modal(self, events):
        """模拟封面弹窗：记录切 tab 与上传文件的先后顺序。"""
        modal = MagicMock()

        def get_by_text(text, exact=False):
            tab = MagicMock()
            tab.first.click = AsyncMock(side_effect=lambda **_: events.append(("tab", text)))
            return tab

        upload_input = MagicMock()
        upload_input.count = AsyncMock(return_value=1)
        upload_input.set_input_files = AsyncMock(side_effect=lambda path: events.append(("file", path)))
        modal.get_by_text.side_effect = get_by_text
        modal.locator.return_value.first = upload_input
        return modal

    def _run(self, video):
        events = []
        page = MagicMock()
        page.wait_for_timeout = AsyncMock()
        asyncio.run(video.upload_cover_images(page, self._cover_modal(events)))
        return events

    def test_both_covers_upload_portrait_then_landscape(self):
        # 抖音会把竖封面底图同步到横封面页，必须先竖后横，否则横封面被覆盖
        video = _video(thumbnail_portrait_path="/tmp/p.jpg", thumbnail_landscape_path="/tmp/l.jpg")
        self.assertEqual(
            self._run(video),
            [
                ("tab", "设置竖封面"),
                ("file", "/tmp/p.jpg"),
                ("tab", "设置横封面"),
                ("file", "/tmp/l.jpg"),
            ],
        )

    def test_landscape_only_uploads_in_landscape_tab(self):
        video = _video(thumbnail_landscape_path="/tmp/l.jpg")
        self.assertEqual(self._run(video), [("tab", "设置横封面"), ("file", "/tmp/l.jpg")])

    def test_portrait_only_skips_landscape_tab(self):
        video = _video(thumbnail_portrait_path="/tmp/p.jpg")
        self.assertEqual(self._run(video), [("tab", "设置竖封面"), ("file", "/tmp/p.jpg")])


class DouyinVideoUploadRetryTests(unittest.TestCase):
    def _page(self, done_counts, failed_counts):
        """done_counts/failed_counts：每轮轮询「重新上传」「上传失败」元素的计数序列。"""
        done = MagicMock()
        done.count = AsyncMock(side_effect=done_counts)
        failed = MagicMock()
        failed.count = AsyncMock(side_effect=failed_counts)
        page = MagicMock()
        page.locator.side_effect = lambda selector: failed if "上传失败" in selector else done
        return page

    def _wait(self, video, page):
        with patch.object(douyin_main.asyncio, "sleep", AsyncMock()):
            asyncio.run(video.wait_for_video_upload(page))

    def test_persistent_failure_stops_after_retry_limit(self):
        # 以前无限重传导致进程永久挂起；超过上限必须抛错让调用方收尾
        video = _video()
        video.handle_upload_error = AsyncMock()
        rounds = DOUYIN_VIDEO_UPLOAD_RETRY_LIMIT + 1
        page = self._page([0] * rounds, [1] * rounds)

        with self.assertRaisesRegex(RuntimeError, "上传失败"):
            self._wait(video, page)
        self.assertEqual(video.handle_upload_error.await_count, DOUYIN_VIDEO_UPLOAD_RETRY_LIMIT)

    def test_retry_then_success_returns(self):
        video = _video()
        video.handle_upload_error = AsyncMock()
        page = self._page([0, 0, 1], [1, 0])

        self._wait(video, page)
        video.handle_upload_error.assert_awaited_once()


class DouyinDefaultDeclarationTests(unittest.TestCase):
    def _declaration_used_by_upload(self, video):
        """跑 upload() 到自主声明步骤为止，返回此时要设置的声明。"""
        captured = []

        async def capture(_page):
            captured.append(video.declaration)
            raise _StopUpload

        video.validate_upload_args = AsyncMock()
        video.fill_title_and_description = AsyncMock()
        video.wait_for_video_upload = AsyncMock()
        video.apply_self_declaration = capture

        locator = MagicMock()
        locator.count = AsyncMock(return_value=1)
        locator.wait_for = AsyncMock()
        locator.set_input_files = AsyncMock()
        page = MagicMock()
        page.goto = AsyncMock()
        page.wait_for_url = AsyncMock()
        page.wait_for_timeout = AsyncMock()
        page.locator.return_value.first = locator
        context = MagicMock()
        context.new_page = AsyncMock(return_value=page)
        browser = MagicMock()
        browser.new_context = AsyncMock(return_value=context)
        playwright = MagicMock()
        playwright.chromium.launch = AsyncMock(return_value=browser)

        with patch.object(douyin_main.asyncio, "sleep", AsyncMock()), self.assertRaises(_StopUpload):
            asyncio.run(video.upload(playwright))
        return captured[0]

    def test_missing_declaration_uses_default(self):
        self.assertEqual(DOUYIN_DEFAULT_DECLARATION, "内容为个人观点或见解")
        self.assertEqual(self._declaration_used_by_upload(_video()), DOUYIN_DEFAULT_DECLARATION)

    def test_explicit_declaration_is_not_overridden(self):
        video = _video(declaration="内容由AI生成")
        self.assertEqual(self._declaration_used_by_upload(video), "内容由AI生成")


if __name__ == "__main__":
    unittest.main()
