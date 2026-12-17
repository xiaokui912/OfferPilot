from unittest import TestCase
from unittest.mock import patch
from io import BytesIO
from urllib.error import HTTPError
import json
from app import run

class CloudTests(TestCase):
    @patch("deepseek_client.build_opener")
    def test_cloud(self, opener):
        for task in ["plan","job"]:
            opener.return_value.open.return_value=BytesIO(b'{"choices":[{"message":{"content":"Python"}}]}')
            self.assertEqual(run(None,dict(action="deepseek",task=task,key="dummy-test-only",text="sample")),{"answer":"Python"})
            request=opener.return_value.open.call_args.args[0]
            self.assertEqual(request.full_url,"https://api.deepseek.com/chat/completions")
            self.assertNotIn(b"dummy-test-only",request.data)
            self.assertEqual(json.loads(request.data)["messages"][1]["content"],"sample")

    @patch("deepseek_client.build_opener")
    def test_no_key(self,opener):
        with self.assertRaises(ValueError):
            run(None,dict(action="deepseek",task="plan",text="sample"))
        opener.assert_not_called()

    @patch("deepseek_client.build_opener")
    def test_error(self,opener):
        opener.return_value.open.side_effect=HTTPError("",401,"dummy-test-only",{},None)
        with self.assertRaisesRegex(ValueError,"密钥验证失败"):
            run(None,dict(action="deepseek",task="job",text="sample",key="dummy-test-only"))
