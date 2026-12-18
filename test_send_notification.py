import unittest
from unittest import mock

import requests

import send_notification as sn

URL = "https://discord.com/api/webhooks/1/secret"


def fake_response(status=204, json_data=None, text=""):
    r = mock.Mock()
    r.status_code = status
    r.json.return_value = json_data if json_data is not None else {}
    r.text = text
    return r


class SendMessageTest(unittest.TestCase):
    @mock.patch("send_notification.requests.post")
    def test_success(self, post):
        post.return_value = fake_response(204)
        sn.send_message(URL, "hello")
        args, kwargs = post.call_args
        self.assertEqual(args[0], URL)
        self.assertEqual(kwargs["json"], {"content": "hello"})

    @mock.patch("send_notification.time.sleep")
    @mock.patch("send_notification.requests.post")
    def test_rate_limit_retry(self, post, sleep):
        post.side_effect = [
            fake_response(429, {"retry_after": 1.5}),
            fake_response(204),
        ]
        sn.send_message(URL, "hello")
        self.assertEqual(post.call_count, 2)
        sleep.assert_called_once_with(1.5)

    @mock.patch("send_notification.time.sleep")
    @mock.patch("send_notification.requests.post")
    def test_rate_limit_gives_up(self, post, sleep):
        post.return_value = fake_response(429, {"retry_after": 0})
        with self.assertRaises(sn.DiscordError):
            sn.send_message(URL, "hello")
        self.assertEqual(post.call_count, sn.MAX_RETRIES)

    @mock.patch("send_notification.requests.post")
    def test_invalid_webhook(self, post):
        for status in (401, 404):
            post.return_value = fake_response(status)
            with self.assertRaises(sn.DiscordError) as cm:
                sn.send_message(URL, "x")
            self.assertIn("Webhook URL", str(cm.exception))

    @mock.patch("send_notification.requests.post")
    def test_long_message_is_split(self, post):
        post.return_value = fake_response(204)
        sn.send_message(URL, "a" * 4500)
        sent = [c.kwargs["json"]["content"] for c in post.call_args_list]
        self.assertEqual([len(s) for s in sent], [2000, 2000, 500])


class MainTest(unittest.TestCase):
    @mock.patch.dict("os.environ", {}, clear=True)
    @mock.patch("send_notification.load_dotenv")
    def test_missing_env_exits_1(self, _):
        self.assertEqual(sn.main(["hi"]), 1)

    @mock.patch.dict("os.environ", {"DISCORD_WEBHOOK_URL": URL}, clear=True)
    @mock.patch("send_notification.load_dotenv")
    @mock.patch("send_notification.requests.post")
    def test_no_argument_on_terminal_does_not_hang(self, post, _):
        with mock.patch("sys.stdin") as stdin:
            stdin.isatty.return_value = True
            self.assertEqual(sn.main([]), 1)
        stdin.read.assert_not_called()
        post.assert_not_called()

    @mock.patch.dict("os.environ", {"DISCORD_WEBHOOK_URL": URL}, clear=True)
    @mock.patch("send_notification.load_dotenv")
    @mock.patch("send_notification.requests.post")
    def test_network_error_does_not_leak_url(self, post, _):
        post.side_effect = requests.ConnectionError(f"failed for {URL}")
        with mock.patch("sys.stderr") as err:
            self.assertEqual(sn.main(["hi"]), 1)
        printed = "".join(str(c.args[0]) for c in err.write.call_args_list)
        self.assertNotIn("secret", printed)


if __name__ == "__main__":
    unittest.main()
