import json
import runpy
import unittest
from unittest.mock import patch

import requests as rq


@patch.dict("os.environ", {"GITHUB_PAT": "test-token"})
class TestTimeouts(unittest.TestCase):
    @patch("sys.argv", ["create_labels.py", "owner/repo", "--delete-only"])
    @patch("requests.sessions.Session.send", side_effect=rq.ConnectTimeout)
    def test_timeout_stops_deletion(self, send):
        with self.assertRaisesRegex(SystemExit, "timed out.*owner/repo"):
            runpy.run_module("create_labels", run_name="__main__")

        send.assert_called_once()
        self.assertEqual(send.call_args.args[0].method, "DELETE")

    @patch("sys.argv", ["create_labels.py", "owner/repo"])
    @patch("requests.sessions.Session.send")
    def test_timeout_does_not_retry_creation(self, send):
        missing = rq.Response()
        missing.status_code = 404
        send.side_effect = [missing, rq.ReadTimeout()]
        group = {
            "name": "area",
            "color": "5319E7",
            "labels": [{"name": "api", "icon": "robot"}],
        }
        with patch(
            "pathlib.Path.read_text", return_value=json.dumps({"groups": [group]})
        ):
            with self.assertRaisesRegex(SystemExit, "timed out.*owner/repo"):
                runpy.run_module("create_labels", run_name="__main__")

        methods = [call.args[0].method for call in send.call_args_list]
        self.assertEqual(methods, ["GET", "POST"])
