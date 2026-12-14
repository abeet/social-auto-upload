import sau_commands.arguments
import sau_commands.bilibili
import asyncio
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import sau_cli


class BilibiliCliTests(unittest.TestCase):
    def test_build_parser_accepts_bilibili_login(self):
        parser = sau_cli.build_parser()
        args = parser.parse_args(["bilibili", "login", "--account", "creator"])
        self.assertEqual(args.platform, "bilibili")
        self.assertEqual(args.action, "login")

    def test_build_parser_requires_tid_for_upload_video(self):
        parser = sau_cli.build_parser()
        with self.assertRaises(SystemExit):
            parser.parse_args(
                [
                    "bilibili",
                    "upload-video",
                    "--account",
                    "creator",
                    "--file",
                    "demo.mp4",
                    "--title",
                    "hello",
                    "--desc",
                    "hello",
                ]
            )

    def test_dispatch_bilibili_check_prints_valid(self):
        args = Namespace(platform="bilibili", action="check", account="creator")
        with patch("sau_commands.bilibili.check_bilibili_account", new=AsyncMock(return_value=True)):
            code = asyncio.run(sau_cli.dispatch(args))
        self.assertEqual(code, 0)

    def test_login_bilibili_account_returns_friendly_message_without_terminal(self):
        with patch("sau_commands.bilibili.has_interactive_terminal", return_value=False):
            result = asyncio.run(sau_commands.bilibili.login_bilibili_account("creator"))
        self.assertFalse(result["success"])
        self.assertIn("local interactive terminal", result["message"].lower())
        self.assertIn("qrcode.png", result["message"].lower())

    def test_upload_bilibili_video_passes_thumbnail_to_biliup(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            account_file = Path(temp_dir) / "account.json"
            account_file.write_text("{}", encoding="utf-8")
            request = sau_commands.bilibili.BilibiliVideoUploadRequest("creator", Path("demo.mp4"), "hello", "hello", 249, ["test"], 0, Path("cover.png"))
            with patch("sau_commands.bilibili.resolve_account_file", return_value=account_file), patch("sau_commands.bilibili.run_biliup_command", return_value=SimpleNamespace(returncode=0, stdout="", stderr="")) as run_biliup:
                asyncio.run(sau_commands.bilibili.upload_bilibili_video(request))
        self.assertIn("--cover", run_biliup.call_args.args[0])
        self.assertIn("cover.png", run_biliup.call_args.args[0])

    def _upload_arguments(self, cli_extra):
        """从 CLI 参数一路分发到 biliup，返回实际传给 biliup 的参数列表。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            video = Path(temp_dir) / "demo.mp4"
            video.write_bytes(b"")
            account_file = Path(temp_dir) / "account.json"
            account_file.write_text("{}", encoding="utf-8")
            args = sau_cli.build_parser().parse_args(
                ["bilibili", "upload-video", "--account", "creator", "--file", str(video),
                 "--title", "hello", "--desc", "hello", "--tid", "231", *cli_extra]
            )
            with patch("sau_commands.bilibili.resolve_account_file", return_value=account_file), \
                    patch("sau_commands.bilibili.run_biliup_command",
                          return_value=SimpleNamespace(returncode=0, stdout="", stderr="")) as run_biliup:
                asyncio.run(sau_cli.dispatch(args))
        return run_biliup.call_args.args[0]

    def test_upload_video_passes_tid_v2_to_biliup(self):
        # 新版分区（如 1011 人工智能）只能通过 tid_v2 提交，必须从 CLI 透传到 biliup。
        arguments = self._upload_arguments(["--tid-v2", "1011"])
        self.assertEqual(arguments[arguments.index("--tid-v2") + 1], "1011")
        self.assertEqual(arguments[arguments.index("--tid") + 1], "231")

    def test_upload_video_omits_tid_v2_when_not_given(self):
        # 不传时不能提交该字段，保持旧版分区账号的原有行为。
        self.assertNotIn("--tid-v2", self._upload_arguments([]))
