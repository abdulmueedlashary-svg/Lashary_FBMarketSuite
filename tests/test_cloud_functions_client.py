import unittest
import sys
from pathlib import Path

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from fbmarketsuite.firebase.firebase_config import FirebaseConfig
from fbmarketsuite.firebase.cloud_functions_client import CloudFunctionsClient, CloudFunctionsException


class TestCloudFunctionsClient(unittest.TestCase):

    def test_mock_cloud_functions_client(self):
        """Verifies provision_user and register_device in mock development mode."""
        dev_config = FirebaseConfig(
            app_env="DEVELOPMENT",
            api_key="mock_key",
            project_id="dev-project",
            auth_domain="dev.firebaseapp.com",
            google_oauth_client_id="mock_google_id"
        )
        client = CloudFunctionsClient(dev_config)
        self.assertTrue(dev_config.is_mock)

        # provisionUser call
        ok_p, msg_p = client.provision_user("mock_token", "Dev Customer")
        self.assertTrue(ok_p)
        self.assertIn("provisioned", msg_p)

        # registerDevice call
        ok_d, code_d, msg_d = client.register_device("mock_token")
        self.assertTrue(ok_d)
        self.assertEqual(code_d, "SUCCESS")
        self.assertIn("registered", msg_d)


if __name__ == "__main__":
    unittest.main()
